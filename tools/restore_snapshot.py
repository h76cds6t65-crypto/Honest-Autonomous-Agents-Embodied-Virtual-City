#!/usr/bin/env python3
"""Verify the historical public snapshot. Write only to a new destination."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, re, subprocess, tempfile

ARCHIVE = "902165e564ac7169ca5531a10c6637b09c2b9771"
DEFAULT = Path(__file__).resolve().parents[1]/'manifests'/'20261213-public.json'

def check(ok, info):
    if not ok:
        raise ValueError(info)

def safe(name):
    parts = name.split('/')
    check(name and all(p not in ('', '.', '..') and p.casefold()!='.git' for p in parts)
          and not any(t in name for t in (':','\\','\0')), 'unsafe path '+name)
    return PurePosixPath(name)

def verify(repo,manifest,branch,dest):
    git = ['git','--no-replace-objects','-C',str(repo)]
    def call(*args):
        return subprocess.check_output(git+list(args))
    m = json.loads(manifest.read_text(encoding='utf8'))
    heads=m['heads']
    check(set(heads)==set(m['files']) and len(heads)==7, 'branch list')
    parents=call('show','-s','--format=%P',ARCHIVE).decode().split()
    check(set(parents)=={x['commit'] for x in heads.values()} and len(parents)==7, 'archive parents')
    check(call('rev-parse',ARCHIVE+'^{tree}').decode().strip()==heads['main']['tree'], 'archive tree')
    check(all(re.fullmatch('[0-9a-f]{40}',oid) for oid in parents),'bad commit')
    check(int(call('rev-list','--count',*parents))==m['commits'],'commit count')
    objects=set(row.split(b' ',1)[0].decode() for row in call('rev-list','--objects','--no-object-names',*parents).splitlines())
    check(len(objects)==m['git_objects'],'object count')
    for name,info in heads.items():
        oid=info['commit']
        check(call('rev-parse',oid+'^{tree}').decode().strip()==info['tree'],name+' tree')
        rows=[]
        for line in call('ls-tree','-rz',oid).split(b'\0'):
            if not line:
                continue
            meta,path=line.split(b'\t',1)
            mode,kind,obj=meta.decode().split()
            check(kind=='blob' and mode in ('100644','100755'),'unexpected mode')
            path=path.decode()
            safe(path)
            rows.append([path,mode,obj])
        check(rows==m['files'][name] and len(rows)==info['files'],name+' path mapping')
        check(sum(m['blobs'][obj][0] for _,_,obj in rows)==info['bytes'],name+' byte count')
    def stream(oids, output=None):
        with subprocess.Popen(git+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
            try:
                for oid in oids:
                    child.stdin.write((oid+'\n').encode())
                    child.stdin.flush()
                    ident,kind,size=child.stdout.readline().decode().strip().split()
                    check(oid==ident,'OID mismatch')
                    count=int(size)
                    h=hashlib.sha256()
                    g=hashlib.sha1(f'{kind} {count}\0'.encode())
                    tmp=bytearray()
                    while count:
                        buf=child.stdout.read(min(1048576,count))
                        check(buf,'truncated '+oid)
                        count-=len(buf)
                        h.update(buf)
                        g.update(buf)
                        if output is not None or int(size)<1024:
                            tmp.extend(buf)
                    check(child.stdout.read(1)==b'\n' and g.hexdigest()==oid,'Git hash '+oid)
                    if kind=='blob':
                        pointer=tmp.startswith(b'version https://git-lfs.github.com/spec')
                        check([int(size),h.hexdigest(),pointer]==m['blobs'][oid] and not pointer,'blob '+oid)
                        if output is not None:
                            for path,mode in output[oid]:
                                path.parent.mkdir(parents=True,exist_ok=True)
                                with path.open('xb') as f:
                                    f.write(tmp)
                                if mode=='100755':
                                    path.chmod(0o755)
                                with path.open('rb') as f:
                                    check(hashlib.file_digest(f,'sha256').digest()==h.digest(),str(path))
                        yield oid
            finally:
                child.stdin.close()
                child.stdout.close()
            check(child.wait()==0,'cat-file failed')
    check(set(stream(sorted(objects)))==set(m['blobs']),'history coverage')
    report=dict(archive=ARCHIVE,commits=m['commits'],objects=len(objects),blobs=len(m['blobs']),
                unique_bytes=sum(v[0] for v in m['blobs'].values()),branches=len(heads),restored={})
    if branch:
        check(branch in heads or branch=='all','unknown branch')
        check(dest is not None,'use --out NEW_DIRECTORY')
        dest.mkdir(parents=True,exist_ok=False)
        for name in (heads if branch=='all' else [branch]):
            root=dest/safe(name) if branch=='all' else dest
            output={}
            for path,mode,oid in m['files'][name]:
                output.setdefault(oid,[]).append((root/safe(path),mode))
            check(set(stream(output,output))==set(output),'missing objects')
            report['restored'][name]=heads[name]['files']
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--git',required=True,type=Path)
    parser.add_argument('--manifest',type=Path,default=DEFAULT)
    parser.add_argument('--branch',help='exact original name, or all')
    parser.add_argument('--out',type=Path,help='new folder only')
    a=parser.parse_args()
    print(json.dumps(verify(a.git,a.manifest,a.branch,a.out),sort_keys=True))
