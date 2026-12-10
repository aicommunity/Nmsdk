"""Explicitly wrap an existing signed native job; never launch a calculation."""
import argparse
import json
from pathlib import Path
from .native_evidence import load
from .recording_policy import wrap_job, default_policy, legacy_policy


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job',type=Path)
    parser.add_argument('output',type=Path)
    selection=parser.add_mutually_exclusive_group()
    selection.add_argument('--policy',type=Path)
    selection.add_argument('--legacy',action='store_true',help='Create a fresh job with an explicit legacy recording policy')
    args=parser.parse_args(argv)
    envelope=wrap_job(load(args.job),load(args.policy) if args.policy else legacy_policy() if args.legacy else default_policy())
    # Validate all inputs before creating output. Exclusive creation preserves
    # existing jobs and callers may inspect the exact inner signature.
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(envelope,stream,ensure_ascii=False,allow_nan=False,indent=2)
        stream.write('\n')
    print(envelope['sha256'])
    return 0


if __name__=='__main__':
    raise SystemExit(main())
