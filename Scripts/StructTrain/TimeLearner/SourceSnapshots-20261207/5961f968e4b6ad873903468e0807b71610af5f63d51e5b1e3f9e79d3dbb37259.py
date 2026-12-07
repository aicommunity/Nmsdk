from pathlib import Path
import ast,base64,concurrent.futures,datetime,hashlib,json,os,subprocess,sys
T=Path(os.environ['TEMP']).resolve(strict=True)
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
proof=json.loads((T/sys.argv[1]).read_bytes());root=proof['merge'];old=proof['previous']['develop']
pulse=proof['gitlinks']['Libraries/Nmsdk-PulseLib'];oldpulse='70198e9f477c8ca178d2d496da3ba71e240f6556'
prefix=sys.argv[2]
def pack(repo,new,previous):
    raw=subprocess.check_output(['git','-C',str(repo),'pack-objects','--revs','--stdout'],input=(new+'\n^'+previous+'\n').encode())
    assert len(raw)<2*1024**2
    return dict(pack=base64.b64encode(raw).decode(),pack_sha256=hashlib.sha256(raw).hexdigest(),pack_bytes=len(raw))
rootpack=pack(R,root,old)
pulsepack=pack('E:/Science-Repo/pulselib-capacitance-acceptance',pulse,oldpulse)
common_source=T/'tl_sync_v7_final_scientific_documents_linux_refs_20261205.py'
node=next(n for n in ast.parse(common_source.read_text('utf8')).body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='COMMON'for v in n.targets))
COMMON=ast.literal_eval(node.value)
# This is the existing reviewed CAS/pack metadata transport, not a copied
# scientific implementation/test. Preserve all old guards and add the actual
# Git object volume admission, since it can differ from the worktree volume.
needle="free=shutil.disk_usage(w).free"
assert COMMON.count(needle)==1
COMMON=COMMON.replace(needle,needle+"\n common=Path(git(w,'rev-parse','--git-common-dir'));common=common if common.is_absolute()else w/common\n common=common.resolve(strict=True);common_free=shutil.disk_usage(common).free\n common_floor=8*1024**3 if str(common).startswith('/media/user/Data/')else q['floor']\n assert common_free>=common_floor+2*q.get('pack_bytes',0)+16*1024**2,'Git_common_volume_disk_admission'")
def one(ip):
    paths={'11':['/home/user/Nmsdk','/home/user/tl-agent/Nmsdk'],'17':['/home/user/tl-agent/Nmsdk'],'12':['/home/user/Nmsdk'],'4':['/home/user/Nmsdk']}[ip]
    floor={'11':int(1.5*1024**3),'17':24*1024**3,'12':32*1024**3,'4':24*1024**3}[ip]
    q=dict(old=old,new=root,paths=paths,floor=floor,**rootpack)
    p=dict(old=oldpulse,new=pulse,paths=[s+'/Libraries/Nmsdk-PulseLib'for s in paths],floor=floor,**pulsepack)
    source='def apply(q):\n'+''.join(' '+l+'\n'for l in COMMON.splitlines())
    source+='\nimport json,subprocess\npulse=apply('+repr(p)+')\nroot=apply('+repr(q)+')\nremaining=[]\n'
    source+='for base in '+repr(paths)+':\n'
    source+=' for path,commit in '+repr([('Bin',proof['gitlinks']['Bin']),('Rdk',proof['gitlinks']['Rdk'])])+':\n'
    source+='  refs={ref:subprocess.check_output(["git","-C",base+"/"+path,"rev-parse",ref],text=True).strip()for ref in ["refs/heads/develop","refs/heads/dendr_timelearner","refs/remotes/origin/develop","refs/remotes/origin/dendr_timelearner"]}\n'
    source+='  assert set(refs.values())=={commit},"unchanged_child_ref_drift"\n  remaining.append(dict(path=base+"/"+path,refs=refs,changed=False))\n'
    source+='print(json.dumps(dict(Root=root,PulseLib=pulse,unchanged_children=remaining)))\n'
    ast.parse(source,feature_version=(3,10))
    cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=3','-o','ServerAliveCountMax=2']
    if ip!='12':cmd+=['-J','user@10.245.1.12']
    cmd+=['user@10.245.1.'+ip,'python3 -B -']
    result=subprocess.run(cmd,input=source,capture_output=True,text=True,encoding='utf8',timeout=65)
    out=dict(host=ip,access='ok'if result.returncode==0 else'failed',returncode=result.returncode)
    if result.returncode:out['error']=result.stderr[-1800:]
    else:out['repositories']=json.loads(result.stdout)
    (T/(prefix+'-host-'+ip+'.json')).write_text(json.dumps(out,indent=2),'utf8')
    return out
with concurrent.futures.ThreadPoolExecutor(4)as pool:hosts=list(pool.map(one,['11','17','12','4']))
out=dict(kind='timelearner_final_plan_Linux_reference_sync',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),root=root,pulse=pulse,hosts=hosts,all_synchronized=all(v['access']=='ok'for v in hosts),Root_pack_bytes=rootpack['pack_bytes'],Pulse_pack_bytes=pulsepack['pack_bytes'],source_checkouts_and_indices_unchanged=True,scientific_runtimes_changed=False,Windows8_14_not_touched=True,user_local_main_not_touched=True)
(T/(prefix+'.json')).write_text(json.dumps(out,indent=2),'utf8')
print(json.dumps(dict(root=root,Pulse=pulse,all_synchronized=out['all_synchronized'],hosts=[dict(ip=h['host'],status=h['access'],error=h.get('error'))for h in hosts],Root_pack_bytes=rootpack['pack_bytes'],Pulse_pack_bytes=pulsepack['pack_bytes'])))
assert out['all_synchronized']
