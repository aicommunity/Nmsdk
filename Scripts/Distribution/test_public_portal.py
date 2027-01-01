"""Exercise both public local portal views with the approved version of the HTTP checks."""
import argparse
from pathlib import Path
import sys
import public_profile as profile


def exercise(source,assets,portal):
    sys.path.insert(0,str(source/'Scripts/ResearchPortal'))
    import portal_assets
    files,data,raw=portal_assets.sources(source)
    profile.need(len(files)==37,'Check current route inventory')
    policy=profile.read_policy()
    public=profile.dictionaries(policy,lambda path:profile.verified_file(source,path).read_bytes())
    # Only the two public books and the reader with their pinned hashes diverge from the source edition.
    for path in (profile.SCRIPT,*(profile.GUIDE+key for key in profile.DOCS)):
        blob=profile.verified_file(assets,path).read_bytes()
        profile.need(blob==public[path] and profile.content_id(path,blob)==policy['assets'][path],
                     'Incorrect guide edition')
        route='/components.js' if path==profile.SCRIPT else '/components/'+Path(path).name
        profile.need(route in files,'Missing route')
        files[route]=blob
    for workspace in (False,True):
        seen=portal_assets.exercise(portal,files,data,raw,workspace)
        print('Verified',len(seen),'HTTP replies with workspace =',workspace)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--assets',type=Path,required=True)
    parser.add_argument('--portal',type=Path,required=True)
    args=parser.parse_args()
    exercise(args.source.resolve(),args.assets.resolve(),args.portal.resolve())
