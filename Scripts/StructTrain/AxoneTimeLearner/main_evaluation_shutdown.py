"""Drain actual retained Popen children after a matrix observation failure."""
import json
from pathlib import Path
import time


def drain_started_children(children,state,save,*,sleep=time.sleep):
    # The caller stops dispatch before entering here. An observer failure must
    # not let its outer Job wrapper kill an otherwise running Native group.
    state['error_phase']='waiting_for_started_children'
    closed=state.setdefault('children_closed_after_error',[])
    poll_errors=state.setdefault('child_poll_errors_after_error',{})
    def observe():
        try:save()
        except Exception as error:state['drain_state_write_error']=repr(error)
    observe()
    while children:
        for key,item in list(children.items()):
            try:code=item['child'].poll()
            except Exception as error:
                # A failed observation is not proof of process termination.
                poll_errors[str(key)]=repr(error);continue
            if code is None:continue
            row=dict(group=key[0],phase=key[1],pid=item['child'].pid,returncode=code,
                     result_path=str(item['path']),terminal_metadata_readable=False)
            for name in ('stdout','stderr'):
                try:item[name].close()
                except Exception as error:row[name+'_close_error']=repr(error)
            try:
                result=json.loads(Path(item['path']).read_bytes())
                row.update(terminal_metadata_readable=True,reported_finished=result.get('finished'),
                           reported_complete=result.get('complete'))
            except Exception as error:row['terminal_metadata_error']=repr(error)
            closed.append(row);del children[key]
            current=state.get('current_'+key[1])
            if isinstance(current,dict) and current.get('group')==key[0]:state['current_'+key[1]]=None
            observe()
        if children:sleep(.25)
    state.update(error_phase='started_children_closed_after_error',started_children_closed_after_error=True)
    observe()
