from pathlib import Path
import json
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-terminal-physical-data8-win-a1'
controls=base/'controls/terminal-physical-data8-win-a1'
closure=json.loads((controls/'source-closure.json').read_bytes())
rows={}
for role in closure:
    repo=source if role=='root' else source/role
    rows[role]=dict(git_directory=(repo/'.git').is_dir(),alternates=(repo/'.git/objects/info/alternates').exists(),common_directory_file=(repo/'.git/commondir').exists())
assert len(rows)==8 and all(x['git_directory'] and not x['alternates'] and not x['common_directory_file'] for x in rows.values())
print(json.dumps(dict(private_Git_roots=rows,policy_checks=json.loads((controls/'git-policy-hydration.json').read_bytes()),source_untouched=True,compiled_tests_executed=False)))
