"""Exercise the actual PowerShell inventory guard without starting its controller."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = 'e61b9117958195a44f1b07d0f298c6d9ad79cb84'


class CompletedP6Inventory(unittest.TestCase):
    def setUp(self):
        self.value = dict(kind='axone_local_evaluation_group_matrix_dispatch', root_commit=ROOT,
            analysis_complete=True, evaluation_matrix_complete=True,
            cases=[dict(case_id=f'span{span}_{initial}_{method}')
                   for span in (25,50,100,200,480) for initial in ('uniform','hetero')
                   for method in ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')],
            native_groups=[dict(span_ms=span) for span in (25,50,100,200,480)])

    def accepted(self, value):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'inventory.json'
            path.write_text(json.dumps(value), encoding='utf-8')
            producer = Path(__file__).with_name('Resume-Server15MainGroupMatrix.ps1')
            command = ("$t=$null;$e=$null;$a=[Management.Automation.Language.Parser]::ParseFile('" +
                str(producer) + "',[ref]$t,[ref]$e);if($e.Count){exit 9};" +
                "$f=$a.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and " +
                "$n.Name -eq 'Assert-CompletedP6Inventory'},$true);if(!$f){exit 9};" +
                ". ([scriptblock]::Create($f.Extent.Text));$v=Get-Content -LiteralPath '" + str(path) +
                "' -Raw|ConvertFrom-Json;try {Assert-CompletedP6Inventory $v '" + ROOT +
                "';exit 0}catch {exit 3}")
            result = subprocess.run(['powershell.exe','-NoProfile','-Command',command],
                capture_output=True, timeout=30)
            self.assertIn(result.returncode, (0,3), result.stderr.decode(errors='replace'))
            return result.returncode == 0

    def test_exact_five_spans_and_fifty_cases(self):
        self.assertTrue(self.accepted(self.value))

    def test_missing_and_duplicate_case(self):
        for duplicate in (False, True):
            value = copy.deepcopy(self.value)
            value['cases'].pop()
            if duplicate:
                value['cases'].append(value['cases'][0])
            self.assertFalse(self.accepted(value))

    def test_missing_and_duplicate_span(self):
        for duplicate in (False, True):
            value = copy.deepcopy(self.value)
            value['native_groups'].pop()
            if duplicate:
                value['native_groups'].append(value['native_groups'][0])
            self.assertFalse(self.accepted(value))

    def test_unfinished_wrong_kind_and_wrong_execution_root(self):
        for key in ('analysis_complete','evaluation_matrix_complete','kind','root_commit'):
            value = copy.deepcopy(self.value)
            value[key] = False
            self.assertFalse(self.accepted(value))


if __name__ == '__main__':
    unittest.main()
