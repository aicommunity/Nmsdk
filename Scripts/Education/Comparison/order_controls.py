"""Observe actual child order and effective averaging inside the trained neuron."""
from order_projects import execute,read,Path,source,sys,rows,shutil,hashlib,table,target
import os,csv

cases=['SelectivityPhaseA/EXP00_baseline/Test','SelectivityPhaseA/EXP02_ltzone_average_mode/Test_avg0',
       'SelectivityPhaseA/EXP02_ltzone_average_mode/Test_avg1','SelectivityPhaseA/EXP03_sync_tolerance_015/Test',
       'SelectivityPhaseA/EXP06_ltzone_integration/Test_tc000144_thr00115',
       'SelectivityPresynapticInhib/EXP01_preinh_050/Test',
       'SelectivityPresynapticInhib/EXP00_baseline_margprops/Test',
       'SelectivityPresynapticInhib/EXP03_preinh_200_autothr/Test',
       *[f'SelectivityPresynapticInhib/EXP{n}_span{ms}ms_baseline/Test'
         for n,ms in [(20,100),(22,50),(24,25),(26,10)]]]
versions=['Start','Index','Final']
def copy_to(p,d):
    d.mkdir(exist_ok=False,parents=True)
    for name in ['Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
        shutil.copyfile(p/name,d/name)
    ini=d/'Project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'<CalculationMode>1<',b'<CalculationMode>3<'))

def study(executables,folder):
    results=[]
    for key in versions:
        exe=executables/('Order'+key+'Console.exe')
        sha=hashlib.sha256(exe.read_bytes()).hexdigest()
        for case in cases:
            p=source/case
            d=folder/key/case
            dest=d/'probe.tsv'
            if not (d/'sha').exists():
                copy_to(p,d)
                env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(dest),NMSDK_EDUCATION_HZ='10')
                execute(exe,d,[],d/'probe.log',env)
                (d/'sha').write_text(sha)
            assert (d/'sha').read_text()==sha
            def values(file):
                cell=read(d/file).find('Model/Components/NeuronTimeLearner/Components/Neuron')
                return [cell.findtext('Parameters/'+x) for x in ('StructureBuildMode','UseAverageLTZonePotential')]+[
                    cell.findtext('Components/LTZone/Parameters/UseAveragePotential')]
            with dest.open(encoding='utf-8',errors='replace') as f:
                records=[r for r in csv.DictReader(f,delimiter='\t') if r['component'].startswith('Model.NeuronTimeLearner.Neuron.')]
            assert records
            for stage in ['loaded','reset','tick0']:
                children={r['component'].split('.')[-1]:r['class'] for r in records if r['stage']==stage and r['property']=='children' and r['component'].count('.')==3}
                def val(name):
                    row,=[r for r in records if r['component'].endswith('.LTZone') and r['property']==name and r['stage']==stage]
                    return row['value']
                result=[key,case,stage,*values('Model_00.xml'),*values('Parameters_00.xml'),val('UseAveragePotential'),
                        val('Threshold'),len(children),list(children).index('Soma1'),list(children).index('LTZone'),sha]
                results.append(result)
            print(key,case,result[-6:-1],flush=True)
        table(target+'Nested','version project stage model_mode model_avg model_zone_avg parameters_mode parameters_avg parameters_zone_avg actual_zone_avg threshold_au children soma1_index zone_index exe_sha256',results)

def control(exe,folder,final):
    results=[]
    # Include every project whose archived responses differed in any field.
    from campaign import root
    changed=[x['project'] for x in rows(root/'Results/Order/Selectivity.csv')
             if x['version']=='Final' and int(x['identical_rows'])<8]
    for case in dict.fromkeys(cases+changed):
        p=source/case
        d=folder/case
        sha=hashlib.sha256(exe.read_bytes()).hexdigest()
        if not (d/'sha').exists():
            copy_to(p,d)
            execute(exe,d,['-s','-t','18','-x'],d/'run.log')
            (d/'sha').write_text(sha)
        assert (d/'sha').read_text()==sha
        old,prior,new=[rows(q/'SelectivityLog/results.csv') for q in (p,d,final/case)]
        assert len(old)==len(prior)==len(new)==8
        for a,b,c in zip(old,prior,new):
            diff=' '.join(k for k in b if b[k]!=c[k])
            results.append([case,a['trial'],a==b,b==c,diff,*[v[k] for k in ('neuron_t_rel','ltz_potential_max','match') for v in (a,b,c)],sha])
        table(target+'Paired','project trial archive_equals_start start_equals_final changed_fields archive_time_s start_time_s final_time_s archive_peak_au start_peak_au final_peak_au archive_match start_match final_match start_sha256',results)
        print(case,sum(r[3] for r in results[-8:]),flush=True)

if __name__=='__main__':
    args=[Path(s).resolve() for s in sys.argv[2:]]
    if sys.argv[1]=='probe':study(*args)
    elif sys.argv[1]=='compare':control(*args)
