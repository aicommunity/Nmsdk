import sys,json,unittest
from pathlib import Path
if __name__=='__main__':
 sys.path.insert(0,'/home/user/timelearner-refactor/readbacks/s10-resource-budgets-elder-a2/source')
 suite=unittest.defaultTestLoader.loadTestsFromNames(['Scripts.StructTrain.TimeLearner.tests.test_resource_reservations.ResourceReservationsTest','Scripts.StructTrain.TimeLearner.tests.test_resource_budgets.ResourceBudgetsTest'])
 with Path('/home/user/timelearner-refactor/readbacks/s10-resource-budgets-elder-a2/tests.log').open('w') as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 value={'tests':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped)}
 Path('/home/user/timelearner-refactor/readbacks/s10-resource-budgets-elder-a2/tests.json').write_text(json.dumps(value,indent=2)+'\n')
 sys.exit(0 if r.wasSuccessful() and r.testsRun==30 and not r.skipped else 2)
