import sys
from pathlib import Path
sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\p8-peer722-source-01')
sys.path.insert(0,str(own))
import p8_activity_peer_production as producer
if __name__=='__main__':raise SystemExit(producer.main(own,722,Path(__file__)))