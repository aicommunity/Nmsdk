"""Per-volume output admission for a parallel cohort with a real host lease.

This supplements the host's CPU/RAM/slot reservation. It cannot grant CPU
admission and never creates or changes persisted resource policy.
"""
from pathlib import Path
import re
import shutil

from .resource_reservations import Reservations

GIB = 1024**3


def require(value, reason):
    if not value:
        raise ValueError(reason)


class ParallelOutputBudget:
    def __init__(self, request, base):
        self.q = request
        self.base = Path(base)
        self.meta = self.base/'readbacks'/request['job_id']
        self.limit = request['maximum_output_bytes']
        self.version = request['schema_version']
        self.volume = self.lease = None
        if self.version < 4:
            require(not any(k in request for k in ('output_root', 'output_registry',
                'controller_disk_bytes', 'minimum_controller_free_bytes', 'minimum_output_free_bytes')),
                'parallel_outputs_legacy_override')
            self.parent = self.meta.parent
            self.output = self.meta
            self.meta_limit = 0
            self.meta_floor = self.output_floor = request['minimum_free_bytes']
            self.registry = None
        else:
            require('minimum_free_bytes' not in request, 'parallel_outputs_ambiguous_floor')
            value = request.get('output_root')
            require(type(value) is str and Path(value).is_absolute(), 'parallel_outputs_absolute_root')
            self.parent = Path(value)
            require(self.parent.is_dir() and self.parent.resolve(strict=True) == self.parent and
                not any(p.is_symlink() for p in (self.parent, *self.parent.parents)),
                'parallel_outputs_root_alias')
            self.output = self.parent/request['job_id']
            require(not (self.output.is_relative_to(self.meta) or self.meta.is_relative_to(self.output)),
                'parallel_outputs_metadata_overlap')
            self.meta_limit = request.get('controller_disk_bytes')
            self.meta_floor = request.get('minimum_controller_free_bytes')
            self.output_floor = request.get('minimum_output_free_bytes')
            require(type(self.meta_limit) is int and 1024**2 <= self.meta_limit <= GIB and
                type(self.meta_floor) is int and self.meta_floor >= 2*GIB and
                type(self.output_floor) is int and self.output_floor >= 8*GIB,
                'parallel_outputs_declared_bounds')
            if self.base == Path('/home/user/Nmsdk-experiments'):
                require(self.meta_floor >= 32*GIB, 'parallel_outputs_jump_disk_floor')
            if self.base == Path('/media/user/Data/TimeLearnerRefactor'):
                require(self.meta_floor >= 8*GIB, 'parallel_outputs_M40_disk_floor')
            self.registry = request.get('output_registry')
            require(self.registry is None or type(self.registry) is str and
                re.fullmatch(r'resource-reservations-[a-z0-9-]+[.]sqlite3', self.registry),
                'parallel_outputs_registry_name')
        self.separate = self.base.stat().st_dev != self.parent.stat().st_dev
        require(self.separate == (self.registry is not None), 'parallel_outputs_volume_registry_scope')
        self.main_disk_bytes = self.meta_limit + (0 if self.separate else self.limit)

    def admit(self):
        require(shutil.disk_usage(self.base).free >= self.meta_floor+self.main_disk_bytes and
            shutil.disk_usage(self.parent).free >= self.output_floor+(self.limit if self.separate else self.main_disk_bytes),
            'parallel_outputs_disk_admission')

    def reserve_volume(self):
        if self.separate:
            volume = Reservations.open_existing(self.base/self.registry)
            require(volume.disk_only and self.output.is_relative_to(volume.disk_root),
                'parallel_outputs_volume_policy_scope')
            lease = volume.reserve(self.q['job_id']+'-outputs', [dict(path=str(self.output), access='write')],
                demands=dict(disk_bytes=self.limit), ttl_seconds=1200)
            self.volume, self.lease = volume, lease

    def guard(self):
        from .owned_python_job import _allocated_output_bytes
        require(shutil.disk_usage(self.base).free >= self.meta_floor and
            shutil.disk_usage(self.parent).free >= self.output_floor,
            'parallel_outputs_disk_floor')
        require(_allocated_output_bytes(self.output) <= self.limit, 'parallel_outputs_campaign_limit')
        if self.output != self.meta:
            require(_allocated_output_bytes(self.meta) <= self.meta_limit, 'parallel_outputs_metadata_limit')

    def heartbeat(self):
        if self.lease is not None:
            self.volume.heartbeat(self.lease['token'], ttl_seconds=1200)

    def release(self):
        if self.lease is not None:
            self.volume.release(self.lease['token'], note='All parallel cohort process groups closed; files retained.')
            self.lease = None
