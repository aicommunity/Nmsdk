import sys,os,signal,resource
from pathlib import Path
binary=Path(sys.argv[1]);output=Path(sys.argv[2])
base=Path('/media/user/Data/TimeLearnerRefactor')
assert binary==base/'build-Recording-WriterMemory-20261210-a2/recording_contract'
assert output==base/'readbacks/Recording-WriterMemory-20261210-a2/cases/file-limit.nmrec'
signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
soft,hard=resource.getrlimit(resource.RLIMIT_FSIZE);assert soft==resource.RLIM_INFINITY or soft>=4096
resource.setrlimit(resource.RLIMIT_FSIZE,(4096,hard))
os.execv(str(binary),[str(binary),'matrix',str(output)])
