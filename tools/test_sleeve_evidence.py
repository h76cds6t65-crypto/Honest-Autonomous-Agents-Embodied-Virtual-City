import unittest
from sleeve_evidence import CLIPS, STEPS, NAMES, audit

class Evidence(unittest.TestCase):
    def setUp(self):
        self.clips={k:[dict(frame=slot+i,i=i,trial=k,body_clothing_crossings=dict.fromkeys(NAMES[:5],0)) for i in range(49)] for k,slot in CLIPS.items()}
        self.full={f'{k}_{i}':dict(body_garment_triangle_crossings=dict.fromkeys(NAMES,0)) for k in CLIPS for i in STEPS}
    def test_unknown_not_zero(self):
        rows,report=audit(self.clips,self.full)
        self.assertEqual(report['missing'],396)
        self.assertIsNone(rows[1][NAMES[-1]])
        self.assertEqual(rows[1]['state'],'UNRESOLVED')
        self.assertEqual(rows[0]['state'],'CLEAR_AT_SAMPLE')
    def test_duplicate(self):
        self.clips['finger'][48]=self.clips['finger'][47]
        with self.assertRaises(ValueError):audit(self.clips,self.full)
    def test_missing_sample(self):
        del self.full['desk_10']
        with self.assertRaises(ValueError):audit(self.clips,self.full)
    def test_shared_count(self):
        self.clips['desk'][0]['body_clothing_crossings'][NAMES[1]]=3
        with self.assertRaises(ValueError):audit(self.clips,self.full)
    def test_wide_sleeve(self):
        self.full['finger_48']['body_garment_triangle_crossings'][NAMES[-1]]=12
        rows,report=audit(self.clips,self.full)
        self.assertEqual(report['frame109']['state'],'CROSSING')
    def test_invalid(self):
        self.clips['lace'][9]['body_clothing_crossings'][NAMES[0]]=-1
        with self.assertRaises(ValueError):audit(self.clips,self.full)
if __name__=='__main__':
    unittest.main()
