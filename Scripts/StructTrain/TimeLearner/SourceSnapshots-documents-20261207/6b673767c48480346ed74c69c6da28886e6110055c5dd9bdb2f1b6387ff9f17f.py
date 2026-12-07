"""Closed gallery catalogue identity and reused-native source selection."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from ..linux_data2_cadence_gallery import catalogue_cases,restoration_policy
from ..portable_primary import ALIAS_ADAPTER,RETAIN_ALIASES,create_native_bundle,restore_native_bundle


class CatalogueCasesTest(unittest.TestCase):
    def balanced(self):
        rows=[dict(case_id=p+'-'+str(i),model_revision='a'*64,threshold=.07,native_member_prefix=(
            'reused-original/'if p=='reset'and i<2 else'cadence/')+p+'-'+str(i)+'/run/native')
            for p in ('reset','preserve')for i in range(8)]
        return dict(kind='timelearner_closed_frozen_orders_primary',schema_version=2,
            model_revision='a'*64,complete_conditions=16,complete_observations=128,rows=rows)

    def test_reused_and_new_cases_have_distinct_exact_native_roots(self):
        c=self.balanced();before=deepcopy(c);rows=catalogue_cases(c)
        self.assertEqual(len(rows),16);self.assertEqual(c,before)
        self.assertEqual(rows[0]['native_member_prefix'],'reused-original/reset-0/run/native')
        self.assertEqual(rows[-1]['native_member_prefix'],'cadence/preserve-7/run/native')

    def test_legacy32_without_explicit_native_prefix_retains_original_layout(self):
        c=dict(kind='timelearner_closed_frozen_cadence_primary',schema_version=2,
            model_revision='a'*64,complete_conditions=32,complete_observations=256,
            rows=[dict(phase='case-'+str(i),model_revision='a'*64,threshold=.07)for i in range(32)])
        self.assertEqual(catalogue_cases(c)[17]['native_member_prefix'],'cadence/case-17/run/native')

    def test_split_volume_orders_read_the_producers_native_output_layout(self):
        c=self.balanced()
        for row in c['rows']:
            row['native_member_prefix']='native-output/'+row['case_id']+'/run/native'
        before=deepcopy(c);rows=catalogue_cases(c)
        self.assertEqual(c,before)
        self.assertEqual({row['native_member_prefix']for row in rows},
            {'native-output/'+p+'-'+str(i)+'/run/native'for p in ('reset','preserve')for i in range(8)})

    def test_split_layout_is_not_inferred_for_a_cyclic32_catalogue(self):
        c=dict(kind='timelearner_closed_frozen_cadence_primary',schema_version=2,
            model_revision='a'*64,complete_conditions=32,complete_observations=256,
            rows=[dict(phase='case-'+str(i),model_revision='a'*64,threshold=.07,
                native_member_prefix='native-output/case-'+str(i)+'/run/native')for i in range(32)])
        with self.assertRaisesRegex(ValueError,'native_member_binding'):catalogue_cases(c)

    def test_duplicate_missing_unexpected_and_wrong_total_cases_are_rejected(self):
        for mutation in ('duplicate','missing','unexpected','total'):
            c=self.balanced()
            if mutation=='duplicate':c['rows'][1]=deepcopy(c['rows'][0])
            if mutation=='missing':c['rows'].pop()
            if mutation=='unexpected':
                c['rows'][0]=dict(case_id='unrelated',model_revision='a'*64,threshold=.07,native_member_prefix='cadence/unrelated/run/native')
            if mutation=='total':c['complete_observations']=127
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):catalogue_cases(c)

    def test_missing_escaped_absolute_or_cross_case_native_root_is_rejected(self):
        for prefix in (None,'../outside/run/native','/absolute/run/native','cadence/reset-1/run/native',
                       'native-output/reset-1/run/native'):
            c=self.balanced()
            if prefix is None:del c['rows'][0]['native_member_prefix']
            else:c['rows'][0]['native_member_prefix']=prefix
            with self.subTest(prefix=prefix),self.assertRaises(ValueError):catalogue_cases(c)

    def test_unknown_kind_and_wrong_schema_cannot_be_read_as_legacy(self):
        for key,value in [('kind','unknown'),('schema_version',True),('schema_version',3)]:
            c=self.balanced();c[key]=value
            with self.subTest(field=key),self.assertRaises(ValueError):catalogue_cases(c)

    def test_changed_model_or_threshold_is_rejected_even_when_cases_still_match(self):
        for key,value in [('model_revision','b'*64),('threshold',.08),('threshold',True),('threshold',float('nan'))]:
            c=self.balanced();c['rows'][3][key]=value
            with self.subTest(field=key,value=value),self.assertRaises(ValueError):catalogue_cases(c)


class RestorationPolicyTest(unittest.TestCase):
    def test_existing_request_versions_keep_their_declared_pruning_contract(self):
        for version in (1,2):
            self.assertEqual(restoration_policy(dict(schema_version=version)),ALIAS_ADAPTER)
            with self.assertRaisesRegex(ValueError,'legacy_restoration_override'):
                restoration_policy(dict(schema_version=version,restoration_compatibility=RETAIN_ALIASES))

    def test_explicit_retention_restores_interrupted_regular_alias_without_inventing_an_owner(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary);source=root/'source';source.write_bytes(b'actual interrupted log\n')
            alias='reused-original/reset-1/run/native.events-log/EventsLog/NeuroModeler.INFO'
            bundle=create_native_bundle({alias:source},root/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True)
            primary=root/'bundle/primary.tar.xz';before=primary.read_bytes()
            request=dict(schema_version=3,restoration_compatibility=RETAIN_ALIASES)
            restored=restore_native_bundle(root/'bundle/bundle.json',root/'restored',compatibility=restoration_policy(request))
            self.assertEqual(restored['archive_members_verified'],len(bundle['members']))
            self.assertEqual(restored['omitted_redundant_aliases'],[])
            self.assertEqual((root/'restored'/alias).read_bytes(),source.read_bytes())
            self.assertEqual(primary.read_bytes(),before)
            self.assertFalse(restored['native_execution_attested'])
            self.assertFalse((root/'restored/reused-original/reset-1/run/run-manifest.json').exists())

    def test_unknown_implicit_and_boolean_policies_are_rejected(self):
        for version in (None,True,0,5):
            with self.subTest(version=version),self.assertRaisesRegex(ValueError,'request_schema'):
                restoration_policy(dict(schema_version=version,restoration_compatibility=RETAIN_ALIASES))
        for policy in (None,True,'unknown',''):
            with self.subTest(policy=policy),self.assertRaisesRegex(ValueError,'explicit_restoration_policy'):
                restoration_policy(dict(schema_version=3,restoration_compatibility=policy))

    def test_new_policy_cannot_relabel_an_old_restoration(self):
        with self.assertRaisesRegex(ValueError,'requires_fresh_restore'):
            restoration_policy(dict(schema_version=3,restoration_compatibility=RETAIN_ALIASES,reused_restoration={'cache':'old'}))

    def test_local_volume_request_requires_an_explicit_fresh_restoration(self):
        self.assertEqual(restoration_policy(dict(schema_version=4,restoration_compatibility=RETAIN_ALIASES)),RETAIN_ALIASES)
        with self.assertRaisesRegex(ValueError,'explicit_restoration_policy'):
            restoration_policy(dict(schema_version=4))
        with self.assertRaisesRegex(ValueError,'requires_fresh_restore'):
            restoration_policy(dict(schema_version=4,restoration_compatibility=RETAIN_ALIASES,reused_restoration={}))


if __name__=='__main__':
    unittest.main()
