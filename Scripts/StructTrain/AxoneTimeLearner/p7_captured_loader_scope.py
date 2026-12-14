"""Read the exact retained466 loader profile without rewriting its evidence.

The legacy offscreen validator remains unchanged. The additional route is
restricted to the eleven already closed control manifests and their context.
It grants neither Native execution nor equivalence of arbitrary Qt modes.
"""
from copy import deepcopy
from pathlib import PureWindowsPath
from types import FunctionType, ModuleType, SimpleNamespace

FAMILY = 'p7wc-4683d09e-42780600b185'
ROOT = '4683d09e347a2fcbfe3e8cdf60458204e24365ba'
FINGERPRINT = '5eed0136ae0b2f571044fa78b5b668d21f9c1781821f822ea40bfb5a7bbcca82'
DATA = PureWindowsPath(r'E:\Nmsdk-AxoneTimeLearner-Data')
VIEW = PureWindowsPath(r'C:\Projects\nmsdk-axone-sdks\4683d09e-p7read-01')
CASES = ('serial_0', *('parallel_'+str(i) for i in range(10)))
PROFILE = 'P7-retained466-exact-null-qt-platform-v1'


def need(condition, reason):
    if not condition:raise ValueError('P7_captured_loader_'+reason)


class CapturedLoaderScope:
    def __init__(self, context, controls):
        need(context['execution_root'] == ROOT and context['artifact_fingerprint'] == FINGERPRINT and
             PureWindowsPath(context['source_root']) == VIEW and set(controls) == set(CASES),
             'exact_complete466_context')
        self.context = deepcopy(context)
        self.environments = {}
        common = None
        for case in CASES:
            suffix = 's0' if case == 'serial_0' else 'p'+case.split('_')[1]
            directory = DATA/'Runtime'/(FAMILY+'-'+suffix+'-01')
            manifest = controls[case]['manifest']
            need(PureWindowsPath(manifest['executable']['path']).parent == directory and
                 manifest['windows_source_root'] == str(VIEW) and
                 manifest['source_closure'] == context['source_closure'], 'exact_retained_manifest')
            value = manifest['loader_environment']
            need(type(value) is dict and set(value) == {'PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM'} and
                 type(value['PATH']) is str and value['PATH'] and '\0' not in value['PATH'] and
                 value['QT_PLUGIN_PATH'] is None and value['QT_QPA_PLATFORM'] is None,
                 'recorded_null_qt_profile')
            need(common is None or value == common, 'all_eleven_same_recorded_loader')
            common = deepcopy(value)
            self.environments[str(directory)] = deepcopy(value)

    def retained(self, context, directory, value):
        need(context == self.context and str(directory) in self.environments and
             str(PureWindowsPath(directory)) == str(directory) and
             value == self.environments[str(directory)], 'exact_closed_profile_scope')
        return deepcopy(value)

    def summary(self):
        return dict(profile_id=PROFILE, control_family=FAMILY, actual_cases=11,
                    QT_PLUGIN_PATH=None, QT_QPA_PLATFORM=None,
                    artifact_offscreen_profile_preserved=True,
                    retained_manifests_rewritten=False, arbitrary_Qt_modes_accepted=False,
                    runtime_environment_equivalence_claimed=False, native_execution_authorized=False)


def clone_bridge(original, scope):
    """Keep every original manifest/capture statement and its real namespace."""
    value = ModuleType(original.__name__+'_captured466_loader')
    value.__dict__.update(original.__dict__)
    old_prospective = original.prospective_gate
    # This private copy is callable only after the directory/context/complete
    # environment have matched one of the eleven retained manifestations.
    permitted = dict(original.prospective_gate.__globals__)
    permitted['loader'] = lambda environment:deepcopy(environment)
    captured_prospective = FunctionType(old_prospective.__code__, permitted, old_prospective.__name__,
                                        old_prospective.__defaults__, old_prospective.__closure__)

    def prospective(context, directory, *, loader_environment):
        if type(loader_environment) is dict and loader_environment.get('QT_QPA_PLATFORM') is None:
            retained = scope.retained(context, directory, loader_environment)
            return captured_prospective(context, directory, loader_environment=retained)
        return old_prospective(context, directory, loader_environment=loader_environment)

    value.prospective_gate = prospective
    for name in ('gate_binding', 'captured_files', 'all_controls'):
        function = getattr(original, name)
        setattr(value, name, FunctionType(function.__code__, value.__dict__, name,
                                         function.__defaults__, function.__closure__))
    need(value.loader is original.loader, 'legacy_loader_must_remain_strict')
    return value


def clone_guard(original, bridge):
    """Retain the complete postflight body and its dynamic preflight callback."""
    value = SimpleNamespace(bridge=bridge, preflight=original.preflight)
    namespace = dict(original.postflight.__globals__)
    namespace['bridge'] = bridge
    namespace['preflight'] = lambda *args, **kwargs:value.preflight(*args, **kwargs)
    function = original.postflight
    value.postflight = FunctionType(function.__code__, namespace, 'postflight',
                                    function.__defaults__, function.__closure__)
    return value
