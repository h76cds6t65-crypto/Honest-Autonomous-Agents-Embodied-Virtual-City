# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Inspect a pinned local snapshot. Never load a rule or refresh a live source."""
import hashlib, ipaddress, json, shutil, subprocess, sys, tempfile
from pathlib import Path

def review(source):
    if hashlib.sha256((source/'data/update.py').read_bytes()).hexdigest()!='d3871c4b9156d1c8ba5884f78dc539d3e7eb46653a17b9fac32e079e8f6994a9':
        raise ValueError('unexpected checker')
    records=json.loads((source/'data/anthropic.json').read_bytes())
    nets=[ipaddress.ip_network(t) for t in (source/'data/ips.txt').read_text().splitlines()]
    if len(nets)!=len(set(nets)):raise ValueError('duplicate network')
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        for f in ('data/update.py','data/ips.txt','data/anthropic.json','cloudflare/rule.txt',
                  'cloudflare/sources.csv','cloudflare/rule-inline.txt','anthropic.nft'):
            (work/f).parent.mkdir(exist_ok=True)
            shutil.copyfile(source/f,work/f)
        def test(expected):
            result=subprocess.run([sys.executable,'-I','-B','data/update.py','--check'],cwd=work,
                                  text=True,capture_output=True,timeout=15)
            if (result.returncode==0)!=expected:raise ValueError('checker disagreed')
            if not expected and 'cloudflare/sources.csv' not in result.stderr:raise ValueError('unrelated failure')
        test(True)
        csv=work/'cloudflare/sources.csv'
        backup=csv.read_bytes()
        csv.write_bytes(backup+b'\n')
        test(False)
        csv.write_bytes(backup)
        test(True)
    return dict(snapshot=records['updated_at'],unique_asns=len({x['asn'] for x in records['asns']}),
                ipv4=sum(n.version==4 for n in nets),ipv6=sum(n.version==6 for n in nets),
                original_passed=True,corruption_rejected=True,copy_restored=True,live_changes=False,
                live_refresh='NOT_RUN',production_rollback='NOT_RUN')
if __name__=='__main__':print(json.dumps(review(Path(sys.argv[1])),sort_keys=True,indent=2))
