"""Bind common figure scales without clipping any locally recorded range."""
from .native_evidence import require,number


def checked_scales(specification,local_potential,local_response):
    require(set(specification)=={'kind','schema_version','channels'} and
        specification['kind']=='dendr_timelearner2_common_figure_scales' and
        specification['schema_version']==1,'figure_common_scales_schema')
    rows=specification['channels']
    require(type(rows) is list and 0<len(rows)<=8192,'figure_common_scale_count')
    potential={};response={}
    for row in rows:
        require(set(row)=={'case_id','channel','potential','response'} and
            type(row['case_id']) is str and bool(row['case_id']) and
            type(row['channel']) is int and 0<=row['channel']<256,'figure_common_scale_key')
        key=(row['case_id'],row['channel']);require(key not in potential,'figure_duplicate_common_scale')
        for field,target in [('potential',potential),('response',response)]:
            pair=row[field];require(type(pair) is list and len(pair)==2,'figure_common_scale_pair')
            low,high=map(number,pair);require(low<=high,'figure_common_scale_order');target[key]=(low,high)
    require(set(local_potential)==set(local_response) and set(local_potential)<=set(potential),'figure_missing_common_scale')
    for local,common in [(local_potential,potential),(local_response,response)]:
        for key,(low,high) in local.items():
            require(common[key][0]<=low and common[key][1]>=high,'figure_common_scale_clips_observation')
    return ({k:potential[k] for k in local_potential},{k:response[k] for k in local_response})
