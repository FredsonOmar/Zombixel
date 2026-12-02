"""Regression for coplanar intersections of the barn's axis-aligned window frame."""
import importlib.util
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('barn_audit_reader', ROOT/'ferramentas/hospital_corridors/validate.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


def window_boxes(path):
    audit = reader.Audit(path)
    report = audit.run()
    if report['errors']:
        raise ValueError(report['errors'])
    boxes = []
    def visit(index, parent):
        node = audit.doc['nodes'][index]
        if 'matrix' in node:
            matrix = np.array(node['matrix']).reshape(4,4).T
        else:
            x,y,z,w = node.get('rotation', [0,0,0,1])
            rotation = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
            matrix = np.eye(4)
            matrix[:3,:3] = rotation @ np.diag(node.get('scale',[1,1,1]))
            matrix[:3,3] = node.get('translation',[0,0,0])
        world = parent @ matrix
        if node.get('name','').startswith('Caixilho lateral'):
            points = []
            for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
                vertices = np.asarray(audit.accessor(primitive['attributes']['POSITION']))
                points.extend((world @ np.c_[vertices,np.ones(len(vertices))].T).T[:,:3])
            points = np.asarray(points)
            low, high = points.min(axis=0), points.max(axis=0)
            # Confirm actual box shape; AABB intersection is only exact here.
            assert all(np.all(np.isclose(p,low,atol=1e-6)|np.isclose(p,high,atol=1e-6)) for p in points)
            boxes.append((node['name'],low,high))
        for child in node.get('children',[]):
            visit(child,world)
    for node in audit.doc['scenes'][audit.doc.get('scene',0)]['nodes']:
        visit(node,np.eye(4))
    return boxes


def overlaps(path):
    boxes = window_boxes(path)
    assert len(boxes) == 5
    collisions=[]
    for i,(a,alo,ahi) in enumerate(boxes):
        for b,blo,bhi in boxes[i+1:]:
            depth=np.minimum(ahi,bhi)-np.maximum(alo,blo)
            if np.all(depth > 1e-6):
                collisions.append((a,b,depth.tolist()))
    return collisions


class WindowContacts(unittest.TestCase):
    def test_no_intersecting_coplanar_frame_boxes(self):
        self.assertEqual(overlaps(ROOT/'output/rural-barn/candidate.glb'),[])


if __name__ == '__main__':
    unittest.main(verbosity=2)
