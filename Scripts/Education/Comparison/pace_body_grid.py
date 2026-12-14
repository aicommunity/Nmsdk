"""Additional independent runs on a common 64 kHz grid for all nine pacemaker cells."""
from pacemaker import protocol, json, inertia, prepare, traces, sys, Path, root

def run(work):
    out=root/'Results/BodySeries/Grid64'
    out.mkdir(exist_ok=True,parents=True)
    spec=json.loads(protocol.read_text())
    for b in spec['batches']:
        b['hz']=[8000,16000,32000,64000]
    spec.update(criteria='Compare mean body potential on both grids within 0.0005, equal counts, all onsets within 0.25 ms, frequency within 1%. No shift.',
                signals='Simulink Potential (sum) and Visual. Native and reference ionic contributions, body, generator, relay levels and timing.')
    path=out/'Pacemaker.json'
    path.write_text(json.dumps(spec,indent=2)+'\n')
    inertia.run(work,path,out,prepare,traces)

if __name__=='__main__':run(Path(sys.argv[1]).resolve())
