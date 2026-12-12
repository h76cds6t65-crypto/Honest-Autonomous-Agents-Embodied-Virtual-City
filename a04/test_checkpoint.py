"""Simulate interruptions and wrong inputs on throwaway copies of the reports."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from checkpoint import ROOT, check


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.copy=Path(temp.name)/'results'
        shutil.copytree(ROOT/'a04/results',self.copy)

    def modify(self,name,action):
        path=self.copy/(name+'.json')
        obj=json.loads(path.read_text())
        action(obj)
        path.write_text(json.dumps(obj))

    def issues(self):
        with redirect_stdout(StringIO()):
            return check(ROOT,self.copy,hashes=False)

    def rejected(self,stage,cause):
        reasons=self.issues()
        self.assertTrue(any(r.startswith(stage+' ') and cause in r for r in reasons),reasons)

    def test_intact(self):
        self.assertEqual(self.issues(),[])

    def test_missing_stage(self):
        (self.copy/'poses.json').unlink()
        self.rejected('poses','poses.json')

    def test_interrupted_json(self):
        (self.copy/'kidney.json').write_text('{"frames": [')
        self.rejected('kidney','Expecting value')

    def test_missing_last_sample(self):
        self.modify('sparse',lambda d:d['frames'].pop())
        self.rejected('sparse','missing [114]')

    def test_duplicate_sample(self):
        self.modify('local',lambda d:d['frames'][16].update(frame=114))
        self.rejected('local','missing [113]')

    def test_wrong_fixture(self):
        self.modify('local',lambda d:d.update(input_sha256='0'*64))
        self.rejected('local','digest mismatch')

    def test_nonfinite(self):
        self.modify('neutral',lambda d:d['frames'][1].update(no_load_peak_mm=float('nan')))
        self.rejected('neutral','nonfinite')

    def test_fractional_crossing(self):
        self.modify('motion',lambda d:d['quarter'][1].update(cross=1))
        self.rejected('motion','crossing')

    def test_same_prefix_required(self):
        self.modify('extended',lambda d:d['frames'][12]['distributed'].update(peak_mm=4))
        self.rejected('extended','different 97-147 prefix')

    def test_probe_mismatch(self):
        self.modify('moving',lambda d:d['frames'][10].update(probe_y_min_mm=-1))
        self.rejected('moving','probe path mismatch')

    def test_incomplete_face_table(self):
        path=self.copy/'pairs.csv'
        path.write_bytes(path.read_bytes()[:-100])
        self.rejected('pairs','face list digest mismatch')

    def test_tracked_vertices(self):
        self.modify('recovery',lambda d:d['frames']['195']['tracked_mm'].pop())
        self.rejected('recovery','tracked displacements')


if __name__=='__main__':
    unittest.main()
