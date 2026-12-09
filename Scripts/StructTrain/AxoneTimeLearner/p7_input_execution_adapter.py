"""Explicit P7 Python entry routing; neural algorithms and SDK files stay frozen."""
import ast
from contextlib import contextmanager
import copy
import importlib
import hashlib
from pathlib import Path
import re
import sys

BASE = {
    'slot': ('run_robustness_control_slot.py','4a14ef3158e1c8da1a6c8ef26ad4626495de06f2'),
    'gate': ('Run-Server15NativeGate.py','cc13973db7a0054960a4dfb01be083a8ec58581d'),
    'case_reader': ('Analyze-Server15RobustnessWindowControl.py','6de04d3a0b3e8d4c0b066fdf663f9a46df81f8a7'),
}
DOMAIN='P7-exact-inputs64-bytes32MiB-v1-scoped-v2'


def need(condition,reason):
    if not condition:raise ValueError('P7_input_entry_'+reason)


def checked(role,raw):
    need(role in BASE and type(raw) is bytes and 0<len(raw)<=1024**2,'base_source_size')
    raw=raw.replace(b'\r\n',b'\n')
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==BASE[role][1],
         'base_source_changed')
    return raw


def route_controller(tree):
    """Change slot entry and case-reader OwnedWorker entry, retaining parity reader."""
    tree=copy.deepcopy(tree);worker=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='worker')
    changes=[]
    for node in ast.walk(worker):
        if isinstance(node,ast.Assign) and [ast.unparse(t) for t in node.targets]==['entry']:
            need(ast.unparse(node.value)=="x.source / c.b.h.SCRIPTS / 'run_robustness_control_slot.py'",'original_slot_entry')
            node.value=ast.parse('Path(PROFILE_SLOT_ENTRY)',mode='eval').body;changes.append('slot')
        if isinstance(node,ast.Call) and ast.unparse(node.func)=='OwnedWorker':
            entry=next(k for k in node.keywords if k.arg=='entry')
            if ast.unparse(entry.value)=='reader':
                entry.value=ast.parse('Path(PROFILE_CASE_READER_ENTRY)',mode='eval').body;changes.append('case_reader')
    need(sorted(changes)==['case_reader','slot'],'exact_two_controller_entry_changes')
    return ast.fix_missing_locations(tree)


def route_slot(raw):
    tree=ast.parse(checked('slot',raw));changes=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Assign) and [ast.unparse(t) for t in node.targets]==['command']:
            need(isinstance(node.value,ast.List) and len(node.value.elts)==6 and
                 ast.unparse(node.value.elts[4])=="str(source / c.b.h.SCRIPTS / 'Run-Server15NativeGate.py')",
                 'original_gate_command')
            node.value.elts[4]=ast.parse('str(PROFILE_GATE_ENTRY)',mode='eval').body;changes.append('gate')
    need(changes==['gate'],'exact_one_slot_entry_change')
    return ast.fix_missing_locations(tree)


def family(root,condition):
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}',root) and
         type(condition) is str and re.fullmatch('[A-Za-z0-9_]+',condition),'explicit_family_input')
    # Keep the original bounded name grammar; separate the failed old attempt
    # through an explicit declared domain, not a change to the scientific case.
    return 'p7wc-'+root[:8]+'-'+hashlib.sha256((condition+'\0'+DOMAIN).encode()).hexdigest()[:12]


def project_names(value,root,condition):
    old='p7wc-'+root[:8]+'-'+hashlib.sha256(condition.encode()).hexdigest()[:12]
    new=family(root,condition)
    def project(item):
        if isinstance(item,dict):return {key:project(row) for key,row in item.items()}
        need(type(item) is str and item.startswith(old+'-'),'original_named_output')
        return new+item[len(old):]
    return project(value)


def project_preflight(value):
    value=copy.deepcopy(value)
    old='p7wc-'+value['context']['execution_root'][:8]+'-'+hashlib.sha256(value['controlled_condition_id'].encode()).hexdigest()[:12]
    need(value['control_family']==old,'original_preflight_family')
    value['control_family']=family(value['context']['execution_root'],value['controlled_condition_id'])
    return value


@contextmanager
def installed_bundle(capacity,raw,*,create_receipt=None,verify_receipt=None,profile_scope=None):
    """Use the same qualified module in gate/readers; restore imports on exit."""
    original=importlib.import_module(capacity.BASE_MODULE)
    package=importlib.import_module(capacity.BASE_MODULE.rsplit('.',1)[0])
    need(getattr(package,'native_input_bundle') is original,'original_package_alias')
    adapted=capacity.module(raw)
    need(verify_receipt is None or callable(profile_scope),'explicit_profile_scope_required')
    if create_receipt is not None:
        original_create=adapted.create
        def create(rows,destination):
            result=original_create(rows,destination)
            create_receipt(rows,Path(destination),result)
            return result
        adapted.create=create
    if verify_receipt is not None:
        original_verify=adapted.verify_gate
        def verify(gate):
            selected=profile_scope(Path(gate))
            need(type(selected) is bool,'explicit_profile_scope_boolean')
            if not selected:
                # Historical P6/P4 archives keep their original32-member
                # validator and have no retrospective new-profile requirement.
                return original.verify_gate(gate)
            result=original_verify(gate);verify_receipt(Path(gate));return result
        adapted.verify_gate=verify
    sys.modules[capacity.BASE_MODULE]=adapted;package.native_input_bundle=adapted
    try:yield adapted
    finally:
        need(sys.modules[capacity.BASE_MODULE] is adapted and package.native_input_bundle is adapted,'adapted_alias_changed')
        sys.modules[capacity.BASE_MODULE]=original;package.native_input_bundle=original
