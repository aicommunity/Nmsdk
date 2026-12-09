"""Project source locations onto an independently verified, byte-identical view.

No compiled/runtime content, eight-repository identity or numerical setting
is changed. The original artifact and the execution read view remain distinct.
"""
import copy
from pathlib import PureWindowsPath


def need(condition,reason):
    if not condition:raise ValueError('P7_read_view_projection_'+reason)


def content(row):
    return dict(bytes=row.get('bytes',row.get('size')),sha256=row['sha256'])


def project_context(context,view,*,current_closure,backend_record,supervisor_record):
    old=PureWindowsPath(context['source_root']);new=PureWindowsPath(view['read_view_root'])
    need(view['kind']=='axone_P7_distinct_complete_source_read_view' and view['schema_version']==1 and
         PureWindowsPath(view['original_source_root'])==old and old!=new and old.parent==new.parent==
         PureWindowsPath('C:/Projects/nmsdk-axone-sdks') and new.name==context['execution_root'][:8]+'-p7read-01' and
         view['execution_root']==context['execution_root'],'explicit_source_roles')
    need(view['original_source_closure']==view['read_view_source_closure']==current_closure==context['source_closure'] and
         all(row['status']=='' and (name=='root' or row['recorded_gitlink']==row['head'])
             for name,row in current_closure.items()),'same_eight_clean_repositories')
    need(view['original_sdk_files_modified'] is False and view['original_executable_recompiled'] is False and
         view['models_executed'] is False and view['runtime_execution_authorized'] is False and
         view['read_view_files']==view['original_files']+len(view['additional_original_Git_sources']) and
         view['all_declared_OWN_sources']>0 and view['runtime_view_projection_still_required'] is True,
         'source_superset_without_artifact_promotion')
    projected=copy.deepcopy(context);projected['source_root']=str(new)
    for key,relative,actual in (
            ('windows_backend','Scripts/StructTrain/TimeLearner/windows_process.py',backend_record),
            ('supervisor','Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',supervisor_record)):
        need(PureWindowsPath(context[key]['path'])==old/PureWindowsPath(relative) and
             PureWindowsPath(actual['path'])==new/PureWindowsPath(relative) and
             content(actual)==content(context[key]),'same_original_'+key+'_bytes')
        projected[key]['path']=str(new/PureWindowsPath(relative))
    # Make the complete permitted delta explicit; callers cannot smuggle a new
    # memory limit, compiler, executable inventory, manifest flag or model state.
    normalized=copy.deepcopy(projected);normalized['source_root']=context['source_root']
    for key in ('windows_backend','supervisor'):normalized[key]['path']=context[key]['path']
    need(normalized==context,'only_three_location_fields_changed')
    return projected


def source_view_admission_tree(tree,view_root):
    """Change only the registered source-directory clause of the frozen reader."""
    import ast
    expected=ast.parse("source == Path(r'C:\\Projects\\nmsdk-axone-sdks')/root[:8]",mode='eval').body
    replacement=ast.parse('source == ACTUAL_READ_VIEW_ROOT',mode='eval').body
    changed=0
    for function in tree.body:
        if isinstance(function,ast.FunctionDef) and function.name=='verify_control':
            class DirectoryClause(ast.NodeTransformer):
                def visit_Compare(self,node):
                    nonlocal changed
                    if ast.dump(node)==ast.dump(expected):
                        changed+=1;return copy.deepcopy(replacement)
                    return self.generic_visit(node)
            DirectoryClause().visit(function)
    need(changed==1 and PureWindowsPath(view_root).parent==PureWindowsPath('C:/Projects/nmsdk-axone-sdks'),
         'one_declared_source_directory_clause')
    return ast.fix_missing_locations(tree)
