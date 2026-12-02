"""Focused offline checks of validator math; real-asset audit is separate."""
import json
import struct
import unittest
import numpy as np
import validate


class GeometryTests(unittest.TestCase):
    def test_ray_rejects_filled_bounds_false_positive(self):
        # A ring around the origin: its AABB contains the origin but its triangles do not.
        ring=np.array([[[-2,.72,-2],[-1,.72,-2],[-1,.72,2]], [[-2,.72,-2],[-1,.72,2],[-2,.72,2]], [[1,.72,-2],[2,.72,-2],[2,.72,2]], [[1,.72,-2],[2,.72,2],[1,.72,2]]])
        floor=np.array([[[-2,.3,-2],[2,.3,-2],[2,.3,2]], [[-2,.3,-2],[2,.3,2],[-2,.3,2]]])
        self.assertEqual(len(validate.vertical_hits(ring,0,0,1)),0)
        self.assertAlmostEqual(validate.vertical_hits(np.concatenate([ring,floor]),0,0,1)[0],.3)
        # Add an actual spurious lid: the same test must detect it.
        lid=floor.copy(); lid[:,:,1]=.72
        self.assertAlmostEqual(validate.vertical_hits(np.concatenate([ring,floor,lid]),0,0,1)[0],.72)
        self.assertEqual(len(validate.vertical_hits(lid,0,0,.7)),0)

    def test_hierarchy_trs_and_matrix(self):
        doc={'scenes':[{'nodes':[0]}], 'nodes':[{'translation':[2,3,4], 'children':[1]}, {'scale':[2,3,4], 'mesh':0}]}
        _,_,m=next(validate.instances(doc))
        np.testing.assert_allclose(m @ [1,1,1,1],[4,6,8,1])
        flat=np.arange(16).reshape(4,4).flatten(order='F').tolist()
        np.testing.assert_array_equal(validate.node_matrix({'matrix':flat}),np.arange(16).reshape(4,4))

    def test_tangent_uv_derivative_and_w(self):
        p=np.array([[0.,0,0],[1,0,0],[0,1,0]])
        n=np.tile([0.,0,1],(3,1)); t=np.tile([1.,0,0,1],(3,1)); uv=np.array([[0.,0],[1,0],[0,1]])
        ix=np.array([[0,1,2]])
        good=validate.tangent_stats(p,n,t,uv,ix)
        self.assertEqual(good['checked_corners'],3)
        self.assertEqual(good['wrong_handedness'],0)
        t[:,3]=-1
        self.assertEqual(validate.tangent_stats(p,n,t,uv,ix)['wrong_handedness'],3)
        t[:,3]=1; t[:,:3]=[-1,0,0]
        self.assertEqual(validate.tangent_stats(p,n,t,uv,ix)['opposed_tangent'],3)
        uv[:]=0
        self.assertEqual(validate.tangent_stats(p,n,t,uv,ix)['uv_degenerate_triangles'],1)

    def test_strided_accessor(self):
        blob=struct.pack('<8f',1,2,3,99,4,5,6,99)
        doc={'bufferViews':[{'buffer':0,'byteLength':len(blob),'byteStride':16}], 'accessors':[{'bufferView':0,'count':2,'type':'VEC3','componentType':5126}]}
        np.testing.assert_array_equal(validate.accessor(doc,blob,0),[[1,2,3],[4,5,6]])
        doc['bufferViews'][0]['byteLength']=20
        with self.assertRaises(ValueError): validate.accessor(doc,blob,0)

if __name__=='__main__': unittest.main()
