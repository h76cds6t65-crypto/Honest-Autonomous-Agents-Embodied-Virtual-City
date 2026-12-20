# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Run the isolated adaptation with a locally installed, pinned and reviewed checkout."""
import functools,hashlib,http.server,json,os,resource,subprocess,sys,tempfile,threading,time
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def launch(root,out):
    src=(root/'src/studio/rig-export.js').read_bytes()
    if hashlib.sha256(src).hexdigest()!='b1fef86a9cb4e4e55afccea28e68719c42bcc85eac2f7e4561405773c93a192d':
        raise ValueError('rig module changed')
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        # Import only the two reviewed exports. The full module needs private data.
        (tmp/'rig.js').write_text("import * as T from 'three'\nimport {applySkin4} from './src/math/mesh.js'\n"+
                                 ''.join(src.decode().splitlines(True)[15:50]))
        (tmp/'src').symlink_to(root/'src',target_is_directory=True)
        (tmp/'node_modules').symlink_to(root/'node_modules',target_is_directory=True)
        subprocess.run([root/'node_modules/.bin/esbuild','--bundle','--format=iife','--loader=js',
                        '--outfile=probe.js'],cwd=tmp,input=(HERE/'trial.mjs').read_bytes(),check=True)
        with http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root/'dist'))) as srv, sync_playwright() as pw:
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            browser=pw.chromium.launch(executable_path=os.getenv('FOOT_CHROME'),args=['--disable-gpu'])
            url='http://127.0.0.1:%d/'%srv.server_port
            page=browser.new_page(service_workers='block')
            page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
            missing=[]
            page.on('response',lambda a:missing.append(a.url[len(url):].split('?')[0]) if a.status==404 else None)
            status=page.goto(url+'editor.html',wait_until='networkidle').status
            cost=dict(http=status,title=page.title(),browser=browser.version,missing=sorted(set(missing)))
            page.close()
            page=browser.new_page()
            page.route('**/*',lambda r:r.abort())
            page.add_script_tag(path=tmp/'probe.js')
            start=time.perf_counter()
            data=page.evaluate('testFoot()')
            cost['trial_ms']=(time.perf_counter()-start)*1e3
            browser.close()
            srv.shutdown()
    cost['max_child_RSS_KiB_linux']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    (out/'foot.glb').write_bytes(bytes(data['glb']))
    (out/'foot.obj').write_text(data['obj'])
    for f,record in [('cost',cost),('ref',data['ref']),('report',data['report'])]:
        (out/(f+'.json')).write_text(json.dumps(record,sort_keys=True,allow_nan=False)+'\n')
    print(cost)
if __name__=='__main__': launch(*(Path(n).resolve() for n in sys.argv[1:]))
