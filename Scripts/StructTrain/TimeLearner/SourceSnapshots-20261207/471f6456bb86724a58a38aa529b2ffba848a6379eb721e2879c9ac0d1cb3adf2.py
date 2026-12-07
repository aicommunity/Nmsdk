from tl_remote_api_20261130 import *
import concurrent.futures
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();assert head!='e07494f17a555beeecc6e215621658ff0e3f0c8e'
s=(T/'tl-Ctrim-scoped-source-r3-20261130.py').read_text('utf-8-sig').replace("head='00a75c54a2f7d6c37c3df85e81598a25f9eca6bc'",'head='+repr(head)).replace('operators/capacitance-admission-00a75-r3-20261130','operators/count-C-factor-'+head[:8]+'-20261130');(T/'tl-COn-count-source-20261130.py').write_text(s,'utf8');exec(compile(s,'COn-count-source','exec'))
print('deployed C count actor',head)
