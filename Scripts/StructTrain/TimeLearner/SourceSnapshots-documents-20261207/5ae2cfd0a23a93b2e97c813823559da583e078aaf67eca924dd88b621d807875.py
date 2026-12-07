"""Filesystem/binding contracts; these fixtures do not attest neural trials."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import closed_primary_bundle, closed_split_output, archive_retirement
from ..native_evidence import EvidenceError
from ..runtime import file_record


class ClosedSplitOutputTest(unittest.TestCase):
    def fixture(self, root):
        base=root/'base';metadata=base/'readbacks/source';output=root/'calculation/source'
        controls=base/'requests/source';metadata.mkdir(parents=True);output.mkdir(parents=True);controls.mkdir(parents=True)
        request=dict(kind='timelearner_linux_parallel_frozen_orders',schema_version=4,
            base=str(base),job_id='source',unit='timelearner-source',output_root=str(output.parent),
            maximum_output_bytes=1024**3,controller_disk_bytes=1024**2,
            minimum_controller_free_bytes=8*1024**3,minimum_output_free_bytes=8*1024**3,
            output_registry=None)
        self.write(controls/'request.json',request)
        self.write(metadata/'terminal.json',dict(execution='completed',validity='valid',completed_cases=16,
            observations=128,calculation_output=str(output)))
        self.write(metadata/'owner.json',dict(pid=os.getpid(),start_ticks='0',boot_id='older-boot',unit=request['unit']))
        witness=dict(kind='closed_parallel_orders_split_output_v1',request=file_record(controls/'request.json'),
            terminal=file_record(metadata/'terminal.json'),owner=file_record(metadata/'owner.json'),
            unit=request['unit'],invocation_id='a'*32)
        (output/'trial.json').write_bytes(b'{"recorded":true}')
        unit=output/'case/process/contained';unit.mkdir(parents=True);(unit/'owned-unit.json').write_bytes(b'{}')
        roots=[]
        for directory,prefix in [(metadata,'metadata'),(output,'native-output')]:
            snapshot=archive_retirement.snapshot(directory.parent,[directory.name])
            roots.append(dict(directory=str(directory),prefix=prefix,files={n:dict(bytes=r['bytes'],sha256=r['sha256'])
                for n,r in snapshot['regular'][directory.name].items()},links=snapshot['links'][directory.name]))
        manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=4,base=str(base),roots=roots,
            closed_units=[dict(directory=str(unit),binding=dict(fixture='metadata-only'))],split_output=witness,
            bounds=dict(maximum_file_bytes=1024**2,maximum_total_bytes=4*1024**2,maximum_archive_bytes=1024**2),
            scientific_verdict=None)
        return base,metadata,output,witness,manifest

    @staticmethod
    def write(path,value):path.write_text(json.dumps(value),encoding='utf8')

    def test_exact_external_directory_is_bound_to_original_request_and_terminal(self):
        with tempfile.TemporaryDirectory()as d:
            b,m,o,w,v=self.fixture(Path(d))
            self.assertEqual(closed_split_output.validate(b,w),(m,o))
            with patch.object(closed_primary_bundle,'BASES',{b}):
                self.assertEqual(closed_primary_bundle.validate_manifest(v),[m,o])

    def test_legacy_schema_does_not_inherit_external_root_permission(self):
        with tempfile.TemporaryDirectory()as d:
            b,m,o,w,v=self.fixture(Path(d));v['schema_version']=1;del v['split_output']
            with patch.object(closed_primary_bundle,'BASES',{b}),self.assertRaisesRegex(EvidenceError,'outside_readbacks'):
                closed_primary_bundle.validate_manifest(v)

    def test_missing_metadata_or_output_cannot_pass(self):
        for index in (0,1):
            with tempfile.TemporaryDirectory()as d:
                b,m,o,w,v=self.fixture(Path(d));v['roots'].pop(index)
                with patch.object(closed_primary_bundle,'BASES',{b}),self.assertRaisesRegex(EvidenceError,'split_roots_missing'):
                    closed_primary_bundle.validate_manifest(v)

    def test_permission_is_not_extended_to_another_or_parent_directory(self):
        for root_kind in ('parent','other'):
            with tempfile.TemporaryDirectory()as d:
                b,m,o,w,v=self.fixture(Path(d));other=o.parent if root_kind=='parent'else Path(d)/'other'
                other.mkdir(exist_ok=True);v['roots'][1]['directory']=str(other)
                with patch.object(closed_primary_bundle,'BASES',{b}),self.assertRaisesRegex(EvidenceError,'outside_readbacks'):
                    closed_primary_bundle.validate_manifest(v)

    def test_changed_request_owner_and_terminal_bytes_are_rejected(self):
        for role in ('request','owner','terminal'):
            with tempfile.TemporaryDirectory()as d:
                b,m,o,w,v=self.fixture(Path(d));p=Path(w[role]['path']);p.write_bytes(p.read_bytes()+b' ')
                with self.assertRaisesRegex(EvidenceError,'file_changed'):closed_split_output.validate(b,w)

    def test_rebound_incomplete_or_wrong_output_terminal_is_rejected(self):
        for key,value in [('execution','timeout'),('observations',127),('completed_cases',15),('calculation_output','/unrelated')]:
            with tempfile.TemporaryDirectory()as d:
                b,m,o,w,v=self.fixture(Path(d));p=m/'terminal.json';r=json.loads(p.read_bytes());r[key]=value
                self.write(p,r);w['terminal']=file_record(p)
                with self.assertRaisesRegex(EvidenceError,'terminal_scope'):closed_split_output.validate(b,w)

    def test_request_in_unrelated_repository_is_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            b,m,o,w,v=self.fixture(Path(d));p=Path(d)/'request.json';p.write_bytes(Path(w['request']['path']).read_bytes());w['request']=file_record(p)
            with self.assertRaisesRegex(EvidenceError,'request_scope'):closed_split_output.validate(b,w)

    def test_output_alias_is_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            b,m,o,w,v=self.fixture(Path(d));alias=Path(d)/'alias';alias.symlink_to(o.parent,target_is_directory=True)
            p=Path(w['request']['path']);r=json.loads(p.read_bytes());r['output_root']=str(alias);self.write(p,r);w['request']=file_record(p)
            with self.assertRaisesRegex(ValueError,'root_alias'):closed_split_output.validate(b,w)

    def test_actual_live_parent_is_rejected_before_unit_query(self):
        with tempfile.TemporaryDirectory()as d:
            b,m,o,w,v=self.fixture(Path(d));owner=json.loads((m/'owner.json').read_bytes())
            owner.update(boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19])
            self.write(m/'owner.json',owner);w['owner']=file_record(m/'owner.json')
            with self.assertRaisesRegex(EvidenceError,'parent_still_live'):closed_split_output.verify_closed(b,w)

    def test_invocation_identity_and_unknown_witness_fields_are_rejected(self):
        for mutation in ('invocation','extra'):
            with tempfile.TemporaryDirectory()as d:
                b,m,o,w,v=self.fixture(Path(d))
                if mutation=='invocation':w['invocation_id']='unknown'
                else:w['skip_parent_check']=True
                with self.assertRaisesRegex(EvidenceError,'witness_schema'):closed_split_output.validate(b,w)


if __name__=='__main__':unittest.main()
