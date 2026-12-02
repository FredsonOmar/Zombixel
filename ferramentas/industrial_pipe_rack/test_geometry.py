"""Synthetic positive and negative controls; no asset or engine required."""
import unittest
import json
import copy
import numpy as np
import geometry as g


def box(x0,x1,y0,y1,z0,z1):
    v=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]],float)
    return v[[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[3,7,6],[3,6,2],[0,4,7],[0,7,3],[1,2,6],[1,6,5]]]


def cylinder(x0,x1,cy,z,r):
    angles=np.arange(32)*2*np.pi/32
    a=np.array([[x0,cy+r*np.cos(t),z+r*np.sin(t)] for t in angles]); b=a.copy(); b[:,0]=x1
    faces=[]
    for i in range(32):
        j=(i+1)%32
        faces.extend([[a[i],b[i],b[j]],[a[i],b[j],a[j]],[[x0,cy,z],a[j],a[i]],[[x1,cy,z],b[i],b[j]]])
    return np.array(faces)

def elbow(x,cy,z,r,R=.6):
    rings=[]; faces=[]
    for t in np.linspace(0,np.pi/2,17):
        rings.append(np.array([[x+(R+r*np.cos(a))*np.sin(t),cy-R+(R+r*np.cos(a))*np.cos(t),z+r*np.sin(a)] for a in np.arange(32)*2*np.pi/32]))
    for i in range(16):
        for j in range(32):
            k=(j+1)%32; a,b=rings[i][j],rings[i][k]; c,d=rings[i+1][k],rings[i+1][j]; faces.extend([[a,b,c],[a,c,d]])
    for i in (0,16):
        center=rings[i].mean(axis=0)
        for j in range(32): faces.append([center,rings[i][j],rings[i][(j+1)%32]])
    return np.array(faces)


def fixture():
    m={}; c={'tolerance':.02,'weld':.00001,'frames':[],'feet':[],'saddles':[],'pipes':[],'supports':[],'elbows':[],'liners':[]}
    for i,x in enumerate((-2,0,2)):
        f=f'frame{i}'; c['frames'].append(f)
        m[f]=np.concatenate([box(x-.2,x+.2,.9,1,-2,2),box(x-.2,x+.2,0,.9,-2,-1.6),box(x-.2,x+.2,0,.9,1.6,2)])
        for j,z in enumerate((-1.8,1.8)):
            foot=f'foot{i}{j}'; c['feet'].append(foot); m[foot]=box(x-.3,x+.3,-.2,0,z-.3,z+.3)
            c['supports'].append({'kind':'frame_foot','upper':f,'lower':foot})
        for j,z in enumerate((-1,0,1)):
            s=f'saddle{i}{j}'; c['saddles'].append(s); m[s]=box(x-.15,x+.15,1,2,z-.1,z+.1)
            c['supports'].append({'kind':'saddle_frame','upper':s,'lower':f})
            c['supports'].append({'kind':'pipe_saddle','upper':f'pipe{j}','lower':s})
            name=f'liner{i}{j}'; m[name]=box(x-.1,x+.1,1.99,2.01,z-.05,z+.05)
            c['liners'].append({'name':name,'seat':s,'pipe':f'pipe{j}'})
    for j,(z,r) in enumerate(zip((-1,0,1),(.15,.25,.35))):
        p=f'pipe{j}'; cy=2+r; m[p]=cylinder(-3,3,cy,z,r)
        c['pipes'].append({'name':p,'radius':r,'center_y':cy,'center_z':z})
        e=f'elbow{j}'; m[e]=elbow(3,cy,z,r)
        c['elbows'].append({'name':e,'pipe':p,'join_points':[[3,cy-r,z],[3,cy+r,z],[3,cy,z+r]],'silhouette_points':[[3,cy-r,z],[3,cy+r,z],[3,cy,z+r]],'arc':{'center':[3,cy-.6,z],'bend_radius':.6,'tube_radius':r,'x_sign':1}})
    return m,c


class AuditTests(unittest.TestCase):
    def assert_bad(self,m,c,text):
        r=g.validate(m,c); self.assertFalse(r['ok'],r); self.assertTrue(any(text in x for x in r['errors']),r)
    def test_positive(self):
        m,c=fixture(); r=g.validate(m,c); self.assertTrue(r['ok'],r); self.assertEqual(len(r['measurements']['supports']),24)
    def test_lost_frame_foot_support(self):
        m,c=fixture(); m['foot00'][:,:,1]-=.2; self.assert_bad(m,c,'lost support frame_foot')
    def test_lost_saddle_frame_support(self):
        m,c=fixture(); m['saddle00'][:,:,1]+=.3; self.assert_bad(m,c,'lost support saddle_frame')
    def test_lost_pipe_saddle_support(self):
        m,c=fixture(); m['saddle00'][:,:,1]-=.3; self.assert_bad(m,c,'lost support pipe_saddle')
    def test_displaced_elbow(self):
        m,c=fixture(); m['elbow0'][:,:,0]+=.4; self.assert_bad(m,c,'elbow-straight join')
    def test_open_elbow(self):
        m,c=fixture(); m['elbow0']=m['elbow0'][:-2]; self.assert_bad(m,c,'elbow not closed')
    def test_pipe_wrong_radius(self):
        m,c=fixture(); c['pipes'][0]['radius']=.1; self.assert_bad(m,c,'pipe radius/cross-section')
    def test_silhouette_missing(self):
        m,c=fixture(); c['elbows'][0]['silhouette_points'][0][0]+=1; self.assert_bad(m,c,'elbow silhouette')
    def test_wrong_bend_radius(self):
        m,c=fixture(); c['elbows'][0]['arc']['bend_radius']=.85; self.assert_bad(m,c,'elbow curved centerline/radius')
    def test_box_impostor_retains_join(self):
        m,c=fixture(); p=c['pipes'][0]; y=p['center_y']; z=p['center_z']; r=p['radius']; m['elbow0']=box(3,3.75,y-r,y+r,z-r,z+r); self.assert_bad(m,c,'elbow curved centerline/radius')
    def test_missing_mapping(self):
        m,c=fixture(); c['supports'].pop(); self.assert_bad(m,c,'invalid support mapping')
    def test_removed_liner(self):
        m,c=fixture(); del m['liner00']; self.assert_bad(m,c,'missing mesh liner00')
    def test_displaced_liner(self):
        m,c=fixture(); m['liner00'][:,:,2]+=2; self.assert_bad(m,c,'lost liner seat contact'); self.assert_bad(m,c,'lost liner pipe contact')
    def test_liner_wrong_pipe_mapping(self):
        m,c=fixture(); c['liners'][0]['pipe']='pipe1'; self.assert_bad(m,c,'liner pipe mapping mismatch')
    def test_line_uses_triangles_not_bbox(self):
        tri=np.array([[[0,0,0],[1,0,0],[0,0,1]]],float)
        self.assertEqual(g.hits(tri,.9,.9),[]); self.assertEqual(g.hits(tri,.1,.1),[0.])
    def test_point_triangle_distance(self):
        tri=np.array([[[0,0,0],[1,0,0],[0,0,1]]],float)
        self.assertAlmostEqual(g.point_triangle_distance([.2,2,.2],tri),2)
        self.assertGreater(g.point_triangle_distance([.9,0,.9],tri),.5)

    def test_actual_candidate_and_curvature_negative_controls(self):
        path=g.ROOT/'output/industrial-pipe-rack'
        m=g.load_triangles(path/'candidate.glb'); c=json.loads((path/'geometry-config.json').read_text(encoding='utf8'))
        result=g.validate(m,c); self.assertTrue(result['ok'],result)
        self.assertEqual(len(result['measurements']['liners']),9)
        self.assertEqual((len(result['measurements']['supports']),len(result['measurements']['pipes']),len(result['measurements']['elbows'])),(24,3,6))
        wrong=copy.deepcopy(c); wrong['elbows'][0]['arc']['bend_radius']+=.15
        self.assert_bad(m,wrong,'elbow curved centerline/radius')
        # Retain all end caps and joins, remove interior curved band triangles.
        broken=dict(m); name=c['elbows'][0]['name']; tri=m[name]; center=np.array(c['elbows'][0]['arc']['center']); v=tri.mean(axis=1)-center
        angle=np.arctan2(abs(v[:,0]),v[:,1]); broken[name]=tri[(angle<.4)|(angle>1.15)]
        self.assert_bad(broken,c,'elbow curved centerline/radius')

    def test_candidate_each_liner_removed_or_displaced(self):
        path=g.ROOT/'output/industrial-pipe-rack'
        m=g.load_triangles(path/'candidate.glb'); c=json.loads((path/'geometry-config.json').read_text(encoding='utf8'))
        for liner in c['liners']:
            name=liner['name']
            with self.subTest(name=name, defect='removed'):
                broken=dict(m); del broken[name]; self.assert_bad(broken,c,'missing mesh '+name)
            with self.subTest(name=name, defect='displaced'):
                broken=dict(m); broken[name]=m[name]+np.array([0,0,2.]); r=g.validate(broken,c)
                self.assertTrue(any('lost liner seat contact '+name in e for e in r['errors']),r)
                self.assertTrue(any('lost liner pipe contact '+name in e for e in r['errors']),r)

if __name__=='__main__': unittest.main(verbosity=2)
