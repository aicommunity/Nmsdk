import sys,json
from pathlib import Path
sys.path.insert(0,'C:\\Users\\Bakhshiev\\.codex\\worktrees\\tl-storage-maintenance\\nmsdk-git')
from Scripts.StructTrain.TimeLearner.workers.retire_migrated_results import main
main(json.loads(Path('C:\\Users\\Bakhshiev\\AppData\\Local\\Temp\\tl-postmigration-local-report-retirement-20261207-a2\\spec.json').read_bytes()))
