"""Animated cosmetic prop acceptance; deliberately separate from gameplay."""
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def read_model():
    raw = (ROOT/'assets/weapons/over_under_reference.glb').read_bytes()
    assert struct.unpack_from('<III', raw) == (0x46546C67, 2, len(raw))
    size, kind = struct.unpack_from('<II', raw, 12)
    assert kind == 0x4E4F534A
    doc = json.loads(raw[20:20+size])
    offset = 20+size
    size, kind = struct.unpack_from('<II',raw,offset)
    assert kind == 0x004E4942 and offset+8+size == len(raw)
    return raw, doc, raw[offset+8:]


def values(doc, data, index):
    accessor = doc['accessors'][index]
    view = doc['bufferViews'][accessor['bufferView']]
    dim = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[accessor['type']]
    fmt = 'f' if accessor['componentType']==5126 else 'I'
    offset = view.get('byteOffset',0)+accessor.get('byteOffset',0)
    flat = struct.unpack_from('<'+fmt*(accessor['count']*dim),data,offset)
    return [flat[i:i+dim] for i in range(0,len(flat),dim)]


def channels(doc,data,clip):
    result = {}
    for channel in clip['channels']:
        sampler = clip['samplers'][channel['sampler']]
        name = doc['nodes'][channel['target']['node']]['name']
        times = [x[0] for x in values(doc,data,sampler['input'])]
        outputs = values(doc,data,sampler['output'])
        result[name,channel['target']['path']] = (times,outputs)
    return result


def mesh_geometry(doc,data,name):
    node=next(n for n in doc['nodes'] if n['name']==name)
    primitive=doc['meshes'][node['mesh']]['primitives'][0]
    points=values(doc,data,primitive['attributes']['POSITION'])
    indices=[i[0] for i in values(doc,data,primitive['indices'])]
    triangles=[[points[j] for j in indices[i:i+3]] for i in range(0,len(indices),3)]
    bounds=([min(p[k] for p in points) for k in range(3)],
            [max(p[k] for p in points) for k in range(3)])
    return list(set(points)),triangles,bounds


def point_inside_surface(point,triangles,bounds):
    if any(point[k]<bounds[0][k]+1e-6 or point[k]>bounds[1][k]-1e-6 for k in range(3)):
        return False
    x,y,z=point
    hits=[]
    for a,b,c in triangles:
        if not min(a[0],b[0],c[0])-1e-8<=x<=max(a[0],b[0],c[0])+1e-8:
            continue
        if not min(a[1],b[1],c[1])-1e-8<=y<=max(a[1],b[1],c[1])+1e-8:
            continue
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-13:
            continue
        u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
        v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
        if min(u,v,1-u-v)<-1e-7:
            continue
        hit=u*a[2]+v*b[2]+(1-u-v)*c[2]
        if hit>z+1e-6 and not any(abs(hit-h)<1e-6 for h in hits):
            hits.append(hit)
    return len(hits)%2==1


def top_surface_at(triangles,x,z,highest=True):
    hits=[]
    for a,b,c in triangles:
        den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
        if abs(den)<1e-13:
            continue
        u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/den
        v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/den
        if min(u,v,1-u-v)>=-1e-6:
            hits.append(u*a[1]+v*b[1]+(1-u-v)*c[1])
    if not hits:
        raise AssertionError(f'No actual support surface at {(x,z)}')
    return max(hits) if highest else min(hits)


class OverUnderResourceTests(unittest.TestCase):
    def test_rear_striped_panel_does_not_extend_under_the_main_plate(self):
        _,doc,data=read_model()
        panel,_,_=mesh_geometry(doc,data,'Top_rear_textured_panel')
        plate,_,_=mesh_geometry(doc,data,'Top_tang_plate')
        gap=min(p[0] for p in plate)-max(p[0] for p in panel)
        self.assertGreater(gap,.0008,'Marked small panel overlaps the larger top plate')
        self.assertLess(gap,.003,'The two top details were separated excessively')

    def test_marked_rear_striped_panel_clears_the_curved_wood(self):
        _,doc,data=read_model()
        points,triangles,_=mesh_geometry(doc,data,'Top_rear_textured_panel')
        _,wood,_=mesh_geometry(doc,data,'Sculpted_walnut_stock')
        samples=points+[tuple(sum(p[k] for p in tri)/3 for k in range(3)) for tri in triangles]
        for x,y,z in samples:
            gap=y-top_surface_at(wood,x,z)
            self.assertGreaterEqual(gap,.00005,'Marked small rear panel penetrates the stock')
            self.assertLessEqual(gap,.0035,'Marked small rear panel floats above the stock')

    def test_all_seven_rear_stripes_clear_their_actual_panel(self):
        _,doc,data=read_model()
        _,panel,_=mesh_geometry(doc,data,'Top_rear_textured_panel')
        for i in range(7):
            points,triangles,_=mesh_geometry(doc,data,f'Top_rear_panel_rib_{i:02}')
            samples=points+[tuple(sum(p[k] for p in tri)/3 for k in range(3)) for tri in triangles]
            for x,y,z in samples:
                gap=y-top_surface_at(panel,x,z)
                self.assertGreaterEqual(gap,.00005,f'Rear stripe {i} cuts through its panel')
                self.assertLessEqual(gap,.0012,f'Rear stripe {i} floats above its panel')

    def test_plate_surface_does_not_sink_between_its_seated_corners(self):
        _,doc,data=read_model()
        _,triangles,_=mesh_geometry(doc,data,'Top_tang_plate')
        _,wood,_=mesh_geometry(doc,data,'Sculpted_walnut_stock')
        for tri in triangles:
            for weights in ((1/3,1/3,1/3),(.5,.25,.25),(.25,.5,.25),(.25,.25,.5)):
                x,y,z=[sum(p[k]*w for p,w in zip(tri,weights)) for k in range(3)]
                if (324-505)/910<x<(350-505)/910 and abs(z)<.008:
                    self.assertGreater(y-top_surface_at(wood,x,z),-.0002,
                        'Plate triangle crosses the wood between its vertices')

    def test_painted_front_seam_stays_close_through_opening(self):
        _,doc,data=read_model()
        origin=next(n['translation'] for n in doc['nodes'] if n['name']=='BarrelHinge')
        radius=math.hypot(5,15)/910
        collar,_,_=mesh_geometry(doc,data,'Foreend_joint_ferrule')
        contact=[p for p in collar if abs(p[2])>.0218 and
                 radius-.0001<math.hypot(p[0],p[1])<radius+.0025]
        self.assertGreater(len(contact),8,'Painted front edge has no matching outer contact surface')
        walls=[]
        for sign in (-1,1):
            points,_,_=mesh_geometry(doc,data,f'Receiver_joint_cheek_{sign}')
            walls.extend(p for p in points if p[0]>(445-505)/910 and
                abs(math.hypot(p[0]-origin[0],p[1]-origin[1])-radius)<.001)
        self.assertGreater(len(walls),40)
        for step in range(17):
            angle=-.86*step/16
            co,si=math.cos(angle),math.sin(angle)
            moved=[(origin[0]+co*x-si*y,origin[1]+si*x+co*y,z) for x,y,z in contact]
            gap=min(math.dist(p,q) for p in moved for q in walls)
            self.assertLess(gap,.0017,f'Painted front seam separates in opening pose {step}/16')

    def test_painted_plate_tail_is_seated_on_the_actual_stock(self):
        _,doc,data=read_model()
        node=next(n for n in doc['nodes'] if n['name']=='Top_tang_plate')
        primitive=doc['meshes'][node['mesh']]['primitives'][0]
        plate=values(doc,data,primitive['attributes']['POSITION'])
        normals=values(doc,data,primitive['attributes']['NORMAL'])
        _,stock_triangles,_=mesh_geometry(doc,data,'Sculpted_walnut_stock')
        # The seating face, not the raised chamfer or the plate's upper face.
        underside=set(p for p,n in zip(plate,normals) if n[1]<-.85 and p[0]<(347-505)/910)
        self.assertTrue(underside,'Plate has no downward-facing seating surface')
        for x,y,z in underside:
            gap=y-top_surface_at(stock_triangles,x,z)
            self.assertGreaterEqual(gap,-.0002,'Plate tail cuts into the wood')
            # Seating clearance (.0004) plus the existing .001 edge chamfer.
            self.assertLessEqual(gap,.0015,'Painted plate end floats above the wood')

    def test_cutout_trim_does_not_cut_through_the_rounded_skins(self):
        _,doc,data=read_model()
        skins=[mesh_geometry(doc,data,name) for name in
               ('Breech_face_lower_rim','Breech_face_upper_rim')]
        outer=max(abs(p[2]) for points,_,_ in skins for p in points)
        for sign in (-1,1):
            for part in ('Breech_cutout_lower_land','Breech_side_cutout'):
                points,_,_=mesh_geometry(doc,data,f'{part}_{sign}')
                self.assertGreater(min(abs(p[2]) for p in points),outer+.0001,
                    f'{part} must lie outside the curved skin, not intersect it')

    def test_painted_cavity_does_not_contain_the_moving_exterior(self):
        _,doc,data=read_model()
        origin=next(n['translation'] for n in doc['nodes'] if n['name']=='BarrelHinge')
        fixed={name:mesh_geometry(doc,data,name)[1:] for name in (
            'Contoured_receiver','Receiver_open_face','Receiver_joint_underside',
            'Receiver_joint_cheek_-1','Receiver_joint_cheek_1',
            'Receiver_sculpted_shoulder_-1','Receiver_sculpted_shoulder_1')}
        moving={name:mesh_geometry(doc,data,name)[0] for name in (
            'Breech_face_lower_rim','Breech_face_upper_rim','Breech_outer_cheek_1',
            'Breech_outer_cheek_-1','Breech_satin_bridge','Foreend_joint_ferrule',
            'Rounded_walnut_foreend','Breech_visible_lower_shroud',
            'Breech_cutout_lower_land_-1','Breech_cutout_lower_land_1')}
        for step in range(17):
            angle=-.86*step/16
            co,si=math.cos(angle),math.sin(angle)
            for moving_name,points in moving.items():
                for x,y,z in points:
                    p=(origin[0]+co*x-si*y,origin[1]+si*x+co*y,z)
                    for fixed_name,(triangles,bounds) in fixed.items():
                        self.assertFalse(point_inside_surface(p,triangles,bounds),
                            f'Painted-area penetration: {moving_name} inside {fixed_name}, pose {step}/16, point {p}')

    def test_painted_lower_joint_has_a_continuous_rounded_exterior(self):
        _,doc,data = read_model()
        nodes = {n['name']:n for n in doc['nodes']}
        required = {'Receiver_joint_cheek_-1','Receiver_joint_cheek_1',
                    'Receiver_joint_underside','Foreend_joint_ferrule'}
        self.assertTrue(required <= set(nodes), 'Painted joint still ends in disconnected flat cuts')
        receiver_children = {doc['nodes'][i]['name'] for i in nodes['ReceiverModule']['children']}
        foreend_children = {doc['nodes'][i]['name'] for i in nodes['ForeendModule']['children']}
        self.assertTrue({'Receiver_joint_cheek_-1','Receiver_joint_cheek_1','Receiver_joint_underside'} <= receiver_children)
        self.assertIn('Foreend_joint_ferrule',foreend_children)
        for name in ('Receiver_joint_cheek_-1','Receiver_joint_cheek_1'):
            primitive = doc['meshes'][nodes[name]['mesh']]['primitives'][0]
            positions = values(doc,data,primitive['attributes']['POSITION'])
            self.assertGreater(max(p[0] for p in positions),-.043)
            self.assertGreater(len({(round(p[0],5),round(p[1],5)) for p in positions}),30)
        wood = nodes['Rounded_walnut_foreend']
        primitive = doc['meshes'][wood['mesh']]['primitives'][0]
        positions = values(doc,data,primitive['attributes']['POSITION'])
        # A curved rear boundary must no longer be one constant-X cut plane.
        xs = [p[0] for p in positions]
        self.assertGreater(min(xs),.008)
        self.assertNotIn('Breech_lower_rounded_heel',nodes)

    def test_closeup_has_top_lever_volume_and_open_breech_relief(self):
        _,doc,data = read_model()
        nodes = {n['name']:n for n in doc['nodes']}
        required = {'Top_lever_silhouette','Top_lever_round_base','Top_tang_plate',
                    'Breech_outer_cheek_-1','Breech_outer_cheek_1',
                    'Breech_face_upper_rim','Breech_face_lower_rim',
                    'Breech_side_cutout_-1','Breech_side_cutout_1',
                    'Breech_satin_bridge','Receiver_open_face'}
        self.assertTrue(required <= set(nodes), 'The requested close-up is still a plain slab')
        lever = nodes['Top_lever_silhouette']
        primitive = doc['meshes'][lever['mesh']]['primitives'][0]
        positions = values(doc,data,primitive['attributes']['POSITION'])
        span = [max(p[k] for p in positions)-min(p[k] for p in positions) for k in range(3)]
        self.assertGreater(span[0],.05)
        self.assertGreater(span[2],.018,'Top lever needs a curved planform, not a side extrusion')
        self.assertLess(span[1],.025)
        self.assertLess(min(p[1] for p in positions),-.008,
                        'The curved lever tail must descend toward the wooden neck')
        for label in ('Breech_face_upper_rim','Breech_face_lower_rim'):
            primitive = doc['meshes'][nodes[label]['mesh']]['primitives'][0]
            positions = values(doc,data,primitive['attributes']['POSITION'])
            self.assertGreater(max(p[2] for p in positions)-min(p[2] for p in positions),.02)
        pivot = nodes['TopLeverPivot']
        self.assertIn('Top_lever_round_base',{doc['nodes'][i]['name'] for i in pivot['children']})

    def test_complete_reload_exposes_open_insert_close_and_reset_states(self):
        _,doc,data = read_model()
        clips = {a['name']:a for a in doc.get('animations',[])}
        required = {'Open','Eject','Load_Two','Close','Reload_Full','Reset'}
        self.assertTrue(required <= set(clips), 'Missing reusable loading animation clips')
        tracks = channels(doc,data,clips['Reload_Full'])
        hinge = tracks['BarrelHinge','rotation'][1]
        self.assertAlmostEqual(hinge[0][2],0,places=5)
        self.assertLess(min(q[2] for q in hinge),-.3, 'The actual front assembly must open')
        self.assertAlmostEqual(hinge[-1][2],0,places=5)
        self.assertTrue(all(abs(sum(v*v for v in q)-1)<1e-5 for q in hinge))
        for name in ('SpentUpper','SpentLower'):
            scale = tracks[name,'scale'][1]
            self.assertEqual(scale[0],(1.,1.,1.))
            self.assertTrue(all(0 < v < .001 for v in scale[-1]))
        for name in ('FreshUpper','FreshLower'):
            scale = tracks[name,'scale'][1]
            self.assertTrue(all(0 < v < .001 for v in scale[0]))
            self.assertEqual(scale[-1],(1.,1.,1.))
            movement = tracks[name,'translation'][1]
            self.assertLess(min(p[0] for p in movement),-.10)
            self.assertEqual(movement[-1],(0.,0.,0.))
        reset = channels(doc,data,clips['Reset'])
        self.assertEqual(reset['BarrelHinge','rotation'][1][-1],(0.,0.,0.,1.))
        self.assertTrue(all(0 < v < .001 for v in reset['FreshUpper','scale'][1][-1]))
        self.assertEqual(reset['SpentUpper','scale'][1][-1],(1.,1.,1.))
        for clip in clips.values():
            for times, outputs in channels(doc,data,clip).values():
                self.assertEqual(len(times),len(outputs))
                self.assertTrue(all(b>a for a,b in zip(times,times[1:])))
                self.assertTrue(all(math.isfinite(x) for row in outputs for x in row))
        nodes = {n['name']:n for n in doc['nodes']}
        children = {doc['nodes'][i]['name'] for i in nodes['BarrelHinge']['children']}
        self.assertTrue({'ForeendModule','BarrelsModule','CartridgesModule'} <= children)

    def test_hidden_cartridges_keep_an_invertible_transform(self):
        _,doc,_ = read_model()
        for node in doc['nodes']:
            scale = node.get('scale',[1,1,1])
            self.assertTrue(all(v>0 for v in scale), 'Zero-scale glTF nodes break Godot quaternion extraction')

    def test_editor_import_preserves_constant_restore_tracks(self):
        preset = (ROOT/'assets/weapons/over_under_reference.glb.import').read_text(encoding='utf-8')
        self.assertIn('animation/remove_immutable_tracks=false',preset)
        self.assertIn('source_file="res://assets/weapons/over_under_reference.glb"',preset)

    def test_geometry_textures_and_provenance_are_valid(self):
        raw,doc,data = read_model()
        triangles = 0
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                p = values(doc,data,primitive['attributes']['POSITION'])
                n = values(doc,data,primitive['attributes']['NORMAL'])
                uv = values(doc,data,primitive['attributes']['TEXCOORD_0'])
                indices = [i[0] for i in values(doc,data,primitive['indices'])]
                self.assertEqual(len(p),len(n))
                self.assertEqual(len(p),len(uv))
                self.assertTrue(all(math.isfinite(v) for row in p+n+uv for v in row))
                self.assertTrue(all(abs(sum(v*v for v in normal)-1)<1e-4 for normal in n))
                self.assertTrue(all(0<=i<len(p) for i in indices))
                self.assertEqual(len(indices)%3,0)
                triangles += len(indices)//3
        for image in doc['images']:
            view = doc['bufferViews'][image['bufferView']]
            start = view.get('byteOffset',0)
            with Image.open(io.BytesIO(data[start:start+view['byteLength']])) as decoded:
                decoded.verify()
        report = json.loads((ROOT/'assets/weapons/over_under_reference.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(triangles,report['triangles'])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),report['sha256'])
        self.assertFalse(report['runtime_integrated'])


if __name__=='__main__':
    unittest.main(verbosity=2)
