"""Mirror90: exact reflected right assembly, same depth/size, outside89 preserved."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'mirrored-door90'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='mirror90_checks')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


def parts(obj,name):
    return [p for m in obj.doc['meshes'] if m['name']==name for p in m['primitives']]


def primitive_records(obj,pr,mirror=False):
    attrs={k:np.asarray(obj.accessor(i)[1]) for k,i in pr['attributes'].items()};ids=np.asarray(obj.accessor(pr['indices'])[1]).reshape(-1,3)
    role=obj.doc['materials'][pr['material']]['name'];out=Counter()
    for row in ids:
        corners=[]
        for index in (row[[0,2,1]] if mirror else row):
            corner=[]
            for key in sorted(attrs):
                v=attrs[key][int(index)].astype(float).copy()
                if mirror:
                    if key=='POSITION':v[0]=14.89-v[0]
                    elif key=='NORMAL':v[0]=-v[0]
                    elif key=='TANGENT':v[0]=-v[0];v[3]=-v[3]
                corner.append((key,tuple(float(x) for x in np.asarray(v,dtype=np.float32))))
            corners.append(tuple(corner))
        out[role,tuple(corners)]+=1
    return out


def right_sources(obj):
    src=parts(obj,'primary_entrance_brown_leaf')+parts(obj,'primary_right_leaf_inset89');pull=[]
    for m in obj.doc['meshes']:
        for p in m['primitives']:
            if obj.doc['materials'][p['material']]['name']!='galvanized_steel':continue
            pos=np.asarray(obj.accessor(p['attributes']['POSITION'])[1]);ix=np.asarray(obj.accessor(p['indices'])[1]).reshape(-1,3);tri=pos[ix]
            mask=((tri[:,:,0]>7.4499)&(tri[:,:,0]<7.6101)&(tri[:,:,1]>1.38)&(tri[:,:,1]<1.42)&(tri[:,:,2]>4.29)&(tri[:,:,2]<4.38)).all(axis=1)
            if mask.any():assert mask.all();pull.append(p)
    assert len(src)==2 and len(pull)==1
    return src+pull


class Mirror90(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before89_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_left_is_unscaled_horizontal_mirror_including_inset_and_pull(self):
        for old,new in self.items:
            left=parts(new,'primary_left_mirrored_door90');self.assertEqual(len(left),3)
            self.assertEqual([new.doc['accessors'][p['indices']]['count']//3 for p in left],[26,18,28])
            for source,target in zip(right_sources(old),left):self.assertEqual(primitive_records(new,target),primitive_records(old,source,mirror=True))
            self.assertFalse(parts(new,'primary_second_door_leaf87'))
            pr=left[1];pos=np.asarray(new.accessor(pr['attributes']['POSITION'])[1]);ix=np.asarray(new.accessor(pr['indices'])[1]).reshape(-1,3);tri=pos[ix]
            for x,y,z in [(7.1,1.8,4.29),(6.94,1.8,4.29),(7.415,1.8,4.294999599456787)]:
                hits=h.ray((x,y,4.6),(0,0,-1),tri);self.assertTrue(hits);self.assertAlmostEqual(4.6-hits[0],z,delta=1e-6)
            rightpull=right_sources(old)[2];rp=np.asarray(old.accessor(rightpull['attributes']['POSITION'])[1]);lp=np.asarray(new.accessor(left[2]['attributes']['POSITION'])[1]);self.assertAlmostEqual(float(rp[:,0].min()-lp[:,0].max()),.01,delta=1e-6)
            for pr in left:
                ps=np.asarray(new.accessor(pr['attributes']['POSITION'])[1]);ix=np.asarray(new.accessor(pr['indices'])[1]).reshape(-1,3);ns=np.asarray(new.accessor(pr['attributes']['NORMAL'])[1])
                for ids in ix:
                    a,b,c=ps[ids];n=np.cross(b-a,c-a);n/=np.linalg.norm(n);self.assertTrue((ns[ids]@n>.999).all())
            self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_replace_only_old_left28_with_mirrored72_all_other89_exact(self):
        for old,new in self.items:
            before,after=records(old),records(new);removed,added=before-after,after-before
            self.assertEqual(sum(removed.values()),28);self.assertEqual(sum(added.values()),72)
            oldleft=parts(old,'primary_second_door_leaf87');self.assertEqual(len(oldleft),1);self.assertEqual(removed,primitive_records(old,oldleft[0]))
            expected=Counter()
            for pr in right_sources(old):expected+=primitive_records(old,pr,mirror=True)
            self.assertEqual(added,expected);self.assertEqual(after-added,before-removed)
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            target=next(i for i,m in enumerate(old.doc['meshes']) if m['name']=='primary_second_door_leaf87')
            for i,m in enumerate(old.doc['meshes']):
                if i!=target:self.assertEqual(new.doc['meshes'][i],m)
            normalized=copy.deepcopy(new.doc);normalized['meshes'][target]=copy.deepcopy(old.doc['meshes'][target]);node=next(i for i,n in enumerate(old.doc['nodes']) if n.get('mesh')==target);normalized['nodes'][node]=copy.deepcopy(old.doc['nodes'][node]);normalized['nodes'][0]['extras'].pop('door_mirror90')
            for key in ('bufferViews','accessors','buffers'):normalized[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(normalized,old.doc)

    def test_user_override_previous_top79_STOP_canonical14(self):
        c=self.claim;self.assertIn('reeplique invertido',c['user_correction'])
        for row in c['before89_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for p,digest in previous['sources'].items():self.assertEqual(sha(p),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Mirror90('test_left_is_unscaled_horizontal_mirror_including_inset_and_pull')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Mirror90)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
