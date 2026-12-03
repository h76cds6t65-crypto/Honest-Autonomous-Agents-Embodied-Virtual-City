"""Restore and verify the seven larger Blender files of the M v13 publication."""
from pathlib import Path
import argparse, hashlib, json, os, re, subprocess, tempfile
ROOT=Path(__file__).resolve().parent
def git(*args, env=None):
    return subprocess.check_output(["git",*args],env=env,text=True).strip()
def restore(folder):
    records=json.loads((ROOT / 'manifest.json').read_text())
    for rec in records:
        name=rec['path']
        if not re.fullmatch(r'(?:parts/|systems/)?[A-Za-z0-9_]+\.blend',name):
            raise ValueError(name)
        dest=folder/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        digest=hashlib.sha256()
        g=hashlib.sha1(f"blob {rec['size']}\0".encode())
        with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as f:
            temporary=Path(f.name)
            for tag,size in rec['chunks']:
                if not re.fullmatch('[0-9a-f]{64}',tag):
                    raise ValueError(tag)
                block=(ROOT/'chunks'/(tag+'.bin')).read_bytes()
                if len(block)!=size or hashlib.sha256(block).hexdigest()!=tag:
                    raise ValueError(f'Damaged chunk {tag}')
                f.write(block)
                digest.update(block)
                g.update(block)
        if digest.hexdigest()!=rec['sha256'] or g.hexdigest()!=rec['git_blob'] or temporary.stat().st_size!=rec['size']:
            temporary.unlink()
            raise ValueError(f'Failed verification: {name}')
        temporary.replace(dest)
        print(f'{name}  {digest.hexdigest()}',flush=True)
    return records
def publish(folder,records):
    if os.environ.get('GITHUB_REPOSITORY')!='h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City' or os.environ.get('GITHUB_REF')!='refs/heads/build/m-dragon-v13':
        raise RuntimeError('This action publishes only from the designated project build branch')
    env={**os.environ,'GIT_INDEX_FILE':str(folder/'publication.index')}
    git('read-tree','--empty',env=env)
    for rec in records:
        sha=git('hash-object','-w','--',str((folder/rec['path']).resolve()),env=env)
        if sha!=rec['git_blob']:
            raise ValueError(rec['path'])
        git('update-index','--add','--cacheinfo','100644,'+sha+','+rec['path'],env=env)
    tree=git('write-tree',env=env)
    ref='refs/heads/objects/m-dragon-v13'
    available=git('ls-remote','--heads','origin',ref)
    if available:
        git('fetch','--depth','1','origin',ref)
        if git('rev-parse','FETCH_HEAD^{tree}')!=tree:
            raise ValueError('Existing publication branch has a different tree')
    else:
        commit=git('-c','user.name=github-actions[bot]','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com','commit-tree',tree,'-m','M v13 verified native Blender models')
        git('push','origin',commit+':'+ref)
    print('Verified public model tree',tree)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    result=restore(args.destination)
    if args.publish:
        publish(args.destination,result)
