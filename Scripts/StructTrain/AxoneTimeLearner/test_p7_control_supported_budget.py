"""Only new process-budget checks; keep the ten accepted source-role cases."""
import ast
import copy
import json
import os
from pathlib import Path
import sys
import unittest

import p7_recovered_control_operational as op
import p7_recovered_control_operational_entry as entry
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


class Normalize(ast.NodeTransformer):
    def __init__(self):self.changed_caps=0
    def visit_Constant(self,node):
        if type(node.value) is str:node.value=node.value.replace('p7-recovered-control453','p7-recovered-control452')
        return node
    def visit_keyword(self,node):
        if node.arg=='maximum_processes' and isinstance(node.value,ast.Constant) and node.value.value==64:
            node.value.value=96;self.changed_caps+=1
        return self.generic_visit(node)


def inputs():
    path=Path(os.environ['AXONE_P7_RECOVERED_POLICY']);p=json.loads(path.read_bytes())
    old=json.loads(Path(p['retained_preflight']['proof']['path']).read_bytes())
    return path.parent,p,old


class SupportedP7BudgetTests(unittest.TestCase):
    def test_only_the_control_process_cap_and_owned_namespace_change(self):
        own,p,old=inputs()
        prior=Path(p['retained_preflight']['source']['path']).parent/'p7_recovered_control_operational.py'
        left={n.name:n for n in ast.parse(prior.read_bytes()).body if isinstance(n,ast.FunctionDef)}
        right={n.name:n for n in ast.parse(Path(op.__file__).read_bytes()).body if isinstance(n,ast.FunctionDef)}
        self.assertEqual(set(left),set(right));normalizer=Normalize()
        for name in left:
            with self.subTest(name=name):self.assertEqual(ast.dump(left[name]),ast.dump(normalizer.visit(right[name])))
        self.assertEqual(normalizer.changed_caps,1)
        plan=op.plan(old['preflight'],old['plan']['source_binding'],p['python'])
        self.assertEqual(plan['control_counts'],dict(serial=1,parallel=10,scientific_primary_replicates=0))
        self.assertEqual(plan['commands']['control']['maximum_processes'],64)
        self.assertEqual(plan['commands']['control']['entry'],old['plan']['commands']['control']['entry'])
        self.assertEqual(plan['commands']['control']['arguments'],old['plan']['commands']['control']['arguments'])
        expected=copy.deepcopy(op.LIMITS);expected['control']=(26*1024**3,64,391000)
        self.assertEqual(op.LIMITS,expected);self.assertEqual(entry.LIMITS,expected)

    def test_supported_64_process_job_exits_naturally_without_models(self):
        own,p,old=inputs();out=entry.locations('preflight')[3]/'supported-budget-probe'
        with OwnedWorker(python=sys.executable,entry=own/'owned-budget-probe453.py',arguments=[],output=out,
                         memory_bytes=64*1024**2,maximum_processes=64,maximum_wall_seconds=30) as job:
            result=job.wait()
        self.assertEqual(result['execution'],'completed');self.assertEqual(result['validity'],'valid')
        self.assertEqual(result['returncode'],0);self.assertTrue(result['all_processes_closed'])
        self.assertFalse(result['descendants_terminated'])
        limits=json.loads((out/'limits-before-exec.json').read_bytes())
        self.assertEqual(limits['maximum_processes'],64)


if __name__=='__main__':unittest.main()
