"""Author an independent deterministic section contract for fiber study02.
No geometry exports or source assets are modified by this specification step.
"""
from pathlib import Path
import hashlib,json,math,random
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/harvested-fiber-tuft/refinement-02'

def make_spec():
    rng=random.Random(180713);offsets=[0.]
    for i in range(1,64):offsets.append(offsets[-1]+rng.uniform(.00064,.00094))
    center=(offsets[0]+offsets[-1])/2;parts=[]
    for i,raw_y in enumerate(offsets):
        y0=raw_y-center;length=rng.uniform(.103,.149);xo=rng.uniform(-.013,.013);ry=rng.uniform(.000075,.00013);rz=ry*rng.uniform(.57,.72);phase=rng.uniform(0,2*math.pi);micro=rng.uniform(.000012,.000023)
        sections=[]
        for k in range(25):
            t=k/24;x=xo+(t-.5)*length
            gather=.76+.24*(x/.09)**2
            y=y0*gather+.0025*math.sin(2*math.pi*x/.14)+.0007*math.sin(5*math.pi*x/.14)+micro*math.sin(9*math.pi*x/.14+phase)
            edge=min(k,24-k);taper=(.07,.28,.57,.80)[edge] if edge<4 else 1.
            sections.append({'center':[x,y,rz],'radius_y':ry*taper,'radius_z':rz*taper})
        parts.append({'name':f'fiber_{i+1:02d}','material_role':i%3,'sections':sections,'artistic_length_m':length})
    return {'asset_id':'harvested_fiber_tuft','revision':'02','method':'Original local scripted geometry; independently authored explicit section profile contract','authorization':'Standing continuous local asset refinement;64strands supersede agent-chosen9strip study, not a change to a human-selected count or species','base_canonical_sha256':'9670c20337bb53d1bc29369b7bb3b832bc14b2420b166c4c90204f3f47e32230','source_plant_species':'not_selected','coordinates':'artistZup,metres,artistic/revisable','cross_vertices':8,'cross_plane':'YZ, vertex=center+(0,ry*cos(phi),rz*sin(phi)),phi=2*pi*j/8','closed_ends':'Filled octagon caps, no hollow tubes; flat triangular surfaces','parts':parts,'materials':[{'name':'Pale flaxlike analytical','base_color':[.44,.335,.19,1],'metallic':0,'roughness':.94},{'name':'Mid flaxlike analytical','base_color':[.405,.305,.17,1],'metallic':0,'roughness':.94},{'name':'Dark flaxlike analytical','base_color':[.37,.28,.155,1],'metallic':0,'roughness':.94}],'reference_scope':'Manufacturer hackled-flax closeup supports fine aligned strands/irregular perimeter only; not exact artifact,dimensions,plant selection or permission to redistribute photos','geometric_limits':'64separate solid slender strands. Each central underside ridge can lieZ0; endtaper raises ends slightly. Nearly planar processed-fiber handful,not tangled fluffy cotton mass,rope,plant or loose sticks. No actual fiber strength,manufacturing,physical stability or microscopic botanical realism.','validation_contract':'For distinct segments with overlapping Xintervals, linear centerY difference minus conservative max radiusY must remain positive; prove all segmentpair gaps in parent before authoring and after nominal surface matching. No whole-coil convex hull.','outputs':'Own refinement02 staging only, never overwrite old canonical or evidence','human_approval':'pending','gameplay_engine_integration':'not_authorized'}

def separation(spec):
    pairs=[];minimum=1.
    for ai,a in enumerate(spec['parts']):
        for b in spec['parts'][ai+1:]:
            low=1.;tested=0
            for s0,s1 in zip(a['sections'],a['sections'][1:]):
                for t0,t1 in zip(b['sections'],b['sections'][1:]):
                    left=max(s0['center'][0],t0['center'][0]);right=min(s1['center'][0],t1['center'][0])
                    if right<left:continue
                    def y(row0,row1,x):
                        p,q=row0['center'],row1['center'];return p[1]+(q[1]-p[1])*(x-p[0])/(q[0]-p[0])
                    dl=y(t0,t1,left)-y(s0,s1,left);dr=y(t0,t1,right)-y(s0,s1,right)
                    gap=min(dl,dr)-max(s0['radius_y'],s1['radius_y'])-max(t0['radius_y'],t1['radius_y']);low=min(low,gap);tested+=1
            pairs.append({'pieces':[a['name'],b['name']],'tested_overlapping_x_segment_pairs':tested,'conservative_y_gap_m':low,'passed':low>1e-5});minimum=min(minimum,low)
    return {'passed':all(r['passed'] for r in pairs),'pairs':len(pairs),'minimum_gap_m':minimum,'checks':pairs}

def main():
    spec=make_spec();proof=separation(spec)
    if not proof['passed']:raise ValueError('Nominal strand clearance insufficient: '+str(proof['minimum_gap_m']))
    OUT.mkdir(parents=True,exist_ok=True)
    for p,d in ((HERE/'nominal.json',spec),(OUT/'nominal-separation-preflight.json',proof)):
        with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
    print('NOMINAL PREFLIGHT',len(spec['parts']),'strands',proof['pairs'],'pairs; minimum conservative gap',proof['minimum_gap_m'],'m; no mesh exported')
if __name__=='__main__':main()
