"""Closed gallery catalogue identity and reused-native source selection."""
from copy import deepcopy
import unittest

from ..linux_data2_cadence_gallery import catalogue_cases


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
        for prefix in (None,'../outside/run/native','/absolute/run/native','cadence/reset-1/run/native'):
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


if __name__=='__main__':
    unittest.main()
