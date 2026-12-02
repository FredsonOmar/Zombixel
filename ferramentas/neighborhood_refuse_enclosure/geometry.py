"""Audit transformed triangles in the exported GLB; never modifies the asset."""
from pathlib import Path
import hashlib, importlib.util, itertools, json, sys
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/neighborhood-refuse-enclosure/refuse_a.glb'
REPORT = ROOT / 'output/neighborhood-refuse-enclosure/geometry-report.json'
if len(sys.argv)>1:
    if len(sys.argv)!=3: raise SystemExit('Usage: geometry.py MODEL.glb REPORT.json')
    MODEL,REPORT=map(Path,sys.argv[1:])
def load(path):
    spec = importlib.util.spec_from_file_location('booth_checks', path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
booth = load(ROOT / 'ferramentas/urban_phone_booth/face_checks.py')
base = booth.base
lib, helper = base.library()
lib.controls()
EPS = lib.EPS

def overlap(a,b):
    # Measure both orientations independently; classify by named support edge.
    same = base.same_faces(a,b,lib)
    opposite = base.same_faces(a,b[:,[0,2,1],:],lib)
    return {'same_triangle_pairs':same[0], 'same_area_m2':same[1],
            'opposed_triangle_pairs':opposite[0], 'opposed_area_m2':opposite[1]}

def contact(a,b):
    result = overlap(a,b)
    return bool(result['opposed_area_m2'] > lib.AREA_EPS)

def support_edges():
    edges=set()
    def add(a,b): edges.add(tuple(sorted((a,b))))
    for side in ('left','right'):
        add('wall_'+side+'_return','pad_paved_base')
        add('wall_'+side+'_return','wall_back')
        add('coping_'+side+'_return','wall_'+side+'_return')
        add('coping_'+side+'_return','coping_back')
    add('wall_back','pad_paved_base'); add('coping_back','wall_back')
    for label in 'ABC':
        p='bin_'+label+'_'; add(p+'body',p+'lid')
        for x,y in itertools.product(('left','right'),('front','back')):
            foot=p+'foot_'+x+'_'+y
            add(foot,'pad_paved_base'); add(foot,p+'body')
        for side in ('left','right'):
            mount=p+'handle_mount_'+side
            add(mount,p+'lid'); add(mount,p+'handle_bar')
    return edges

def ray_hit(origin, direction, faces, maxdist):
    # Moller-Trumbore intersection, double-sided, on transformed triangles.
    for t in faces:
        e1=t[1]-t[0]; e2=t[2]-t[0]; h=np.cross(direction,e2); det=np.dot(e1,h)
        if abs(det)<1e-12: continue
        inv=1/det; s=origin-t[0]; u=inv*np.dot(s,h)
        if u < -1e-9 or u > 1+1e-9: continue
        q=np.cross(s,e1); v=inv*np.dot(direction,q)
        if v < -1e-9 or u+v > 1+1e-9: continue
        d=inv*np.dot(e2,q)
        if -EPS <= d <= maxdist+EPS: return True
    return False

def box_like(f, lo, hi):
    oldlo=f.min(axis=(0,1)); oldhi=f.max(axis=(0,1))
    return (f-oldlo)/(oldhi-oldlo)*(np.array(hi)-lo)+lo

def observer(nodes):
    checks={}
    if 'pad_paved_base' in nodes:
        padlo=nodes['pad_paved_base'].min(axis=(0,1)); padhi=nodes['pad_paved_base'].max(axis=(0,1));vertical=int(np.argmin(padhi-padlo))
        checks['pad_absolute_ground']=bool(abs(padlo[vertical])<=EPS)
    else:
        vertical=1;checks['pad_absolute_ground']=False
    def seated(key,a,b):
        if a not in nodes or b not in nodes:
            checks[key]=False;return
        alo=nodes[a].min(axis=(0,1));ahi=nodes[a].max(axis=(0,1));blo=nodes[b].min(axis=(0,1));bhi=nodes[b].max(axis=(0,1));axes=[k for k in range(3) if k!=vertical]
        checks[key]=bool(abs(alo[vertical]-bhi[vertical])<=EPS and all(alo[k]>=blo[k]-EPS and ahi[k]<=bhi[k]+EPS for k in axes))
    def linked(key,a,b):
        checks[key] = a in nodes and b in nodes and contact(nodes[a],nodes[b])
    for side in ('left','right'):
        linked('wall_'+side+'_on_pad','wall_'+side+'_return','pad_paved_base')
        linked('wall_'+side+'_corner','wall_'+side+'_return','wall_back')
        linked('coping_'+side+'_supported','coping_'+side+'_return','wall_'+side+'_return')
        linked('coping_'+side+'_corner','coping_'+side+'_return','coping_back')
    linked('wall_back_on_pad','wall_back','pad_paved_base')
    linked('coping_back_supported','coping_back','wall_back')
    for side in ('left','right'):
        seated('wall_'+side+'_seated','wall_'+side+'_return','pad_paved_base')
        seated('coping_'+side+'_seated','coping_'+side+'_return','wall_'+side+'_return')
    seated('wall_back_seated','wall_back','pad_paved_base');seated('coping_back_seated','coping_back','wall_back')
    for label in 'ABC':
        pre='bin_'+label+'_'; body=pre+'body'; lid=pre+'lid'
        linked(pre+'lid_supported',body,lid)
        for x,y in itertools.product(('left','right'),('front','back')):
            foot=pre+'foot_'+x+'_'+y
            linked(foot+'_on_pad',foot,'pad_paved_base'); linked(foot+'_supports_body',foot,body)
            seated(foot+'_seated',foot,'pad_paved_base')
            if foot in nodes and body in nodes:
                checks[foot+'_body_height']=bool(abs(nodes[foot][:,:,vertical].max()-nodes[body][:,:,vertical].min())<=EPS)
        for side in ('left','right'):
            mount=pre+'handle_mount_'+side
            linked(mount+'_on_lid',mount,lid); linked(mount+'_supports_bar',mount,pre+'handle_bar')
        # Bounding containment is supplementary to triangle contact tests.
        if body in nodes and all(n in nodes for n in ('wall_back','wall_left_return','wall_right_return','pad_paved_base')):
            b=nodes[body]; pad=nodes['pad_paved_base']
            plo=pad.min(axis=(0,1)); phi=pad.max(axis=(0,1)); up=int(np.argmin(phi-plo))
            horizontal=[i for i in range(3) if i!=up]; back=nodes['wall_back']
            depth=min(horizontal,key=lambda i: np.ptp(back[:,:,i])); width=next(i for i in horizontal if i!=depth)
            returns=[nodes['wall_left_return'],nodes['wall_right_return']]
            returns.sort(key=lambda f:f[:,:,width].mean())
            back_high=back[:,:,depth].mean()>(plo[depth]+phi[depth])/2
            depth_ok=(b[:,:,depth].min() >= plo[depth]-EPS and b[:,:,depth].max() <= back[:,:,depth].min()+EPS) if back_high else (b[:,:,depth].max() <= phi[depth]+EPS and b[:,:,depth].min() >= back[:,:,depth].max()-EPS)
            checks[pre+'inside'] = bool(b[:,:,width].min() >= returns[0][:,:,width].max()-EPS and b[:,:,width].max() <= returns[1][:,:,width].min()+EPS and depth_ok)
        else: checks[pre+'inside']=False
    # glTF import coordinates are Y-up: determine front direction from pad and wall,
    # rather than assuming exported axis convention. Corridor is the unoccupied band
    # between the front edge of the pad and the frontmost bin, sampled across width.
    # base.collect transforms glTF to its actual glTF world frame; derive vertical as
    # the shortest pad extent and the depth as the wall-back thin horizontal axis.
    if all(n in nodes for n in ('pad_paved_base','wall_back','bin_A_body','bin_B_body','bin_C_body')):
        p=nodes['pad_paved_base']; w=nodes['wall_back']; lo=p.min(axis=(0,1)); hi=p.max(axis=(0,1))
        up=int(np.argmin(hi-lo)); horizontal=[i for i in range(3) if i!=up]
        depth=min(horizontal,key=lambda i: np.ptp(w[:,:,i])); width=next(i for i in horizontal if i!=depth)
        back_high=w[:,:,depth].mean() > (lo[depth]+hi[depth])/2
        front=lo[depth] if back_high else hi[depth]
        bin_front=(min(nodes['bin_'+x+'_body'][:,:,depth].min() for x in 'ABC') if back_high else max(nodes['bin_'+x+'_body'][:,:,depth].max() for x in 'ABC'))
        span=abs(bin_front-front); direction=np.zeros(3); direction[depth]=1 if back_high else -1
        clear=span > .02
        for x in np.linspace(lo[width]+.25,hi[width]-.25,9):
            for z in (.20,.50,.90):
                origin=np.zeros(3); origin[width]=x; origin[up]=hi[up]+z; origin[depth]=front
                if any(ray_hit(origin,direction,f,span*.8) for name,f in nodes.items() if name!='pad_paved_base'): clear=False
        checks['open_front_corridor_before_bins']=bool(clear)
        # Rays above all bin parts, inside the return walls, to the back wall.
        returns=[nodes.get('wall_left_return'),nodes.get('wall_right_return')]
        hits=[]
        if all(r is not None for r in returns):
            returns.sort(key=lambda f:f[:,:,width].mean())
            left=returns[0][:,:,width].max()+.02; right=returns[1][:,:,width].min()-.02
            bin_top=max(f[:,:,up].max() for name,f in nodes.items() if name.startswith('bin_'))
            height=(bin_top+w[:,:,up].max())/2
            wall_near=w[:,:,depth].min() if back_high else w[:,:,depth].max()
            distance=abs(wall_near-front)
            for x in np.linspace(left,right,9):
                origin=np.zeros(3); origin[width]=x; origin[up]=height; origin[depth]=front
                wall=ray_hit(origin,direction,w,distance+EPS)
                blocked=any(ray_hit(origin,direction,f,distance-EPS*2) for name,f in nodes.items() if name not in ('pad_paved_base','wall_back'))
                hits.append({'width':float(x),'height':float(height),'wall_hit':bool(wall),'blocked_before_wall':bool(blocked)})
        checks['front_to_back_wall_hits_across_width']=bool(hits and all(h['wall_hit'] and not h['blocked_before_wall'] for h in hits) and height>bin_top+EPS and height<w[:,:,up].max()-EPS)
        observer.wall_ray_samples=hits
    else:
        checks['open_front_corridor_before_bins']=False
        checks['front_to_back_wall_hits_across_width']=False
        observer.wall_ray_samples=[]
    return checks

def main():
    rows=base.collect(MODEL)
    nodes=dict(rows)
    if len(nodes)!=len(rows): raise ValueError('Duplicate component names')
    expected={'pad_paved_base','wall_back','wall_left_return','wall_right_return','coping_back','coping_left_return','coping_right_return'}
    for label in 'ABC':
        p='bin_'+label+'_'; expected.update(p+x for x in ('body','lid','handle_mount_left','handle_mount_right','handle_bar'))
        expected.update(p+'foot_'+x+'_'+y for x,y in itertools.product(('left','right'),('front','back')))
    checks=observer(nodes); wall_ray_samples=observer.wall_ray_samples; checks['component_inventory_exact']=set(nodes)==expected
    # Controls mutate only in-memory imported triangles; each uses the same observer.
    mutations={}
    n=dict(nodes); n.pop('bin_A_foot_left_front',None); mutations['remove_foot']=(n,'bin_A_foot_left_front_on_pad')
    n=dict(nodes)
    for name in list(n):
        if name.startswith('bin_B_'): n[name]=n[name]+np.array([0,.10,0])
    mutations['raise_bin']=(n,'bin_B_foot_left_front_on_pad')
    n=dict(nodes); n['coping_back']=n['coping_back']+np.array([0,.10,0]); mutations['float_coping']=(n,'coping_back_supported')
    n=dict(nodes); n['bin_C_handle_bar']=n['bin_C_handle_bar']+np.array([0,.10,0]); mutations['detach_handle']=(n,'bin_C_handle_mount_left_supports_bar')
    n=dict(nodes); p=n['pad_paved_base']; lo=p.min(axis=(0,1)); hi=p.max(axis=(0,1)); up=int(np.argmin(hi-lo)); horiz=[i for i in range(3) if i!=up]; depth=min(horiz,key=lambda i:np.ptp(n['wall_back'][:,:,i])); back_high=n['wall_back'][:,:,depth].mean()>(lo[depth]+hi[depth])/2
    caplo=lo.copy(); caphi=hi.copy(); caplo[up]=hi[up]; caphi[up]=hi[up]+1.1
    if back_high: caphi[depth]=lo[depth]+.04
    else: caplo[depth]=hi[depth]-.04
    n['negative_control_front_cap']=box_like(p,caplo,caphi); mutations['cap_front']=(n,'open_front_corridor_before_bins')
    n=dict(nodes); highlo=caplo.copy(); highhi=caphi.copy(); highlo[up]=1.13; highhi[up]=1.20
    n['negative_control_high_front_cap']=box_like(p,highlo,highhi); mutations['cap_wall_rays']=(n,'front_to_back_wall_hits_across_width')
    n=dict(nodes); n.pop('wall_back'); mutations['remove_back_wall']=(n,'front_to_back_wall_hits_across_width')
    n={name:f+np.array([0,.05,0]) for name,f in nodes.items()};mutations['raise_whole_assembly']=(n,'pad_absolute_ground')
    n=dict(nodes);n['bin_A_foot_left_front']=n['bin_A_foot_left_front']+np.array([0,-.02,0]);mutations['buried_foot']=(n,'bin_A_foot_left_front_seated')
    controls={}
    for name,(mut,key) in mutations.items():
        out=observer(mut); controls[name]={'target_check':key,'baseline_passed':checks[key], 'mutated_passed':out[key], 'detected':bool(checks[key] and not out[key]), 'failed_checks':[k for k,v in out.items() if not v]}
    boxes=[name for name,f in rows if booth.axis_box(f)]; coplanar=[]; volumes=[]; candidates=0; edges=support_edges()
    for (a,fa),(b,fb) in itertools.combinations(rows,2):
        if np.any(np.minimum(fa.max(axis=(0,1)),fb.max(axis=(0,1))) < np.maximum(fa.min(axis=(0,1)),fb.min(axis=(0,1)))-EPS): continue
        candidates+=1
        aa=np.round(fa/EPS)*EPS if a in boxes else fa; bb=np.round(fb/EPS)*EPS if b in boxes else fb
        hit=overlap(aa,bb)
        if hit['same_triangle_pairs'] or hit['opposed_triangle_pairs']:
            coplanar.append({'components':[a,b],**hit,'intentional_opposed':bool(tuple(sorted((a,b))) in edges and hit['opposed_area_m2']>lib.AREA_EPS)})
        if a in boxes and b in boxes and lib.positive_volume(aa,bb): volumes.append([a,b])
    duplicate=rows[0][1]; dup=overlap(duplicate,duplicate)
    def rejected(pair,hit):
        return bool(hit['same_triangle_pairs'] or (hit['opposed_triangle_pairs'] and tuple(sorted(pair)) not in edges))
    unexpected=[x for x in coplanar if rejected(x['components'],x)]
    observed={tuple(sorted(x['components'])) for x in coplanar if x['intentional_opposed']}
    missing_edges=sorted(edges-observed)
    sample=next((x for x in coplanar if x['intentional_opposed'] and not x['same_triangle_pairs']),None)
    pair_controls={'duplicate_coplanar_rejected':rejected(('unrelated_a','unrelated_b'),dup),'same_facing_even_on_support_rejected':bool(sample and rejected(sample['components'],dup)),'unexpected_opposed_rejected':bool(sample and rejected(('unrelated_a','unrelated_b'),sample)),'duplicate_box_volume_rejected':bool(lib.positive_volume(duplicate,duplicate))}
    r={'asset':str(MODEL),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(), 'passed':bool(all(checks.values()) and all(c['detected'] for c in controls.values()) and not unexpected and not missing_edges and not volumes and all(pair_controls.values()) and len(boxes)==len(rows)), 'component_count':len(rows),'expected_components':len(expected),'missing_components':sorted(expected-set(nodes)),'unexpected_components':sorted(set(nodes)-expected), 'functional_checks':checks,'wall_ray_samples':wall_ray_samples,'functional_negative_controls':controls,'box_components_proved':boxes,'candidate_pairs':candidates,'expected_support_edges':[list(e) for e in sorted(edges)],'missing_support_edges':missing_edges,'coplanar_pairs':coplanar,'unexpected_coplanar_pairs':unexpected,'positive_volume_box_pairs':volumes,'pair_negative_controls':pair_controls,'tolerances':{'plane_grid_m':EPS,'area_m2':lib.AREA_EPS}, 'helper_sha256':hashlib.sha256(helper.read_bytes()).hexdigest(), 'method':'Actual transformed GLB triangles; opposed contacts accepted only on explicitly enumerated required support edges; same-facing and unexpected opposed contacts rejected. All proved axis-aligned boxes require zero positive volume. Front-to-back rays above bins reach back wall near both interior edges; corridor before bins separately sampled. Finite sampling is not collision certification.'}
    r['geometry_script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    REPORT.write_text(json.dumps(r,indent=2),encoding='utf8')
    print(json.dumps({'passed':r['passed'],'functional_failures':[k for k,v in checks.items() if not v],'controls':controls,'coplanar_pairs':len(coplanar),'positive_volume_pairs':len(volumes),'report':str(REPORT)},indent=2))
    return 0 if r['passed'] else 1
if __name__=='__main__': sys.exit(main())
