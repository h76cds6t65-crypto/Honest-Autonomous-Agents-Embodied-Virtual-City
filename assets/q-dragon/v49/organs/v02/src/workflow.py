"""Build in component order, test all deliverables, or reproduce the eight-view visual inspection atlas."""
import argparse,subprocess,sys,tempfile
from pathlib import Path
from common import ORDER,PACKAGE
S=Path(__file__).resolve().parent

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['build','test','views']);cli.add_argument('--blender',default='blender')
    cli.add_argument('--body',type=Path,help='Optional original dressed v49 file for vertex comparison')
    args=cli.parse_args()
    def blender(file,*params):
        command=[args.blender,'-b','--disable-autoexec','--python-exit-code','1','-t','3','-P',str(S/file)]
        if params:command+=['--',*map(str,params)]
        subprocess.run(command,check=True)
    def python(file,*params):subprocess.run([sys.executable,str(S/file),*map(str,params)],check=True)
    with tempfile.TemporaryDirectory(prefix='q49organs_') as directory:
        tmp=Path(directory)
        if args.action=='build':
            for k in ORDER:
                if k in ('A09','A10'):
                    source='A02' if k=='A09' else 'A03';atlas=tmp/(source+'_input.npz')
                    blender('export_lung.py',source,atlas);python('pleura_surface.py',k,atlas,tmp/(k+'.npz'))
                if k=='B11':
                    blender('portal_surface.py',tmp/'B11_input.npz')
                    python('portal_surface.py',tmp/'B11_input.npz',tmp/'B11_right.npz')
                blender('build_component.py',k,tmp);blender('unit_check.py',k,'first',tmp)
                if k in ('A09','A10'):blender('fit_check.py',k,'first')
                if k=='E03':blender('fit_check.py','pelvis','first')
                if k=='E09':blender('fit_check.py','upper','first')
            blender('pair_check.py','first');blender('colon_segments.py','first');blender('assemblies.py')
        if args.action in ('build','test'):
            for k in ORDER:blender('unit_check.py',k,'repeat',tmp)
            blender('pair_check.py','repeat');blender('colon_segments.py','repeat')
            blender('verify_systems.py',*([args.body] if args.body else []))
            for file in ('function_replay','urinary_junctions','digestive_junctions','neighbor_screen','body_clearance','target_clearance'):
                blender(file+'.py')
        if args.action in ('build','views'):
            blender('preview.py',tmp);python('preview.py',tmp,PACKAGE/'Organ_Assembly_v02.png')
            pairs=tmp/'comparison.npz';blender('fit_comparison.py',pairs);python('fit_comparison.py',pairs,PACKAGE/'Organ_Fit_Comparison.png')
            atlas=tmp/'atlas';blender('atlas_extract.py',atlas);python('multiview.py',atlas)
if __name__=='__main__':main()
