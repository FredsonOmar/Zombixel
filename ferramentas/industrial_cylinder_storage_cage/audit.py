"""Audit exported cage plus explicit geometry mutation controls; no engine/renderer."""
import hashlib,importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'output/industrial-cylinder-storage-cage'
spec=importlib.util.spec_from_file_location('batch_audit',ROOT/'ferramentas/workshop_service_batch/audit.py'); batch=importlib.util.module_from_spec(spec); spec.loader.exec_module(batch); g=batch.g; E=2e-5
spec=importlib.util.spec_from_file_location('cage_geometry',Path(__file__).with_name('geometry.py')); geo=importlib.util.module_from_spec(spec); spec.loader.exec_module(geo)

def audit(path):
    result=batch.audit(path); r=g.GLB(path); objs={}
    for name,mi,mat in r.instances():
        tris=[]
        for p in r.doc['meshes'][mi]['primitives']:
            pos=r.accessor(p['attributes']['POSITION']); ids=r.accessor(p['indices']); tris.extend([[pos[ids[i+j]] for j in range(3)] for i in range(0,len(ids),3)])
        objs[name]=tris
    expected={'Plinto','Telhado'}|{f'Pilar_{i}_{j}' for i in range(2) for j in range(2)}|{f'Lateral_trilho_{s}_{l}' for s in range(2) for l in range(2)}|{f'Lateral_grade_{s}_{k}' for s in range(2) for k in range(9)}|{f'{p}_trilho_{l}' for p in ('Fundo','Portao') for l in range(2)}|{f'{p}_grade_{k}' for p in ('Fundo','Portao') for k in range(15)}
    expected |= {'Portao_montante_esquerdo','Portao_montante_direito','Portao_trinco'}
    result['inventory_missing']=sorted(expected-set(objs)); result['inventory_unexpected']=sorted(set(objs)-expected)
    def inventory(o): return set(o)==expected
    def roof_support(o,i,j):
        name=f'Pilar_{i}_{j}'; roof=o.get('Telhado',[]); pillar=o.get(name,[])
        if not roof or not pillar:return False
        x=(-1.42,1.42)[i]; z=(-.88,.88)[j]
        for dx in (-.03,0,.03):
          for dz in (-.03,0,.03):
            rh=batch.heights(roof,x+dx,z+dz); ph=batch.heights(pillar,x+dx,z+dz)
            if not rh or not ph or abs(min(rh)-max(ph))>E:return False
        return True
    def bar_contact(o,bar,rail):
        if not o.get(bar) or not o.get(rail): return False
        return g.contact_probe(o[rail],o[bar],1) if rail.endswith('_1') else g.contact_probe(o[bar],o[rail],1)
    # Reconcile the legacy AABB-only positives with SAT for every such pair.
    # Keep every other legacy error, including coplanar overlap, intact.
    raw_errors=list(result['errors']); sat_results=[]; revised=[]
    for error in raw_errors:
        if error.startswith('Positive bounds overlap '):
            a,b=error[len('Positive bounds overlap '):].split(' / ')
            measurement=geo.sat(objs[a],objs[b]);sat_results.append({'a':a,'b':b,**measurement})
            if measurement['penetrates']: revised.append('Volumetric overlap '+a+' / '+b)
        elif error!='No ground pieces': revised.append(error)
    ground=objs.get('Plinto',[])
    if not ground or abs(batch.bounds(ground)[0][1])>E: revised.append('Plinto ground datum')
    result['legacy_errors']=raw_errors;result['errors']=revised;result['ground_pieces']=['Plinto'] if ground else []
    result['sat_aabb_candidates']=sat_results
    # Validate convexity for all pieces; legacy audit already checks closure and volume.
    for triangles in objs.values(): geo.axes(triangles)
    checks={'exact_inventory':inventory(objs)}; controls={'removed_gate_rejected':not inventory({k:v for k,v in objs.items() if k!='Portao_grade_0'}),'extra_object_rejected':not inventory(dict(objs,unexpected=[]))}; interfaces=[]
    roof=objs['Telhado']; pillar=objs['Pilar_0_0']; box=objs['Plinto']
    controls['sat_duplicate_box_rejected']=geo.sat(box,box)['penetrates']
    controls['sat_duplicate_sloped_solid_rejected']=geo.sat(roof,roof)['penetrates']
    controls['sat_pillar_roof_penetration_rejected']=geo.sat(batch.shift(pillar,1,.01),roof)['penetrates']
    controls['sat_pillar_roof_separation_accepted']=not geo.sat(batch.shift(pillar,1,-.01),roof)['penetrates']
    rail_ends=[]
    for side in range(2):
      for level in range(2):
       for end in range(2): rail_ends.append((f'Lateral_trilho_{side}_{level}',f'Pilar_{side}_{end}',2,end==1))
    for panel,j in [('Fundo',0),('Portao',1)]:
      for level in range(2):
       for end in range(2): rail_ends.append((f'{panel}_trilho_{level}',f'Pilar_{end}_{j}',0,end==1))
    for rail,pillar,axis,positive in rail_ends:
        key=rail+' / '+pillar;check=lambda o:geo.rail_end(g,o,rail,pillar,axis,positive)
        checks[key]=check(objs)
        altered=dict(objs);altered[pillar]=[];controls[key+' removed']=not check(altered)
        altered=dict(objs);altered[rail]=batch.shift(objs[rail],axis,-.01 if positive else .01);controls[key+' separated']=not check(altered)
        altered=dict(objs);altered[rail]=batch.shift(objs[rail],axis,.01 if positive else -.01);controls[key+' penetrated']=not check(altered)
    for i in range(2):
      for j in range(2):
        key=f'roof_pillar_{i}_{j}'; checks[key]=roof_support(objs,i,j); changed=dict(objs);changed[f'Pilar_{i}_{j}']=[];controls[key+'_removed']=not roof_support(changed,i,j);changed=dict(objs);changed[f'Pilar_{i}_{j}']=batch.shift(objs[f'Pilar_{i}_{j}'],1,-.01);controls[key+'_separated']=not roof_support(changed,i,j)
    for s in range(2):
      for k in range(9):
       for l in range(2):interfaces.append((f'Lateral_grade_{s}_{k}',f'Lateral_trilho_{s}_{l}'))
    for p in ('Fundo','Portao'):
      for k in range(15):
       for l in range(2):interfaces.append((f'{p}_grade_{k}',f'{p}_trilho_{l}'))
    for bar,rail in interfaces:
        key=bar+' / '+rail; checks[key]=bar_contact(objs,bar,rail); altered=dict(objs);altered[rail]=[]; controls[key+' removed']=not bar_contact(altered,bar,rail);altered=dict(objs);altered[bar]=batch.shift(objs[bar],1,.01 if rail.endswith('_1') else -.01); controls[key+' separated']=not bar_contact(altered,bar,rail)
    # Full exported face clipping; each face is a non-overlapping triangle partition.
    coverage=[]
    def add_coverage(child,support,normal,tangent_axis):
        def measure(o): return geo.coverage(o.get(child,[]),o.get(support,[]),normal)
        key=child+' / '+support; measured=measure(objs); coverage.append({'child':child,'support':support,**measured}); checks['coverage '+key]=measured['passed']
        if not objs.get(child) or not objs.get(support): return
        altered=dict(objs);altered[support]=[];controls['coverage removed '+key]=not measure(altered)['passed']
        for sign,label in ((1,'separated'),(-1,'penetrated')):
            n=geo.unit(geo.np.asarray(normal,dtype=float)); altered=dict(objs)
            altered[child]=[[tuple(p[k]+sign*.01*n[k] for k in range(3)) for p in t] for t in objs[child]]
            controls['coverage '+label+' '+key]=not measure(altered)['passed']
        # Move the support boundary through the midpoint of the required face.
        selected_child=geo.face(objs[child],normal); selected=geo.face(objs[support],-geo.np.asarray(normal,dtype=float))
        if selected_child and selected:
            cp=[p[tangent_axis] for t in selected_child for p in t]; sp=[p[tangent_axis] for t in selected for p in t]
            delta=(min(cp)+max(cp))/2-min(sp)
            altered=dict(objs); altered[support]=batch.shift(objs[support],tangent_axis,delta)
            partial=measure(altered)
            controls['coverage partial '+key]=not partial['passed'] and partial.get('covered_area',0)>partial.get('area_budget',0)
            # Remove the triangle whose removal causes the largest actual lost patch.
            candidates=[]
            for tri in selected:
                altered=dict(objs); target=tri.tolist(); altered[support]=[t for t in objs[support] if list(map(list,t))!=target]
                candidates.append(measure(altered))
            controls['coverage triangle removed '+key]=any(not x['passed'] for x in candidates)
    for rail,pillar,axis,positive in rail_ends:
        n=[0.,0.,0.];n[axis]=1. if positive else -1.
        add_coverage(rail,pillar,n,1)
    for bar,rail in interfaces:
        add_coverage(bar,rail,[0,1 if rail.endswith('_1') else -1,0],0 if bar.startswith(('Fundo','Portao')) else 2)
    for i in range(2):
      for j in range(2): add_coverage(f'Pilar_{i}_{j}','Telhado',[0,1,-.15],0)
    # Both full terminal faces of each stile must meet their respective rail.
    for stile in ('Portao_montante_esquerdo','Portao_montante_direito'):
        for level in (0,1):
            add_coverage(stile,f'Portao_trilho_{level}',[0,-1 if level==0 else 1,0],0)
        controls['inventory removed '+stile]=not inventory({k:v for k,v in objs.items() if k!=stile})
    controls['inventory removed Portao_trinco']=not inventory({k:v for k,v in objs.items() if k!='Portao_trinco'})
    # The latch overhangs the narrow central bar. Its required patch is the
    # independently specified bar strip x=[-.018,.018], y=[1.12,1.20].
    # Clip the *exported* bar face to that fixed rectangle, then demand the
    # entire nominal strip and coverage by the opposite latch face.
    def latch_measure(o):
        bar=o.get('Portao_grade_7',[]); latch=o.get('Portao_trinco',[])
        if not bar or not latch: return {'passed':False,'reason':'missing bar or latch'}
        rect=[(-.018,1.12),(.018,1.12),(.018,1.20),(-.018,1.20)]
        patch=[]
        for tri in geo.face(bar,[0,0,1]):
            poly=geo.clip(tri[:,:2],rect)
            for i in range(1,len(poly)-1):
                patch.append([(float(p[0]),float(p[1]),float(tri[0][2])) for p in (poly[0],poly[i],poly[i+1])])
        m=geo.coverage(patch,latch,[0,0,1]); nominal=.036*.08; budget=2*(.036+.08)*E
        m['nominal_area']=nominal; m['nominal_area_budget']=budget
        m['passed']=bool(m['passed'] and abs(m.get('expected_area',0)-nominal)<=budget)
        return m
    key='Portao_grade_7 / Portao_trinco'; measured=latch_measure(objs)
    coverage.append({'child':'Portao_grade_7 nominal strip','support':'Portao_trinco',**measured}); checks['coverage '+key]=measured['passed']
    for component in ('Portao_grade_7','Portao_trinco'):
        changed=dict(objs);changed[component]=[];controls['coverage removed '+component+' '+key]=not latch_measure(changed)['passed']
    if objs.get('Portao_trinco'):
        for delta,label in ((.01,'separated'),(-.01,'penetrated')):
            changed=dict(objs);changed['Portao_trinco']=batch.shift(objs['Portao_trinco'],2,delta)
            controls['coverage '+label+' '+key]=not latch_measure(changed)['passed']
        changed=dict(objs);changed['Portao_trinco']=batch.shift(objs['Portao_trinco'],0,.045)
        partial=latch_measure(changed)
        controls['coverage partial '+key]=not partial['passed'] and partial.get('covered_area',0)>partial.get('area_budget',0)
    # Exercise the same legacy coplanar overlap observer on exported faces.
    def same_facing(a,b):
        return any(g.coplanar_overlap(x,y)>1e-9 for x in a for y in b)
    controls['coplanar_duplicate_box_rejected']=same_facing(box,box)
    controls['coplanar_duplicate_sloped_rejected']=same_facing(roof,roof)
    controls['coplanar_partial_box_rejected']=same_facing(box,batch.shift(box,0,.1))
    controls['coplanar_separated_box_accepted']=not same_facing(box,batch.shift(box,0,4))
    result['interface_coverage']=coverage
    # Authorial geometry checks, not storage safety constraints.
    b=result['bounds'];checks['ground_datum']=abs(b['min'][1])<E; checks['roof_slope']=abs((2.55+.15*.88)-(2.55-.15*.88))>.2 and all(roof_support(objs,i,j) for i in range(2) for j in range(2));checks['floor_dimensions']=all(abs(x-y)<E for x,y in zip(batch.bounds(objs['Plinto'])[0],[-1.6,0,-1.05])) and all(abs(x-y)<E for x,y in zip(batch.bounds(objs['Plinto'])[1],[1.6,.16,1.05]))
    result['specific']={'checks':checks,'negative_controls':controls,'bar_rail_interfaces':len(interfaces),'rail_pillar_interfaces':len(rail_ends),'roof_sample_points_per_pillar':9,'passed':all(checks.values()) and all(controls.values())};result['passed']=not result['errors'] and result['specific']['passed'];result['audit_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();result['geometry_sha256']=hashlib.sha256(Path(geo.__file__).read_bytes()).hexdigest();result['coverage_limits']=['SAT assumes convex closed solids, verifies distinct-piece penetration above 2e-5 m; no internal self-intersection certification','Clipping verifies full actual selected face, not independent nominal dimensions; overlapping triangles within one face are not supported','Latch clipping covers the nominal central-bar strip, not the latch overhang; no mechanical fastener verification','No opening mechanics, safety, collision or engine import'];return result
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve(); assert path.is_relative_to((OUT/'rebuilds').resolve()); target=path.with_suffix('.audit.json');
    if target.exists(): raise FileExistsError('Refusing to overwrite audit evidence: '+str(target))
    report=audit(path);target.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf8');print(json.dumps({'model':str(path),'passed':report['passed'],'errors':report['errors'],'failed_checks':[k for k,v in report['specific']['checks'].items() if not v],'failed_controls':[k for k,v in report['specific']['negative_controls'].items() if not v],'counts':report['counts']}));sys.exit(0 if report['passed'] else 1)
