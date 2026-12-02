"""Independent resource, scope and reference-shape gates for tower revision 03.
Finite geometry checks are not capsule traversal, gameplay or structural certification.
"""
from pathlib import Path
from collections import Counter
import argparse,hashlib,importlib.util,json,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/commercial-office-tower/revision-03'
spec=importlib.util.spec_from_file_location('tower_v3_audit',ROOT/'ferramentas/fuel_station/validate.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
MODEL=ROOT/'output/commercial-office-tower/staging/v3-a/commercial_office_tower.glb'
OLD=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial.glb'
OLD_SHA='b6800fbbfb2672258751d52b0b1ad387f7e0e788babb09496b27ef0a548b7186'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def transforms(doc):
    result={}
    def visit(i,parent):
        n=doc['nodes'][i]
        if 'matrix'in n:local=np.array(n['matrix']).reshape((4,4),order='F')
        else:
            x,y,z,w=n.get('rotation',[0,0,0,1]);local=np.eye(4)
            local[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(n.get('scale',[1,1,1]))
            local[:3,3]=n.get('translation',[0,0,0])
        world=parent@local
        if 'mesh'in n:result[n['name']]=(n,world)
        for child in n.get('children',[]):visit(child,world)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:visit(i,np.eye(4))
    return result

def points(a,node,world):
    vertices=[]
    for p in a.doc['meshes'][node['mesh']]['primitives']:
        arr=np.array(a.accessor(p['attributes']['POSITION'])[1]);vertices.append(arr@world[:3,:3].T+world[:3,3])
    return np.concatenate(vertices)

def interior(a,items):
    records=Counter()
    for name,(node,world) in items.items():
        if not name.startswith(('Floor_00_','Floor_01_')):continue
        normal_matrix=np.linalg.inv(world[:3,:3]).T
        for p in a.doc['meshes'][node['mesh']]['primitives']:
            attr=p['attributes'];pos=np.array(a.accessor(attr['POSITION'])[1]);pos=pos@world[:3,:3].T+world[:3,3]
            normals=np.array(a.accessor(attr['NORMAL'])[1])@normal_matrix.T
            normals/=np.linalg.norm(normals,axis=1)[:,None]
            uv=np.array(a.accessor(attr['TEXCOORD_0'])[1]);inds=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3)
            mat=a.doc['materials'][p['material']]['name']
            for tri in inds:
                pp=pos[tri]
                if np.max(np.abs(pp[:,[0,2]]))>11.7:continue
                values=tuple(tuple(np.round(np.r_[pos[i],normals[i],uv[i]],5)) for i in tri)
                key=(mat,min(values,values[1:]+values[:1],values[2:]+values[:2]));records[key]+=1
    return records

class RevisionChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=audit.Audit(MODEL);cls.result=cls.a.run();cls.doc=cls.a.doc;cls.items=transforms(cls.doc)
    def test_resources(self):
        self.assertEqual(self.result['errors'],[]);self.assertEqual(self.result['warnings'],[])
        self.assertEqual(self.result['statistics']['degenerate_triangles'],0)
    def test_ten_floors_not_stretched(self):
        actual={n.split('_')[1] for n in self.items if n.startswith('Floor_')}
        self.assertEqual(actual,{f'{i:02}' for i in range(10)})
        for i in range(10):
            name=f'Floor_{i:02}_Tile';self.assertIn(name,self.items)
            node,world=self.items[name];v=points(self.a,node,world)
            self.assertAlmostEqual(float(v[:,1].max()),0 if i==0 else 6+(i-1)*3.6,places=4)
    def test_projected_glazed_corners(self):
        self.assertIn('Floor_01_CornerGlass',self.items)
        node,w=self.items['Floor_01_CornerGlass'];v=points(self.a,node,w)
        self.assertAlmostEqual(float(np.max(np.abs(v[:,0]))),13.2225,places=3)
        self.assertAlmostEqual(float(np.max(np.abs(v[:,2]))),13.2225,places=3)
        node,w=self.items['Floor_01_FacadeGlass'];v=points(self.a,node,w)
        self.assertAlmostEqual(float(np.max(np.abs(v[:,0]))),12.0225,places=3)
        node,w=self.items['Floor_01_FacadePier'];v=points(self.a,node,w)
        self.assertGreater(float(np.max(np.abs(v[:,0]))),12.7)
    def test_three_main_window_bays_per_face(self):
        node,w=self.items['Floor_01_FacadeGlass'];v=points(self.a,node,w)
        front=v[(v[:,2]>11.9)&(np.abs(v[:,0])<10)]
        bounds=sorted(set(np.round(front[:,0],3)))
        self.assertEqual(bounds,[-8.58,-3.42,-2.58,2.58,3.42,8.58])
        side=v[(v[:,0]>11.9)&(np.abs(v[:,2])<10)]
        self.assertEqual(sorted(set(np.round(side[:,2],3))),bounds)
    def test_no_canopy_or_external_sign(self):
        self.assertFalse(any('EntranceSign' in n for n in self.items))
        # Former canopy envelope, not the upper lintel still belonging to the facade.
        bad=[]
        for name,(n,w) in self.items.items():
            if not name.startswith('Floor_00_'):continue
            for p in self.doc['meshes'][n['mesh']]['primitives']:
                v=np.array(self.a.accessor(p['attributes']['POSITION'])[1]);v=v@w[:3,:3].T+w[:3,3]
                inds=np.array(self.a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);tri=v[inds]
                low=tri.min(axis=1);high=tri.max(axis=1)
                hit=np.all(high>np.array([-4.9,3.0,12.95]),axis=1)&np.all(low<np.array([4.9,3.65,14.25]),axis=1)
                if np.any(hit):bad.append(name)
        self.assertEqual(bad,[])
    def test_regular_facade_without_special_grille_floor(self):
        for mat in ('FacadeGlass','CornerGlass','FacadePier','FacadeTrim','FacadeMullion'):
            nodes=[self.items[f'Floor_{i:02}_{mat}'][0] for i in range(1,10)]
            self.assertEqual(len({n['mesh'] for n in nodes}),1)
        self.assertEqual(len([n for n in self.items if n.endswith('_Red')]),11)
    def test_retained_interior_geometry(self):
        old=audit.Audit(OLD);old.run();before=interior(old,transforms(old.doc));after=interior(self.a,self.items)
        self.assertGreater(sum(before.values()),1000)
        self.assertEqual(before,after,'Interior corner positions/normals/UV/material changed (5-decimal comparison)')
    def test_old_version_and_gameplay_preserved(self):
        self.assertEqual(sha(OLD),OLD_SHA)
        data=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf8'))
        self.assertEqual([p for p,h in data.items() if sha(ROOT/p)!=h],[])
    def test_revision_reference_bytes(self):
        direction=json.loads((ROOT/'references/commercial_office_tower/revision-10-direction/direction.json').read_text(encoding='utf8'))
        self.assertEqual(direction['requested_floor_count'],10)
        for ref in direction['references']:self.assertEqual(sha(Path(ref['path'])),ref['sha256'])

class BuilderGuardChecks(unittest.TestCase):
    def invoke(self,out,claim=None):
        from unittest.mock import patch
        import builtins
        recipe=ROOT/'ferramentas/commercial_office_tower/build_v3.py'
        s=importlib.util.spec_from_file_location('tower_v3_guarded_recipe',recipe);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
        env={'__name__':'guard_fixture','__file__':str(recipe)};exec(compile(m.expanded_source(),str(recipe),'exec'),env)
        real_read=Path.read_text;real_import=builtins.__import__
        def read(path,*args,**kwargs):
            if claim is not None and path==ROOT/'ferramentas/commercial_office_tower/ownership.json':return json.dumps(claim)
            return real_read(path,*args,**kwargs)
        def intercepted(name,*args,**kwargs):
            if name=='bpy':raise RuntimeError('AUTHORING_BOUNDARY_REACHED')
            return real_import(name,*args,**kwargs)
        with patch.object(sys,'argv',['build_v3.py','--','--out',str(out)]),patch.object(Path,'read_text',read),patch.object(builtins,'__import__',intercepted):env['main']()
    def test_existing_output_rejected_before_authoring(self):
        with self.assertRaises(FileExistsError):self.invoke(ROOT/'output/commercial-office-tower/staging/v3-a')
    def test_outside_output_rejected_before_authoring(self):
        with self.assertRaises(ValueError):self.invoke(ROOT/'output/not-owned-tower-destination')
    def test_foreign_owner_rejected_before_authoring(self):
        with self.assertRaisesRegex(RuntimeError,'Foreign or released claim'):
            self.invoke(ROOT/'output/commercial-office-tower/staging/guard-not-created',{'asset_id':'commercial_office_tower','owner':'foreign','state':'reserved'})
    def test_delivered_owner_can_rebuild_without_writes(self):
        target=ROOT/'output/commercial-office-tower/staging/guard-not-created'
        with self.assertRaisesRegex(RuntimeError,'AUTHORING_BOUNDARY_REACHED'):self.invoke(target)
        self.assertFalse(target.exists())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path,default=MODEL);args,remaining=p.parse_known_args();MODEL=args.model
    unittest.main(argv=[sys.argv[0]]+remaining,verbosity=2)
