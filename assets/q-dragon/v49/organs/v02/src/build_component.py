from pathlib import Path
import sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import BASE,SPEC,model,load,digest,set_view
from modeling import set_mesh,shape

def main(key,cache):
    cache=Path(cache);row=SPEC[key];original=BASE/'models'/row['file']
    expected=load(BASE/'qa/unit_trials.json')[key]['retest']['sha256']
    assert digest(original)==expected,key
    bpy.ops.wm.open_mainfile(filepath=str(original),load_ui=False)
    sc=bpy.context.scene;sc.frame_set(1)
    col=bpy.data.collections[key+'_'+row['slug']]
    if key in ('A09','A10'):
        d=np.load(cache/(key+'.npz'))
        for i,name in enumerate(('Visceral_surface','Parietal_surface')):
            ob=sc.objects[name];s=str(i);set_mesh(ob,d['v'+s],d['f'+s])
            shape(ob,'Breathing_from_ipsilateral_lung',d['p'+s],[(1,0.),(13,1.),(25,0.)])
            ob['source']='Project Q49 / paired breathing-envelope reconstruction from 10 HRA lung segment references'
            ob['v02_feature']='inner pleura' if i==0 else 'outer pleura'
    else:
        from refine import refine
        refine(key,col,cache)
        from food_sleeves import add_if_needed
        add_if_needed(key,col)
    sc['source_v01_sha256']=expected;sc['geometry_revision']='Q49 organs v02 | respiratory, urinary and digestive release'
    sc.frame_set(1);bpy.context.view_layer.update();set_view(sc,key)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(model(key)),compress=True);print('BUILT',key,model(key).name,flush=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
