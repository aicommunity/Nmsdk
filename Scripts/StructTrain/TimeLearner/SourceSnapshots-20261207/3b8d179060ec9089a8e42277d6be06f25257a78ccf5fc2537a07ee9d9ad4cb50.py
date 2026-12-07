from pathlib import Path
import os,collections,concurrent.futures,datetime,json,heapq
T=Path(os.environ['TEMP']).resolve(strict=True)
inv=json.loads((T/'tl-cleanup-local-Git-inventory-20261206.json').read_bytes())
def tree(root):
    root=Path(root);groups={};errors=[];reparse=[];largest=[];stack=[(root,None)];files=0;total=0
    while stack:
        directory,first=stack.pop()
        try:
            with os.scandir(directory)as iterator:
                for entry in iterator:
                    key=entry.name if first is None else first
                    z=entry.stat(follow_symlinks=False)
                    if z.st_file_attributes&1024:
                        reparse.append(str(Path(entry.path).relative_to(root)));continue
                    group=groups.setdefault(key,dict(bytes=0,files=0,directories=0))
                    if entry.is_dir(follow_symlinks=False):group['directories']+=1;stack.append((Path(entry.path),key))
                    else:
                        group['bytes']+=z.st_size;group['files']+=1;total+=z.st_size;files+=1
                        item=(z.st_size,str(Path(entry.path).relative_to(root)))
                        if len(largest)<12:heapq.heappush(largest,item)
                        elif item>largest[0]:heapq.heapreplace(largest,item)
        except(OSError,PermissionError)as e:errors.append(dict(path=str(directory),error=repr(e)))
    return dict(path=str(root),bytes=total,files=files,groups=groups,largest_files=sorted(largest,reverse=True),reparse_points_skipped=reparse,errors=errors)
with concurrent.futures.ThreadPoolExecutor(4)as pool:rows=list(pool.map(tree,[r['path']for r in inv['roots']if r['exists']]))
out=dict(kind='timelearner_local_tree_sizes',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),roots=rows,bytes_are_logical_not_allocated=True,symlink_and_junction_targets_not_followed=True)
(T/'tl-cleanup-local-sizes-20261206.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
for r in rows:print(json.dumps(dict(path=r['path'],GiB=round(r['bytes']/1024**3,3),files=r['files'],errors=len(r['errors']),largest_groups=sorted([(k,round(v['bytes']/1024**3,3))for k,v in r['groups'].items()],key=lambda a:-a[1])[:5]),ensure_ascii=False))
