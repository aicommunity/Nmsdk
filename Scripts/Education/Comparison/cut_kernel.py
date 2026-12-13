"""Cross-check the new kernel against externally splitting the same interval."""
from coupled_cells import (out,directory,cases,request,sha,read_rows,assess,np,Path,sys,table,
    digest,subprocess,cells,write_spikes)
def run(exe):
    base=out/'Coupled'
    checks=[];spikes=[];summary=[]
    plans={name:(b,matlab) for b,name,hz,key,matlab in cases() if hz==32000}
    for ref in read_rows(base/'Cut-Repeat.csv'):
        name=ref['group'];hz=int(ref['Hz'])
        b,matlab=plans[name]
        data,=[q for q in request(b,hz,matlab).splitlines(keepends=True) if q.startswith(b'both ')]
        parts=data.split()
        assert parts[4]==b'2'
        def make(mode):
            parts[4]=str(mode).encode()
            return b' '.join(parts)+b'\n'
        prototype=make(3)
        assert sha(prototype)==ref['request_sha256']
        expected=subprocess.check_output([str(exe)],input=prototype)
        assert sha(expected)==ref['first_sha256']
        payload=make(4)
        one=subprocess.check_output([str(exe)],input=payload)
        two=subprocess.check_output([str(exe)],input=payload)
        assert one==two
        checks.append([name,hz,digest(exe),sha(expected),sha(payload),sha(one),sha(two),one==expected])
        def trains(data):
            values=[[],[]]
            for line in data.decode().splitlines():
                _,site,value,t=line.split()
                if site=='summary':continue
                q=values[int(site)]
                assert int(value)==1-len(q)%2
                q.append(float(t))
            return values
        for uid,a,q in zip(cells,trains(expected),trains(one)):
            for i,t in enumerate(q[::2]):
                spikes.append([name,hz,uid,'kernel',i+1,t,q[2*i+1] if 2*i+1<len(q) else ''])
            summary.append([name,hz,uid,len(a),len(q),max(abs(np.array(a)-q)) if len(a)==len(q) else None,
                            *assess(np.array(a[::2]),np.array(q[::2]),.15,14.5)])
        print(name,hz,one==expected,flush=True)
    assert len(checks)==15
    table(directory+'/Kernel-Repeat','group Hz exe_sha256 external_sha256 request_sha256 first_sha256 second_sha256 identical',checks)
    table(directory+'/Kernel','group Hz cell external_events internal_events max_edge_delta_s count1 count2 first1_ms first2_ms delta_first_ms frequency1_Hz frequency2_Hz error_pct paired_0p25ms max_indexed_ms rms_indexed_ms first_bad_index bad1_ms bad2_ms pass_events',summary)
    write_spikes(spikes,base/'Kernel-Spikes.csv.gz')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
