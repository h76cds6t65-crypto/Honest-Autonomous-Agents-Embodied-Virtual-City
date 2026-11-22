"""Create a right-lung working copy. Arguments after -- are the v01 release folder and output .blend."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np


def smooth(value):
    unit = np.clip(value, 0., 1.)
    return unit * unit * (3. - 2. * unit)


def taper(values, center, inner, outer):
    return smooth((outer - np.abs(values - center)) / (outer - inner))


def world_points(vertices, matrix):
    return vertices @ matrix[:3, :3].T + matrix[:3, 3]


def fit_weights(world_mm, ports_mm):
    x, y, z = world_mm.T
    # All geometry in the same region follows one continuous field, including segment borders and small vessels.
    w = smooth((x + 42.) / 28.) * taper(y, -17., 7., 18.) * taper(z, 462., 9., 25.)
    for port in ports_mm:
        distance = np.linalg.norm(world_mm - port, axis=1)
        w *= smooth((distance - 3.) / 6.)
    return w


def main():
    release, output = map(lambda a: Path(a).resolve(), sys.argv[sys.argv.index('--') + 1:])
    source = release / 'models/Q_Lung_R_v01.blend'
    expected = json.loads((release / 'qa/unit_trials.json').read_text())['A03']['retest']['sha256']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
    assert source != output
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene = bpy.context.scene
    scene.frame_set(1)
    mount = np.array(json.loads((release / 'src/placements.json').read_text())['A03']['rest'])
    ports = [ob for ob in scene.objects if ob.name.startswith('PORT_')]
    ports_mm = world_points(np.array([ob.matrix_world.translation[:] for ob in ports]), mount) * 1000.
    study_amplitude_mm = 3.
    changes = []
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        matrix = mount @ np.array(obj.matrix_world)
        local_x_per_mm = np.linalg.solve(matrix[:3, :3], [1e-3, 0., 0.])
        keys = obj.data.shape_keys
        layers = [key.data for key in keys.key_blocks] if keys else []
        snapshot = []
        for layer in [obj.data.vertices, *layers]:
            xyz = np.empty((len(layer), 3), dtype='f4')
            layer.foreach_get('co', xyz.ravel())
            snapshot.append(xyz)
        for layer, xyz in zip([obj.data.vertices, *layers], snapshot):
            old_world = world_points(xyz, matrix) * 1000.
            shift_mm = fit_weights(old_world, ports_mm) * study_amplitude_mm
            changes.append(float(shift_mm.max()))
            deformed = xyz.astype(float) - shift_mm[:, None] * local_x_per_mm
            layer.foreach_set('co', np.ascontiguousarray(deformed, dtype='f4').ravel())
        obj.data.update()
    scene['fit_study'] = 'A03 v02 candidate 01, evaluable in the v49 mount; local lateral fit near right cardiac atrium'
    scene['fit_source_sha256'] = expected
    scene['fit_peak_design_displacement_mm'] = study_amplitude_mm
    scene['fit_source_release'] = '6d215199b4905c0d78fe3cf4b348788cb06236e7'
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    output.parent.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print('CANDIDATE', str(output), 'max_mm', max(changes), 'ports', len(ports))


if __name__ == '__main__':
    main()
