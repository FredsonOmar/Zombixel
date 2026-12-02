"""Independent artistic section contract: volumetric loose fiber study03.
Bounded grid-projection correction of03A; original03A remains preserved. No assets are imported/generated here. Scale/species are not photo measurements.
"""
from pathlib import Path
import itertools,json,math,random
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
OUT=ROOT/'output/harvested-fiber-tuft/refinement-03b'

def make_spec():
    rng=random.Random(830176);parts=[]
    for i in range(64):
        layer,lane=divmod(i,8);length=rng.uniform(.106,.149);offset=rng.uniform(-.010,.010)
        ry=rng.uniform(.00018,.00029);rz=ry*rng.uniform(.64,.76);phase=rng.uniform(0,2*math.pi);phasez=rng.uniform(0,2*math.pi);freq=rng.uniform(1.2,2.6)
        layer_rng=random.Random(4700+layer);layer_shift=layer_rng.uniform(-.0013,.0013);layer_phase=layer_rng.uniform(0,2*math.pi);layer_slope=layer_rng.uniform(-.03,.03)
        sections=[]
        for k in range(25):
            t=k/24;x=offset+(t-.5)*length;spread=.80+.90*(x/.08)**2
            y=(lane-3.5)*.0018*spread+.0020*math.sin(math.pi*x/.16)+.00028*math.sin(freq*math.pi*x/.15+phase)+layer_shift+.0014*math.sin(1.3*math.pi*x/.16+layer_phase)+layer_slope*x
            z=rz+layer*.00090*(1+.30*(x/.08)**2)+.00030*(x/.08)**2+.00005*(1+math.sin(2.1*math.pi*x/.15+phasez))
            edge=min(k,24-k);taper=(.10,.36,.69,.90)[edge] if edge<4 else 1.
            sections.append({'center':[x,y,z],'radius_y':ry*taper,'radius_z':rz*taper})
        parts.append({'name':f'fiber_{i+1:02d}','material_role':i%3,'layer_artist':layer,'lane_artist':lane,'sections':sections,'artistic_length_m':length})
    datum=min(s['center'][2]-s['radius_z'] for p in parts for s in p['sections'])
    for p in parts:
        for s in p['sections']:s['center'][2]-=datum
    previous=json.loads((HERE.parent/'revision_02/nominal.json').read_text(encoding='utf8'))
    return {'asset_id':'harvested_fiber_tuft','revision':'03B','coordinates':'Artist Z-up metres; independent piecewise-linear centers and elliptical YZ sections','parts':parts,'cross_vertices':8,'materials':previous['materials'],'source_plant_species':'not_selected','method':'Original local scripted volumetric loose-fiber study; scale and64strands artistic/revisable, no external services','purpose':'Address remaining flat aligned sheet appearance by grouping64 fine strands in irregular separated layers, central contraction, wider staggered ends and nonidentical lateral waves; no knots/ties/rope/plant','datum':'Only complete visual group minimum Z=0, not every strand grounded or connected; layered loose arrangement is an artistic proposal, no gravity/strength/contact/stability claim','closed_ends':'Filled octagon caps, flat triangles; same explicit surface construction contract as study02','previous_versioned_sha256':'b6f05da96cb14443efeadd5bbd4689dabcaf1db011093631e0d0ab79dabf0b28','authoring_base_sha256':'9670c20337bb53d1bc29369b7bb3b832bc14b2420b166c4c90204f3f47e32230','reference_scope':'Existing Procotex hackled detail supports fine aligned fibres and visible bundle depth, not whole-object shape or scale. Scutched group supports layered mass only, not knots/folded silhouette or exact artifact. No photos embedded; reuse-rights not established.','separation_contract':'For each pair of piecewise-linear section segments with overlapping X interval, either Y or Z centers maintain constant sign and positive minimum gap minus max endpoint radii on that axis. Apply to actual export only after independent nominal surface matching.','human_approval':'pending','engine_gameplay_integration':'not_authorized','outputs':'Fresh own refinement03 namespace only; preserve studies01/02'}

def clearance(spec):
    rows=[]
    for a,b in itertools.combinations(spec['parts'],2):
        minbound=float('inf');tested=0
        for s0,s1 in zip(a['sections'],a['sections'][1:]):
            for t0,t1 in zip(b['sections'],b['sections'][1:]):
                lo=max(s0['center'][0],t0['center'][0]);hi=min(s1['center'][0],t1['center'][0])
                if hi<lo:continue
                gaps=[]
                for axis,radius in ((1,'radius_y'),(2,'radius_z')):
                    def coord(p,q,x):return p['center'][axis]+(q['center'][axis]-p['center'][axis])*(x-p['center'][0])/(q['center'][0]-p['center'][0])
                    d=[coord(t0,t1,x)-coord(s0,s1,x) for x in (lo,hi)]
                    center=0. if d[0]*d[1]<=0 else min(abs(d[0]),abs(d[1]))
                    gaps.append(center-max(s0[radius],s1[radius])-max(t0[radius],t1[radius]))
                minbound=min(minbound,max(gaps));tested+=1
        rows.append({'parts':[a['name'],b['name']],'segment_pairs':tested,'minimum_axis_gap_m':minbound,'passed':minbound>1e-7})
    return {'passed':all(r['passed'] for r in rows),'pairs':len(rows),'minimum_axis_gap_m':min(r['minimum_axis_gap_m'] for r in rows),'checks':rows,'scope':'Independent nominal preflight only, not exported geometry acceptance. At each overlapping X interval either Y or Z surface envelope is separated.'}

def main():
    spec=make_spec();proof=clearance(spec)
    if not proof['passed']:raise ValueError('Nominal layered clearance failed '+str(proof['minimum_axis_gap_m']))
    if (HERE/'nominal.json').exists() or (OUT/'nominal-clearance.json').exists():raise FileExistsError('Preserve previous nominal evidence')
    OUT.mkdir(parents=True,exist_ok=True)
    for p,r in ((HERE/'nominal.json',spec),(OUT/'nominal-clearance.json',proof)):
        with p.open('x',encoding='utf8') as f:json.dump(r,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
    print('VOLUMETRIC NOMINAL PREFLIGHT',len(spec['parts']),'strands',proof['pairs'],'pairs; minimum axis gap',proof['minimum_axis_gap_m'])
if __name__=='__main__':main()
