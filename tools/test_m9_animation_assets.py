"""Resource animation acceptance, independent from gameplay and human approval."""
import hashlib
import json
import math
from pathlib import Path
import struct
import unittest

from test_m9_assets import values

ROOT=Path(__file__).resolve().parents[1]


def animated():
    path=ROOT/'assets/weapons/m9_animated.glb'
    if not path.exists():
        raise AssertionError('Animated pistol GLB has not been produced')
    raw=path.read_bytes()
    magic,version,size=struct.unpack_from('<III',raw)
    assert magic==0x46546C67 and version==2 and size==len(raw)
    length=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+length]); offset=20+length
    length,kind=struct.unpack_from('<II',raw,offset)
    assert kind==0x004E4942
    return doc,raw[offset+8:offset+8+length]


def tracks(doc,data,clip):
    animation=next(a for a in doc['animations'] if a['name']==clip)
    out={}
    for channel in animation['channels']:
        sampler=animation['samplers'][channel['sampler']]
        name=doc['nodes'][channel['target']['node']]['name']
        out[name,channel['target']['path']]=(values(doc,data,sampler['input']),values(doc,data,sampler['output']))
    return out


class PistolAnimationTests(unittest.TestCase):
    def test_exported_clips_have_real_time_varying_tracks_and_reset(self):
        doc,data=animated()
        self.assertEqual({a['name'] for a in doc['animations']},{'idle','fire','last_shot','reload','rack','slide_release','inspect','casing_eject'})
        for clip in doc['animations']:
            self.assertTrue(clip['channels'],clip['name'])
            changed=False
            for channel in clip['channels']:
                sampler=clip['samplers'][channel['sampler']]
                times=values(doc,data,sampler['input']); output=values(doc,data,sampler['output'])
                self.assertEqual(len(times),len(output))
                self.assertTrue(all(a[0]<b[0] for a,b in zip(times,times[1:])))
                self.assertEqual(times[0][0],0)
                self.assertGreater(times[-1][0],0)
                changed|=len(set(output))>1
                if clip['name'] not in ('last_shot','rack','slide_release'):
                    self.assertEqual(output[0],output[-1],(clip['name'],channel['target']))
            self.assertTrue(changed,clip['name'])

    def test_fire_has_independent_slide_trigger_hammer_recoil_and_casing(self):
        doc,data=animated(); t=tracks(doc,data,'fire')
        for key in [('SlideModule','translation'),('TriggerPivot','rotation'),('HammerPivot','rotation'),('WeaponMotion','rotation'),('EjectedCasing','translation'),('EjectedCasing','rotation'),('EjectedCasing','scale')]:
            self.assertIn(key,t)
            self.assertGreater(len(set(t[key][1])),1,key)
        self.assertGreater(max(v[0] for v in t['SlideModule','translation'][1]),.06)
        self.assertTrue(all(0<x<=1e-4 for x in t['EjectedCasing','scale'][1][0]),'Hidden casing must not create a singular Godot transform')
        self.assertIn((1,1,1),t['EjectedCasing','scale'][1])
        positions=t['EjectedCasing','translation'][1]
        self.assertGreater(max(v[2] for v in positions)-min(v[2] for v in positions),.25)
        self.assertGreater(max(v[1] for v in positions)-min(v[1] for v in positions),.3)

    def test_hammer_surface_reaches_its_rotation_axis(self):
        doc,data=animated()
        pivot=next(n for n in doc['nodes'] if n['name']=='HammerPivot')
        attached=False
        for child in pivot['children']:
            n=doc['nodes'][child]
            for primitive in doc['meshes'][n['mesh']]['primitives']:
                points=values(doc,data,primitive['attributes']['POSITION'])
                delta=n.get('translation',[0,0,0])
                points=[tuple(p[k]+delta[k] for k in range(3)) for p in points]
                indices=[i[0] for i in values(doc,data,primitive['indices'])]
                for i in range(0,len(indices),3):
                    a,b,c=[points[j] for j in indices[i:i+3]]
                    d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
                    if abs(d)<1e-10:
                        continue
                    u=((b[1]-c[1])*(-c[0])+(c[0]-b[0])*(-c[1]))/d
                    v=((c[1]-a[1])*(-c[0])+(a[0]-c[0])*(-c[1]))/d
                    if u>=-1e-6 and v>=-1e-6 and u+v<=1+1e-6:
                        depth=u*a[2]+v*b[2]+(1-u-v)*c[2]
                        if abs(depth)<.025:
                            attached=True
        self.assertTrue(attached,'Hammer rotates around empty air: no moving surface reaches its pivot')

    def test_reload_keeps_inserted_magazine_aligned_and_inside_grip(self):
        doc,data=animated(); t=tracks(doc,data,'reload')
        nodes={n['name']:n for n in doc['nodes']}
        frame=nodes['Sculpted_frame_and_backstrap']
        p=doc['meshes'][frame['mesh']]['primitives'][0]
        points=values(doc,data,p['attributes']['POSITION'])
        indices=[v[0] for v in values(doc,data,p['indices'])]
        side=[ [points[j] for j in indices[i:i+3]] for i in range(0,len(indices),3)
               if all(abs(points[j][2]-.052)<1e-5 for j in indices[i:i+3])]
        mag=doc['meshes'][nodes['Magazine_body']['mesh']]['primitives'][0]
        vertices=values(doc,data,mag['attributes']['POSITION'])
        def sample(key,stamp):
            ts,vs=t[key]
            for i in range(1,len(ts)):
                if stamp<=ts[i][0]+1e-8:
                    a=(stamp-ts[i-1][0])/(ts[i][0]-ts[i-1][0])
                    return tuple(x+(y-x)*a for x,y in zip(vs[i-1],vs[i]))
            return vs[-1]
        checked=0
        for tick in range(193):
            stamp=tick/60
            delta=sample(('MagazineModule','translation'),stamp)
            rot=sample(('MagazineModule','rotation'),stamp)
            angle=2*math.atan2(rot[2],rot[3]); c,s=math.cos(angle),math.sin(angle)
            world=[(c*x-s*y+delta[0],s*x+c*y+delta[1],z+delta[2]) for x,y,z in vertices]
            if max(v[1] for v in world)>-.325:
                self.assertAlmostEqual(delta[0]+.255*delta[1],0,delta=2e-5,msg=f'Off-axis magazine while inserted at {stamp:.3f}s')
                self.assertAlmostEqual(delta[2],0,delta=2e-5)
                self.assertAlmostEqual(angle,0,delta=2e-5,msg='Magazine tilts while still inside grip')
            for x,y,z in world:
                if not -.32<y<.08:
                    continue
                xs=[]
                for tri in side:
                    for a,b in zip(tri,tri[1:]+tri[:1]):
                        if min(a[1],b[1])<=y<max(a[1],b[1]):
                            xs.append(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))
                self.assertTrue(xs,f'No grip side section at {y}')
                self.assertGreaterEqual(x,min(xs)+.002,f'Magazine breaks through front at {stamp:.3f}s')
                self.assertLessEqual(x,max(xs)-.002,f'Magazine breaks through back at {stamp:.3f}s')
                self.assertLess(abs(z),.047,'Magazine breaks through side panel')
                checked+=1
        self.assertGreater(checked,100)
        floor=doc['meshes'][nodes['Magazine_floorplate']['mesh']]['primitives'][0]
        floor_pts=values(doc,data,floor['attributes']['POSITION'])
        self.assertLess(min(v[1] for v in vertices),max(v[1] for v in floor_pts),'Floorplate floats below body')

    def test_rear_reference_has_solid_serrated_hammer_and_joined_sight(self):
        doc,data=animated()
        names={n['name']:i for i,n in enumerate(doc['nodes'])}
        self.assertIn('Hammer_thumb_pad',names)
        self.assertIn('Rear_sight_bridge',names)
        self.assertGreaterEqual(len([n for n in names if n.startswith('Hammer_thumb_ridge_')]),6)
        hammer=next(n for n in doc['nodes'] if n['name']=='HammerPivot')
        self.assertIn(names['Hammer_thumb_pad'],hammer['children'])
        self.assertFalse(any(n['name']=='Hammer_ring' and 'mesh' in n for n in doc['nodes']),'New reference has a broad thumb pad, not a detached ring')

    def test_preparation_holds_hammer_armed_without_idle_wiggle(self):
        doc,data=animated()
        for name in ('idle','inspect','reload','casing_eject','slide_release'):
            rows=tracks(doc,data,name)['HammerPivot','rotation'][1]
            self.assertEqual(len(set(rows)),1,f'Hammer wiggles outside firing/preparation in {name}')
            self.assertLess(rows[0][2],-.15,'Ready hammer must remain back')
        rack=tracks(doc,data,'rack')['HammerPivot','rotation'][1]
        self.assertLess(rack[-1][2],-.15)
        shot=tracks(doc,data,'fire')['HammerPivot','rotation'][1]
        self.assertEqual(shot[0],shot[-1],'Discharge must return to armed pose, not decocked rest')
        release=tracks(doc,data,'slide_release')['SlideModule','translation'][1]
        self.assertGreater(release[0][0],.08)
        self.assertAlmostEqual(release[-1][0],0)

    def test_armed_thumb_pad_clears_the_retracted_slide_lower_edge(self):
        doc,data=animated(); nodes={n['name']:n for n in doc['nodes']}
        pad=nodes['Hammer_thumb_pad'];pivot=nodes['HammerPivot']
        p=doc['meshes'][pad['mesh']]['primitives'][0]
        points=values(doc,data,p['attributes']['POSITION'])
        offset=pad['translation'];origin=pivot['translation']
        frame=doc['meshes'][nodes['Sculpted_frame_and_backstrap']['mesh']]['primitives'][0]
        frame_pts=values(doc,data,frame['attributes']['POSITION'])
        ids=[v[0] for v in values(doc,data,frame['indices'])]
        side=[[frame_pts[j] for j in ids[i:i+3]] for i in range(0,len(ids),3) if all(abs(frame_pts[j][2]-.052)<1e-5 for j in ids[i:i+3])]
        for clip,stamp in [('rack',.46),('slide_release',0),('last_shot',1.34),('reload',2.4)]:
            ts,qs=tracks(doc,data,clip)['HammerPivot','rotation']
            q=qs[-1]
            for i in range(1,len(ts)):
                if stamp<=ts[i][0]+1e-6:
                    u=(stamp-ts[i-1][0])/(ts[i][0]-ts[i-1][0])
                    q=tuple(a+(b-a)*u for a,b in zip(qs[i-1],qs[i]));break
            angle=2*math.atan2(q[2],q[3]);c,s=math.cos(angle),math.sin(angle)
            ys=[s*(v[0]+offset[0])+c*(v[1]+offset[1])+origin[1] for v in points]
            self.assertLess(min(ys),.190,f'{clip}: thumb pad is entirely above the lower slide edge and gets swallowed')
            # A more extreme angle must not solve occlusion by burying the pad
            # in the fixed backstrap instead. Exact source side envelope.
            for vertex in points:
                x=origin[0]+c*(vertex[0]+offset[0])-s*(vertex[1]+offset[1])
                y=origin[1]+s*(vertex[0]+offset[0])+c*(vertex[1]+offset[1])
                for a,b,d in side:
                    det=(b[1]-d[1])*(a[0]-d[0])+(d[0]-b[0])*(a[1]-d[1])
                    if abs(det)<1e-10:continue
                    u=((b[1]-d[1])*(x-d[0])+(d[0]-b[0])*(y-d[1]))/det
                    v=((d[1]-a[1])*(x-d[0])+(a[0]-d[0])*(y-d[1]))/det
                    self.assertFalse(min(u,v)>1e-6 and u+v<1-1e-6,f'{clip}: lowered pad penetrates the frame')

    def test_closeup_rear_has_crowned_roof_and_round_inset(self):
        doc,data=animated()
        nodes={n['name']:n for n in doc['nodes']}
        self.assertIn('Crowned_rear_cover',nodes,'Flat rectangular roof does not match the close-up')
        self.assertIn('Rear_face_round_inset',nodes,'Rear close-up has a circular dark inset, not a narrow side bar')
        self.assertIn('Rear_face_panel_border',nodes)
        n=nodes['Crowned_rear_cover']
        p=doc['meshes'][n['mesh']]['primitives'][0]
        points=values(doc,data,p['attributes']['POSITION'])
        central=[p[1] for p in points if abs(p[2])<.008]
        edge=[p[1] for p in points if abs(p[2])>.045]
        self.assertGreater(max(central)-max(edge),.005,'Roof must have actual transverse curvature')
        panel=nodes['Rear_face_round_inset']
        pts=values(doc,data,doc['meshes'][panel['mesh']]['primitives'][0]['attributes']['POSITION'])
        self.assertGreater(max(p[2] for p in pts)-min(p[2] for p in pts),.018,'Inset must read as a broad round surface')
        self.assertNotIn('mesh',nodes.get('Superseded_Rear_slide_bridge',{}))

    def test_front_barrel_has_no_solid_metal_plug_in_mouth(self):
        doc,data=animated(); nodes={n['name']:n for n in doc['nodes']}
        hits=[]; front=[]
        for child in nodes['BarrelModule']['children']:
            n=doc['nodes'][child]
            if 'mesh' not in n:
                continue
            for p in doc['meshes'][n['mesh']]['primitives']:
                points=values(doc,data,p['attributes']['POSITION'])
                front.extend(v[0] for v in points)
                ids=[v[0] for v in values(doc,data,p['indices'])]
                for i in range(0,len(ids),3):
                    a,b,c=[points[j] for j in ids[i:i+3]]
                    d=(b[2]-c[2])*(a[1]-c[1])+(c[1]-b[1])*(a[2]-c[2])
                    if abs(d)<1e-10:
                        continue
                    u=((b[2]-c[2])*(.289-c[1])+(c[1]-b[1])*(-c[2]))/d
                    v=((c[2]-a[2])*(.289-c[1])+(a[1]-c[1])*(-c[2]))/d
                    if min(u,v)>=-1e-6 and u+v<=1+1e-6:
                        hits.append((u*a[0]+v*b[0]+(1-u-v)*c[0],p['material'],n['name']))
        self.assertTrue(hits,'Cosmetic recess must have an opaque dark back, not a full-length hole')
        distance,material,name=min(hits)
        self.assertEqual(doc['materials'][material]['name'],'Deep_recess',f'Metal plug masks the dark mouth: {name}')
        self.assertGreater(distance-min(front),.01,'Opening must have visible shallow depth')
        p=doc['meshes'][nodes['Exposed_barrel']['mesh']]['primitives'][0]
        vertices=values(doc,data,p['attributes']['POSITION'])
        self.assertGreater(max(v[2] for v in vertices)-min(v[2] for v in vertices),.06,'Barrel reads too thin in the open top')

    def test_front_cover_is_crowned_and_sight_is_seated(self):
        doc,data=animated(); nodes={n['name']:n for n in doc['nodes']}
        def points(name):
            p=doc['meshes'][nodes[name]['mesh']]['primitives'][0]
            return values(doc,data,p['attributes']['POSITION'])
        roof=points('Front_slide_bridge')
        crown=max((p[1] for p in roof if abs(p[2])<.009),default=max(p[1] for p in roof))
        shoulder=max((p[1] for p in roof if abs(p[2])>.055),default=crown)
        self.assertGreater(crown,.330,'Front cover is still a flat short rectangular extrusion')
        self.assertGreater(crown-shoulder,.015,'Front cover needs a transverse arched silhouette')
        sight=points('Front_sight')
        self.assertLessEqual(min(p[1] for p in sight),crown+.001,'Front sight floats above its cover')
        self.assertGreater(max(p[1] for p in sight),crown+.014)
        ids={n['name']:i for i,n in enumerate(doc['nodes'])}
        self.assertIn(ids['Front_sight'],nodes['SightsModule']['children'])
        self.assertIn(ids['SightsModule'],nodes['SlideModule']['children'])

    def test_front_lower_silhouette_leaves_only_a_thin_frame_seam(self):
        doc,data=animated();nodes={n['name']:n for n in doc['nodes']}
        p=doc['meshes'][nodes['Front_slide_bridge']['mesh']]['primitives'][0]
        points=values(doc,data,p['attributes']['POSITION'])
        ids=[v[0] for v in values(doc,data,p['indices'])]
        # Horizontal side rays through the orange-marked gap. Require an
        # actual exterior wall, not a center-bottom vertex or an overlay.
        for x in (-.492,-.48,-.46,-.43):
            y=.205;hits=[]
            for i in range(0,len(ids),3):
                a,b,c=[points[j] for j in ids[i:i+3]]
                d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
                if abs(d)<1e-10:continue
                u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d
                v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d
                if min(u,v)>=-1e-6 and u+v<=1+1e-6:
                    hits.append(u*a[2]+v*b[2]+(1-u-v)*c[2])
            self.assertTrue(hits,f'Front remains suspended at x={x}')
            self.assertGreater(max(hits),.055)
            self.assertLess(min(hits),-.055)
        self.assertGreater(min(v[1] for v in points),.200,'Keep a visible separation from the fixed frame')

    def test_reload_moves_a_full_magazine_not_just_floorplate(self):
        doc,data=animated(); t=tracks(doc,data,'reload')
        self.assertIn(('MagazineModule','translation'),t)
        self.assertLess(min(v[1] for v in t['MagazineModule','translation'][1]),-.35)
        module=next(n for n in doc['nodes'] if n['name']=='MagazineModule')
        names={doc['nodes'][i]['name'] for i in module['children']}
        self.assertTrue({'Magazine_floorplate','Magazine_body','Magazine_top_visual'}<=names)
        self.assertIn(('DisplayCartridge','translation'),t)
        self.assertIn(('DisplayCartridge','scale'),t)
        case=ROOT/'assets/weapons/m9_casing.glb'
        self.assertTrue(case.is_file())
        manifest=json.loads((ROOT/'assets/weapons/m9_animated.asset.json').read_text(encoding='utf-8'))
        self.assertFalse(manifest['runtime_integrated'])
        self.assertEqual(manifest['base_sha256'],hashlib.sha256((ROOT/'assets/weapons/m9_reference.glb').read_bytes()).hexdigest())


if __name__=='__main__':
    unittest.main()
