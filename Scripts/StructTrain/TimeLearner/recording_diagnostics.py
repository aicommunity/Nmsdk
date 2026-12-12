"""Bound numeric diagnostics to declared addresses, quotas and actual samples."""
import sys
from .native_evidence import require,count,number


class DiagnosticAudit:
    def __init__(self,policy):
        self.policy=policy['diagnostics'];self.streams={};self.paths={};self.samples=self.bytes=0

    def path(self,path):
        require(type(path) is str and any(path.startswith(c+':') and len(path)>len(c)+1
                for c in self.policy['components']),'diagnostic_source_outside_policy')

    def consume(self,record):
        if record['kind']=='record' and record['type']==2:
            schema=record['value']
            if schema['rest_convention']!='diagnostic_raw_native':return
            require(len(schema['channels'])==1,'diagnostic_numeric_schema')
            channel=schema['channels'][0];path=channel['name'];self.path(path)
            require(channel['source']=='addressed_component_numeric:'+path and
                    channel['units']=='model_units_SI_unverified','diagnostic_numeric_source')
            self.streams[record['stream']]=path
        elif record['kind']=='sample_tile' and record['stream'] in self.streams:
            width=8 if record['value_type']=='float64' else 4
            if record['offset']==0:
                self.bytes+=8+width*record['total'];self.samples+=1
                require(self.bytes<=self.policy['maximum_bytes'],'diagnostic_byte_budget_exceeded')
                path=self.streams[record['stream']];time=number(record['time'])
                state=self.paths.setdefault(path,dict(previous=time,seconds=0.))
                if time>=state['previous']:state['seconds']+=time-state['previous']
                state['previous']=time
                tolerance=64*sys.float_info.epsilon*max(1.,state['seconds'])
                require(state['seconds']<=self.policy['maximum_model_seconds']+tolerance,
                        'diagnostic_model_time_budget_exceeded')

    def finish(self,status):
        require(set(status)=={'kind','schema_version','stopped','reason','value_and_timestamp_bytes',
            'samples','unavailable_capture_points','consumed_model_seconds','maximum_bytes',
            'maximum_model_seconds','unavailable_fields','scientific_verdict'} and
            status['kind']=='nmsdk_addressed_diagnostic_status' and type(status['schema_version']) is int and
            status['schema_version']==1 and type(status['stopped']) is bool and status['scientific_verdict'] is None,
            'diagnostic_status_schema')
        require(count(status['samples'])==self.samples and count(status['value_and_timestamp_bytes'])==self.bytes and
            count(status['maximum_bytes'])==self.policy['maximum_bytes'] and
            number(status['maximum_model_seconds'])==self.policy['maximum_model_seconds'],
            'diagnostic_status_counter_or_policy_changed')
        elapsed=number(status['consumed_model_seconds']);require(elapsed>=0,'diagnostic_status_clock')
        require(all(v['seconds']<=elapsed+64*sys.float_info.epsilon*max(1.,elapsed) for v in self.paths.values()),
                'diagnostic_status_clock_changed')
        reasons={'diagnostic_byte_budget_exhausted','diagnostic_model_time_budget_exhausted',
            'diagnostic_schema_budget_exhausted','diagnostic_buffer_budget_exhausted',
            'diagnostic_source_count_budget','diagnostic_source_read_failed','diagnostic_source_rebind_failed',
            'diagnostic_timestamp_unavailable'}
        require(status['reason'] in reasons if status['stopped'] else status['reason']=='enabled',
                'diagnostic_status_reason')
        require((elapsed>self.policy['maximum_model_seconds']) ==
                (status['reason']=='diagnostic_model_time_budget_exhausted'),'diagnostic_status_time_cutoff')
        fields=status['unavailable_fields'];require(type(fields) is list and len(fields)<=256,'diagnostic_unavailable_fields')
        skipped=0;names=set()
        for field in fields:
            require(type(field) is dict and set(field)=={'path','reason','skipped_capture_points'} and
                field['path'] not in names and field['reason'] in ('unsupported_native_property_type','unavailable_at_capture'),
                'diagnostic_unavailable_field')
            self.path(field['path']);names.add(field['path']);skipped+=count(field['skipped_capture_points'])
        require(count(status['unavailable_capture_points'])>=skipped,'diagnostic_unavailable_count')
        return dict(samples=self.samples,value_and_timestamp_bytes=self.bytes,stopped=status['stopped'],reason=status['reason'],
                    scientific_verdict=None)
