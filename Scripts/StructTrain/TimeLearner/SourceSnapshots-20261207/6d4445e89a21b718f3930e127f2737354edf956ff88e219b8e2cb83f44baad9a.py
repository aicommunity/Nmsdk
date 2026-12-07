from pathlib import Path
import json
p=Path('C:/Projects/TimeLearnerWorker/controls/classic-policy4-primary-analysis-di55');print(json.dumps(dict(controls_exist=p.exists(),files=[str(q.relative_to(p))for q in p.rglob('*')if q.is_file()]if p.exists()else[],native_or_analysis_started=False)))