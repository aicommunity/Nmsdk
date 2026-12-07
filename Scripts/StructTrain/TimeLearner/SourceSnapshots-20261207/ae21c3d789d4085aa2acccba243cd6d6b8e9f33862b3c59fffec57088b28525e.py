from tl_remote_api_20261130 import *
j='Gen-Ns-fixed-rejected-geometry-upper-counts-M40-20261130';D=T/(j+'-controls');D.mkdir();w=(T/'Gen-Ns-fixed-Branch-geometry-burst-mechanism-M40-20261130-r2-controls/worker.py').read_text('utf8');print(w[-800:]);(T/'tl-upper-count-worker-source-20261130.txt').write_text(w,'utf8')
