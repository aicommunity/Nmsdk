import subprocess,json
s='''import os,json
s=os.statvfs('/media/user/Data')
print(json.dumps(dict(total_inodes=s.f_files,used_inodes=s.f_files-s.f_ffree)))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=30)
print(p.returncode,p.stdout,p.stderr[-800:])
