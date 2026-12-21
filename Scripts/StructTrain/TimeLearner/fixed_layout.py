"""Reconstruct the twelve physical synapses for a fixed-nominal packet."""
from .packet_family_study import require


def layout(q):
    require(q['resistance']==344000000,'fixed resistance')
    if 'tip_quarters' in q:
        from .compare_displaced import arrangement
        return arrangement(q)
    site=q['site']
    length=q['length']
    if 'branch_counts' in q:
        end=q.get('tip',length)
        locations=(end,length,site,1)
        sizes=q['branch_counts']
        require(len(sizes)==4 and sizes[3]==4 and q['middle_scale']==q['distal_scale']==1 and
                1<site<length<=end<=512 and
                ((sizes==[0,4,4,4] and 'tip' not in q) or
                 (end==length+1 and sizes in ([1,3,4,4],[3,1,4,4])) or
                 ('tip' in q and end>length==site+1 and sizes in ([4,1,3,4],[4,3,1,4]))),'split')
    else:
        d=q['direction']
        end=length+int(d>0)
        mid=q.get('middle_moved',1)
        k=q['moved']
        require(d in (-1,1) and 1<=mid<=3 and 1<=k<=4 and
                2<site<length-2 and end<=512,'transfer')
        locations=(1,site,site+d,length,length+d)
        sizes=(4,4-mid,mid,4-k,k)
    sites=[j for j,n in zip(locations,sizes,strict=True) for _ in range(n)]
    require(len(sites)==12 and min(sites)==1 and max(sites)<=end,'contacts')
    return end,sites


def arguments(q,threshold):
    end,sites=layout(q)
    return [end,threshold,*sites]
