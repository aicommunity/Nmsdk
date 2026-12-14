"""Short CAS path locks backed by the caller's full positive resource leases."""
from pathlib import Path
import time

from .native_evidence import require
from .resource_reservations import ReservationError


def acquire(main, main_token, volume, volume_token, root, job, *, access='write',
            required_primary_bytes, monitor, maximum_wait_seconds=1800,
            clock=None, pause=None):
    clock=time.monotonic if clock is None else clock
    pause=time.sleep if pause is None else pause
    require(access in ('read','write') and maximum_wait_seconds>0,'cas_invalid_scope')
    begun=clock()
    while True:
        owned=main.owned_lease(main_token);disk=volume.owned_lease(volume_token)
        require(owned['demands']['slots']>=1 and owned['demands']['memory_bytes']>0 and
            owned['demands']['disk_bytes']>0 and required_primary_bytes>0 and
            disk['demands']['disk_bytes']>=required_primary_bytes,'cas_positive_full_reservations_required')
        try:
            # The positive volume lease already charges the complete publication.
            # This additional lease supplies only the exclusive/shared path scope.
            lease=volume.reserve(job+'-cas-'+access,[dict(path=str(Path(root)/'objects'),access=access)],
                ttl_seconds=112000,demands=dict(disk_bytes=0))
            return dict(lease=lease,wait_seconds=clock()-begun,access=access,
                backed_by_main_token=main_token,backed_by_volume_token=volume_token,
                charged_primary_bytes=required_primary_bytes)
        except ReservationError as error:
            if str(error)!='reservation_resource_conflict':raise
            require(clock()-begun<maximum_wait_seconds,'cas_publication_wait_budget_exhausted')
            monitor();pause(min(1.,maximum_wait_seconds))


def release(volume, scope):
    volume.release(scope['lease']['token'],note='Short CAS scope closed; full quantity reservation retained by caller')
