"""New orchestration boundaries only; no old source suite or model is executed."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import p7_authoring_pipeline as pipeline


class P7AuthoringPipeline(unittest.TestCase):
    def cpp(self):
        raw = {name: ('// private CPP fixture '+name+'\n').encode() for name in pipeline.CPP_PATHS}
        import hashlib
        inventory = {name: dict(bytes=len(value), sha256=hashlib.sha256(value).hexdigest()) for name, value in raw.items()}
        return raw, inventory

    def context(self):
        request = dict(scope=pipeline.bindings.FULL, accounted_parent_catalog=dict(private=True),
                       accounted_publication_record=dict(private=True),
                       parents=[dict(model_id='private'+str(i)) for i in range(310)])
        parents = [dict(model_id=row['model_id'], private_binding=True) for row in request['parents']]
        return request, parents

    def invoke(self, request, source_recheck):
        return pipeline.prepare(data='data', request=request, inputs='inputs', seal='seal', codec='codec',
            reader='reader', scientific_load='source-load', shared_records='shared', root_commit='a'*40,
            bin_commit='b'*40, capacity_policy='capacity', external_inputs='external', source_recheck=source_recheck)

    def test_01_exact_nine_sources_preserve_limited_claim(self):
        raw, inventory = self.cpp()
        result = pipeline.cpp_equivalence(raw.__getitem__, raw.__getitem__, list(raw), inventory)
        self.assertEqual(result['declared_cpp_files'], 9)
        self.assertFalse(result['entire_current_tests_scope_equivalent'])
        self.assertFalse(result['numerical_equivalence_claimed'])

    def test_02_missing_extra_or_duplicate_declared_cpp_is_refused(self):
        raw, inventory = self.cpp()
        for names in (list(raw)[:-1], list(raw)+['Tests/Integration/other.h'], list(raw)+[list(raw)[0]]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                pipeline.cpp_equivalence(raw.__getitem__, raw.__getitem__, names, inventory)

    def test_03_changed_current_or_old_inventory_is_refused(self):
        raw, inventory = self.cpp()
        changed = dict(raw); changed[list(raw)[-1]] += b'// mutation\n'
        with self.assertRaisesRegex(ValueError, 'differs_from_accepted373'):
            pipeline.cpp_equivalence(changed.__getitem__, raw.__getitem__, list(raw), inventory)
        inventory[list(raw)[0]]['sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'differs_from_accepted373'):
            pipeline.cpp_equivalence(raw.__getitem__, raw.__getitem__, list(raw), inventory)

    def test_04_no_parent_reader_before_full_closed_request(self):
        request, parents = self.context()
        for key in ('accounted_parent_catalog', 'accounted_publication_record', 'scope'):
            value = copy.deepcopy(request); value.pop(key)
            with patch.object(pipeline.authoring, 'bind_request') as bound:
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'full_closed_catalogue_required'):
                    self.invoke(value, lambda: None)
                bound.assert_not_called()

    def test_05_real_binding_precedes_projection_and_all310_second_full_reads(self):
        request, parents = self.context(); events = []; gate = dict(private=True)
        with patch.object(pipeline.authoring, 'bind_request', side_effect=lambda *a: (events.append('bound') or (parents, 'bound-files', gate))), \
             patch.object(pipeline.runtime, 'projection_files', side_effect=lambda *a: (events.append('project') or {'private': b'fixture'})), \
             patch.object(pipeline.bindings, 'resolve_parent', side_effect=lambda data, item, *a: (events.append(item['model_id']) or parents[request['parents'].index(item)])) as reread, \
             patch.object(pipeline.authoring, 'unchanged', side_effect=lambda value: events.append('evidence-final')):
            files = self.invoke(request, lambda: events.append('sources'))
        self.assertEqual(reread.call_count, 310)
        self.assertEqual(events[:3], ['sources', 'bound', 'project'])
        self.assertEqual(events[-2:], ['evidence-final', 'sources'])
        self.assertEqual(files, {'private': b'fixture'})

    def test_06_last_parent_mutation_refuses_before_write(self):
        request, parents = self.context()
        def reread(data, item, *args):
            return dict(parents[-1], changed=True) if item == request['parents'][-1] else parents[request['parents'].index(item)]
        with patch.object(pipeline.authoring, 'bind_request', return_value=(parents, {}, {})), \
             patch.object(pipeline.runtime, 'projection_files', return_value={}), \
             patch.object(pipeline.bindings, 'resolve_parent', side_effect=reread), \
             patch.object(pipeline.authoring, 'unchanged') as final:
            with self.assertRaisesRegex(ValueError, 'full_parent_changed'): self.invoke(request, lambda: None)
            final.assert_not_called()

    def test_07_source_change_before_reading_or_after_projection_is_fatal(self):
        request, parents = self.context()
        for end in (False, True):
            def recheck():
                if end:
                    end_calls.append(True)
                    if len(end_calls) == 1: return
                raise ValueError('private source mutation')
            end_calls = []
            with patch.object(pipeline.authoring, 'bind_request', return_value=(parents, {}, {})) as bound, \
                 patch.object(pipeline.runtime, 'projection_files', return_value={}), \
                 patch.object(pipeline.bindings, 'resolve_parent', side_effect=lambda data, item, *a: parents[request['parents'].index(item)]), \
                 patch.object(pipeline.authoring, 'unchanged'):
                with self.subTest(end=end), self.assertRaisesRegex(ValueError, 'source mutation'): self.invoke(request, recheck)
                self.assertEqual(bound.call_count, 1 if end else 0)

    def test_08_open_or_incomplete_gate_never_generates_projection(self):
        request, parents = self.context()
        for gate, rows in ((None, parents), ({}, parents[:-1])):
            with patch.object(pipeline.authoring, 'bind_request', return_value=(rows, {}, gate)), \
                 patch.object(pipeline.runtime, 'projection_files') as project:
                with self.assertRaisesRegex(ValueError, 'actual310_handoff_required'): self.invoke(request, lambda: None)
                project.assert_not_called()

    def test_09_existing_output_and_short_inventory_do_not_write(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, 'fresh_projection'): pipeline.write_projection({}, root)
            with self.assertRaisesRegex(ValueError, 'all35601'): pipeline.write_projection({}, root/'fresh')
            self.assertFalse((root/'fresh').exists())

    def fixture_files(self):
        base = pipeline.bindings.BASE; files = {base+'private/'+str(i)+'.json': b'{}\n' for i in range(35598)}
        files[pipeline.bindings.OUTPUT+'index.json'] = pipeline.bindings.encode(dict(scope=pipeline.bindings.FULL,
            model_count=310, task_count=16740, shards=[{}]*66, scientific_matrix_complete=False,
            native_resource_admission_complete=False, accounted_parent_catalog=dict(p6_full_numeric_completion=False, partial_numeric_parent_count=10)))
        files[base+'window-group-plan-v1/index.json'] = pipeline.bindings.encode(dict(group_count=1674, groups=[{}]*1674))
        files[base+'window-control-v1/plan.json'] = pipeline.bindings.encode(dict(source_model_count=310, source_task_count=16740,
            case_ids=['serial_0', *['parallel_'+str(i) for i in range(10)]]))
        return files

    def test_10_traversal_and_noncanonical_last_file_are_refused_before_mkdir(self):
        for mode in ('path', 'canonical', 'large'):
            files = self.fixture_files(); key = next(iter(files)); files.pop(key)
            name, raw = (pipeline.bindings.BASE+'../escape.json', b'{}\n') if mode == 'path' else \
                        (key, b'{ }\n' if mode == 'canonical' else b' '*(1024**2+1))
            files[name] = raw
            with tempfile.TemporaryDirectory() as temporary:
                target = Path(temporary)/'projection'
                with self.subTest(mode=mode), self.assertRaises(ValueError): pipeline.write_projection(files, target)
                self.assertFalse(target.exists())

    def test_11_false_scientific_promotion_and_missing_control_are_refused(self):
        for mode in ('promote', 'control'):
            files = self.fixture_files()
            if mode == 'promote':
                name = pipeline.bindings.OUTPUT+'index.json'; value = __import__('json').loads(files[name])
                value['scientific_matrix_complete'] = True
            else:
                name = pipeline.bindings.BASE+'window-control-v1/plan.json'; value = __import__('json').loads(files[name]); value['case_ids'].pop()
            files[name] = pipeline.bindings.encode(value)
            with tempfile.TemporaryDirectory() as temporary:
                target = Path(temporary)/'projection'
                with self.subTest(mode=mode), self.assertRaises(ValueError): pipeline.write_projection(files, target)
                self.assertFalse(target.exists())


if __name__ == '__main__': unittest.main()
