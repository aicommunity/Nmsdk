from pathlib import Path
import os, sys, json, gc, hashlib, subprocess, traceback, copy
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
base = Path('C:/Projects/TimeLearnerWorker')
tools = base / 'source-retained-alias-recovery-a1'
sys.path.insert(0, str(tools))
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, runtime_content_identity, digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256

def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')

name = 'windows-elder-recognition-images-diff-a2'
out = base / 'jobs' / name
controls = base / 'controls/elder-recognition-images-diff-a2'
previous = base / 'jobs/windows-elder-single-sweep-baseline8-a1'

def git(*args):
    return subprocess.check_output(['git', '-C', str(controls), *args], creationflags=subprocess.CREATE_NO_WINDOW, stderr=subprocess.PIPE).decode().strip()

if len(sys.argv) > 1 and sys.argv[1] == 'compare':
    retained = load(base / 'jobs/windows-elder-retained-physical-export-a2/prepared.json')
    source_path = Path(retained['source_file']['path'])
    recognition_path = previous / 'native/model.json'
    before = {'source': file_record(source_path), 'recognition': file_record(recognition_path)}
    assert before['source'] == retained['source_file']
    # Diagnostic projection only. Full original and recognition documents were
    # already parsed by the original production prepare/audit. No PASS is
    # manufactured from this low-memory projection.
    import mmap, re
    def image_sections(path):
        rows=[]
        pattern=re.compile(rb'"neuron"\s*:\s*\{\s*"class_definitions"\s*:\s*')
        with path.open('rb') as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as mapped:
            for match in pattern.finditer(mapped):
                assert len(rows)<8, 'diagnostic_section_count_limit'
                start=match.end(); window=mapped[start:start+16*1024*1024]
                decoder=json.JSONDecoder()
                definitions,consumed=decoder.raw_decode(window.decode('utf-8'))
                assert isinstance(definitions,list) and len(definitions)<=4096
                rows.append({'offset': start, 'wire_bytes': consumed, 'definitions': definitions})
        return rows
    source_sections=image_sections(source_path)
    recognition_sections=image_sections(recognition_path)
    assert len(source_sections)==1 and len(recognition_sections)==2, (len(source_sections),len(recognition_sections))
    source_images=source_sections[0]['definitions']
    recognition_images=recognition_sections[0]['definitions']
    assert recognition_sections[1]['definitions']==source_images
    source_revision='d26d9620dd453539c2446b41fcc2f07d971115bd045206b8dda7497f525d5caa'
    recognition_revision=None
    write(out/'projection.json',{'scope': 'diagnostic only; not a full document/schema audit',
        'source_sections': [{k:v for k,v in s.items() if k!='definitions'} for s in source_sections],
        'recognition_sections': [{k:v for k,v in s.items() if k!='definitions'} for s in recognition_sections]})
    write(out / 'source-class-definitions.json', source_images)
    write(out / 'recognition-class-definitions.json', recognition_images)
    left, right = _images(source_images), _images(recognition_images)
    differences = []
    def compare(a, b, path):
        if a == b:
            return
        if len(differences) >= 160:
            raise RuntimeError('diagnostic_difference_limit_exceeded')
        if isinstance(a, dict) and isinstance(b, dict):
            for key in sorted(set(a) | set(b)):
                if key not in a or key not in b:
                    differences.append({'path': path + '/' + key, 'missing': 'source' if key not in a else 'recognition'})
                else:
                    compare(a[key], b[key], path + '/' + key)
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for index, (x, y) in enumerate(zip(a, b)):
                compare(x, y, path + '/' + str(index))
        elif isinstance(a, str) and isinstance(b, str) and max(len(a), len(b)) > 700:
            offset = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            differences.append({'path': path, 'source_length': len(a), 'recognition_length': len(b), 'first_offset': offset,
                                'source_context': a[max(0, offset-180):offset+300], 'recognition_context': b[max(0, offset-180):offset+300],
                                'source_sha256': hashlib.sha256(a.encode()).hexdigest(), 'recognition_sha256': hashlib.sha256(b.encode()).hexdigest()})
        else:
            differences.append({'path': path, 'source': a, 'recognition': b})
    left_names = {v['name']: v for v in source_images}
    right_names = {v['name']: v for v in recognition_images}
    compare(left_names, right_names, '/class_definitions_by_name')
    after = {'source': file_record(source_path), 'recognition': file_record(recognition_path)}
    assert before == after
    result = {'source_revision': source_revision, 'recognition_revision': recognition_revision,
              'definition_count': {'source': len(source_images), 'recognition': len(recognition_images)},
              'same_order': [v['name'] for v in source_images] == [v['name'] for v in recognition_images],
              'raw_equal': source_images == recognition_images,
              'validated_storage_semantics_equal': left == right,
              'semantic_sha256': {'source': canonical_model_sha256(left), 'recognition': canonical_model_sha256(right)},
              'differences': differences, 'source_files_before': before, 'source_files_after': after,
              'comparison_scope': 'storage image definitions only; no recognition acceptance or training/scientific verdict',
              'scientific_verdict': None}
    write(out / 'comparison.json', result)
    sys.exit(0)

assert not out.exists() and not controls.exists()
assert load(previous / 'terminal.json')['native_baseline8_passed'] is False
assert load(previous / 'native-process-result.json')['all_processes_closed']
assert load(previous / 'audit-process-result.json')['all_processes_closed']
out.mkdir(); controls.mkdir(); (out / 'tmp').mkdir()
os.environ['TMPDIR'] = str(out / 'tmp')
write(controls / 'scope.json', {'scope': 'read-only actual retained storage images comparison', 'memory_bytes': 2*1024**3,
                               'maximum_processes': 32, 'wall_seconds': 600, 'scientific_verdict': None})
(controls / 'producer.py').write_bytes(Path(__file__).read_bytes())
(controls / '.gitattributes').write_text('* -text\n')
closure = source_closure(tools)
assert closure['root']['head'] == 'a7ba969781bb8cdf50bdab3276985fad394cd84c'
manifest = copy.deepcopy(load(base / 'controls/elder-single-sweep-baseline8-a1/python-runtime.json'))
assert manifest['source_closure'] == closure
manifest['app_ini'] = file_record(controls / 'scope.json')
manifest['build_flags']['role'] = 'read_only_actual_Elder_storage_definition_difference'
manifest['runtime_identity'] = runtime_content_identity(manifest)
manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
write(controls / 'python-runtime.json', manifest)
git('init', '-q'); git('config', 'user.name', 'TimeLearner Agent'); git('config', 'user.email', 'timelearner@local')
git('config', 'core.autocrlf', 'false'); git('add', '-f', '.'); git('commit', '-qm', 'Declare read-only comparison of actual retained Elder image definitions')
write(out / 'controls.json', {'commit': git('rev-parse', 'HEAD'), 'directory': str(controls)})
passed = False
try:
    for key, value in manifest['loader_environment'].items():
        if value is None: os.environ.pop(key, None)
        else: os.environ[key] = value
    result = execute(manifest, ['-B', '-X', 'utf8', str(controls / 'producer.py'), 'compare'], tools, out / 'process',
                     memory_bytes=2*1024**3, maximum_processes=32, maximum_wall_seconds=600,
                     lock_file=base / 'locks/worker.lock', cooperative_capture=False)
    write(out / 'process-result.json', result)
    assert result['execution'] == 'completed' and result['all_processes_closed'] and result['validity'] == 'valid', result
    assert source_closure(tools) == closure
    passed = True
except Exception as error:
    write(out / 'exception.json', {'reason': type(error).__name__ + ': ' + str(error), 'traceback': traceback.format_exc()})
    raise
finally:
    write(out / 'terminal.json', {'read_only_comparison_passed': passed, 'scientific_verdict': None, 'whole_plan_complete': False})
print(json.dumps({'job': name, 'passed': passed, 'controls': git('rev-parse', 'HEAD'), 'comparison': load(out / 'comparison.json')}))
