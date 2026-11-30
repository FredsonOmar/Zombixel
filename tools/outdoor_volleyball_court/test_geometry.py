"""Synthetic triangle fixtures and targeted negative controls for court QA."""
import copy
import unittest
import numpy as np
import geometry as g


def box(lo,hi):
    x,y,z=lo; X,Y,Z=hi
    p=np.array([[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],float)
    return p[np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[3,7,6],[3,6,2],[0,4,7],[0,7,3],[1,2,6],[1,6,5]])]


def fixture():
    dims={'slab':((-5,0,-3),(5,.2,3)), 'paint':((-4,.2,-2),(4,.21,-1.9)),
          'plateL':((-4,.2,-.3),(-3.5,.25,.3)), 'plateR':((3.5,.2,-.3),(4,.25,.3)),
          'postL':((-3.9,.25,-.1),(-3.6,2,.1)), 'postR':((3.6,.25,-.1),(3.9,2,.1)),
          'attachL':((-3.6,1.8,-.05),(-3.4,1.9,.05)), 'attachR':((3.4,1.8,-.05),(3.6,1.9,.05)),
          'top':((-3.4,1.8,-.05),(3.4,1.9,.05)),
          'vertical':((-.05,1,-.05),(.05,1.8,.05))}
    m={n:box(*d) for n,d in dims.items()}
    def s(a,b,axis=1,sign=1): return {'upper':a,'lower':b,'axis':axis,'sign':sign}
    c={'tolerance':.0001,'slab':'slab','paint':['paint'],'posts':['postL','postR'],
       'baseplates':['plateL','plateR'],'net':['top','vertical'],'attachments':['attachL','attachR'],
       'supports':[s('paint','slab'),s('plateL','slab'),s('plateR','slab'),s('postL','plateL'),s('postR','plateR'),
                   s('attachL','postL',0),s('attachR','postR',0,-1),s('attachL','top',0,-1),s('attachR','top',0),s('vertical','top',1,-1)],
       'openings':[{'axis':2,'point':[1,1.4,0],'start':-.2,'end':.2}],
       'strand_probes':[{'axis':2,'point':[0,1.4,0],'start':-.2,'end':.2}]}
    return m,c

class CourtTest(unittest.TestCase):
    def setUp(self): self.m,self.c=fixture()
    def result(self): return g.validate(self.m,self.c)
    def test_green(self): self.assertTrue(self.result()['passed'],self.result()['errors'])
    def test_missing_plate(self):
        del self.m['plateL']; self.assertFalse(self.result()['passed'])
    def test_plate_lift_and_burial(self):
        for delta in (.02,-.02):
            m,c=fixture(); m['plateL'][:,:,1]+=delta
            self.assertFalse(g.validate(m,c)['passed'])
    def test_post_lift_and_burial(self):
        for delta in (.02,-.02):
            m,c=fixture(); m['postL'][:,:,1]+=delta
            self.assertFalse(g.validate(m,c)['passed'])
    def test_floating_assembly(self):
        for t in self.m.values(): t[:,:,1]+=.1
        self.assertFalse(self.result()['passed'])
    def test_hole_blocker_and_finite_ray(self):
        self.assertFalse(g.finite_hit(self.m['vertical'],2,[0,1.4,0],.2,.4,.0001))
        self.m['vertical'][:,:,0]+=1
        self.assertFalse(self.result()['passed'])
    def test_open_and_coplanar_duplicate(self):
        self.m['slab']=self.m['slab'][:-1]; self.assertFalse(self.result()['passed'])
        self.m,self.c=fixture(); self.m['slab']=np.concatenate((self.m['slab'],self.m['slab'][:1])); self.assertFalse(self.result()['passed'])
    def test_wrong_volume(self):
        self.m['slab']=self.m['slab'][:,[0,2,1],:]; self.assertFalse(self.result()['passed'])
    def test_disconnected_attachment(self):
        self.m['attachL'][:,:,0]+=.02
        self.assertFalse(self.result()['passed'])
    def test_missing_support_mapping(self):
        self.c['supports']=self.c['supports'][1:]; self.assertFalse(self.result()['passed'])

if __name__=='__main__': unittest.main()
