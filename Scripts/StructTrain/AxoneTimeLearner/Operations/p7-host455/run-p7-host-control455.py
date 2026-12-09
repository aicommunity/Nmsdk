import sys
sys.dont_write_bytecode = True
sys.path.insert(0, r'C:\Projects\nmsdk-axone-control\p7-host-control455-source-01')
import p7_control_host_profile
if __name__ == '__main__':
    raise SystemExit(p7_control_host_profile.main('controller'))
