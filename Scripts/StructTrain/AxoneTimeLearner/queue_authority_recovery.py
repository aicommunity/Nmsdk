"""Fail-closed optional observation reads and one finite bootstrap handoff."""
import copy,json,time

QUEUE_SOURCE='174170e8c61427766897a4c3b658dc0b8ef3a3a1'
SCIENCE_SOURCE='2d04f864c50668c291dc60a165a0fe94d2f7835a'
COMPILED_ROOT='b80d969ba8fdd93227673bb6a48047aa28b70c42'
PLAN_BIN='9b515db21b73d03de3cb59d4ea59e97133222918'
INITIAL={1:'RYZEN7-5825U',2:'MINIPC',3:'AQUA3060'}

class OptionalDocumentReader:
    def __init__(self,load,on_denial=None,maximum_paths=64):
        self.load=load;self.on_denial=on_denial;self.maximum_paths=maximum_paths;self.denials={}
    def read(self,path):
        try:return self.load(path)
        except(FileNotFoundError,json.JSONDecodeError):return None
        except PermissionError as error:
            key=str(path)
            if key not in self.denials:
                if len(self.denials)>=self.maximum_paths:raise RuntimeError('queue_optional_observation_path_budget')from error
                self.denials[key]=dict(path=key,count=0,first_unix=time.time())
            row=self.denials[key];row.update(count=row['count']+1,last_unix=time.time(),errno=error.errno,winerror=getattr(error,'winerror',None))
            if self.on_denial is not None:self.on_denial(self.snapshot())
            # Unknown observation never admits a new assignment. The next
            # normal poll may read a newly closed atomic availability file.
            return None
    def snapshot(self):return copy.deepcopy(list(self.denials.values()))

def predecessor_valid(value,plan):
    def need(ok,why):
        if not ok:raise ValueError('queue_recovery_'+why)
    need(value.get('kind')=='axone_peer_main_dynamic_queue'and value.get('finished')is True and value.get('complete')is False,'terminal_failed_predecessor')
    need(value.get('queue_source_commit')==QUEUE_SOURCE and value.get('scientific_producer_root')==SCIENCE_SOURCE and
        value.get('compiled_root_commit')==COMPILED_ROOT and value.get('last_bin_commit')==PLAN_BIN,'same_published_inputs')
    need(value.get('training_repeated')is False and value.get('original_g00_repeated')is False and
        value.get('models_executed_by_authority')is False and value.get('original_runtime_uncertainty_preserved')is True,'preserved_scope')
    need(value.get('failures')==[]and value.get('reader_jobs')=={},'no_failed_or_live_readers')
    error=value.get('error','');need(type(error)is str and 'PermissionError'in error and 'availability.json'in error,'specific_observation_failure')
    rows=value.get('groups');need(type(rows)is list and len(rows)==3,'only_original_bootstrap')
    for row,(ordinal,node)in zip(rows,INITIAL.items()):
        need(row==dict(group_ordinal=ordinal,execution_node=node,condition_ids=plan['groups'][ordinal-1]['condition_ids'],phase='bootstrap'),'unchanged_bootstrap_row')
    need(value.get('maximum_nodes')==3 and value.get('maximum_readers')==2,'same_concurrency')
    return True
