"""Verify that the extra C02 face stays joined to the same three adjacent faces during motion."""
from hashlib import sha256
import numpy as np


class Seam:
    def __init__(self, faces):
        self.topology = sha256(faces.tobytes()).hexdigest()
        assert faces.shape == (80574, 3)
        self.cap = tuple(faces[-1])
        assert self.cap == (24899, 24901, 24884)
        edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
        for a, b in zip(self.cap, self.cap[1:] + self.cap[:1]):
            assert np.sum(np.all(edges == [a, b], axis=1)) == 1
            assert np.sum(np.all(edges == [b, a], axis=1)) == 1

    def measure(self, vertices, faces):
        assert sha256(faces.tobytes()).hexdigest() == self.topology
        points = vertices[list(self.cap)].astype('d') * 1000
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        area = float(np.linalg.norm(normal) / 2)
        volume = float(np.dot(normal, vertices[24876].astype('d')*1000 - points[0]) / 6)
        return dict(added_face_area_mm2=area, signed_patch_volume_mm3=volume,
                    closed_edges=3, triangle_index_sha256=self.topology)
