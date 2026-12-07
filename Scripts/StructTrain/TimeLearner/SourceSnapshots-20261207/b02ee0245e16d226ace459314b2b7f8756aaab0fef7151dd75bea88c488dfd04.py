from pathlib import Path
import os,sys,json,importlib.metadata
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']);P=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-01-revision7-preparation-a1');P.mkdir(exist_ok=True)
sys.path[:0]=[str(R),str(T/'tl-document-plot-libs-py312-20261201')];os.environ['MPLCONFIGDIR']=str(P/'mpl-config')
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.runtime import file_record
source=Path('Y:/Nmsdk-StructTrainExpData/cache/timelearner/M40-Classic-Branch-new-negative-panels-16-gallery-20261201/prepared/sources.json')
before=file_record(source)
report=render(source,P/'additional-panel-LT-r2',channel_source='lt_potential',decision_thresholds={'classic-new-foils':.018309197125642718,'branch-new-foils':.07104421360862034})
assert len(report['figures'])==16 and file_record(source)==before
record=dict(kind='timelearner_revision7_LT_artifact_preparation',schema_version=1,figure_manifest=file_record(P/'additional-panel-LT-r2/manifest.json'),source=before,observations=16,publication_width_inches=6.35,package_versions={n:importlib.metadata.version(n)for n in ['matplotlib','numpy','Pillow','python-docx']},local_artifact_generation=True,numerical_or_integration_server_acceptance=False,visual_QA_complete=False,DOCX_release=False,previous_artifact_attempt=dict(directory=str(P/'additional-panel-LT'),failure='HTML relpath between local drive and SMB was unsupported; source observations unchanged; no Native calculations repeated'))
(P/'LT-preparation.json').write_text(json.dumps(record,indent=2)+'\n','utf8');print(json.dumps(record))
