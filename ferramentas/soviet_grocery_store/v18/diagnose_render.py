"""Frozen v17: test corner normal mapping vs coincident end faces, no GLB writes."""
from pathlib import Path
import ast
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in [("BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'","BASE=ROOT/'output/soviet-grocery-store/v18-corner'"),("BASE/'model-r3/soviet_grocery_store_v3.glb'","ROOT/'output/soviet-grocery-store/v17-concrete/candidate-c/soviet_grocery_store_v17.glb'"),("BASE/'renders-final'","BASE/'diagnosis-renders'")]:
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
previous=ast.parse((HERE.parent/'v15/render.py').read_text(encoding='utf-8'));shots=next(n.value.value for n in previous.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='shots' for t in n.targets));sky=shots[:shots.index('materials=[]')]
shots=sky+"""import bmesh
scene.render.resolution_x=900;scene.render.resolution_y=1000
capture('original',(-10,-7,2.6),(-6.4,-3.45,2.3),61,auto=False)
links=[]
for mat in bpy.data.materials:
 if mat.use_nodes:
  bs=mat.node_tree.nodes.get('Principled BSDF')
  if bs:
   for link in list(bs.inputs['Normal'].links):links.append((mat,link.from_socket,link.to_socket));mat.node_tree.links.remove(link)
capture('normal-disconnected',(-10,-7,2.6),(-6.4,-3.45,2.3),61,auto=False)
for mat,a,b in links:mat.node_tree.links.new(a,b)
removed=[]
for o in meshes:
 if not o.name.startswith('Grocery - Textured weathered mineral plaster'):continue
 bm=bmesh.new();bm.from_mesh(o.data);chosen=[]
 for f in bm.faces:
  p=[o.matrix_world@v.co for v in f.verts]
  # Remove only the front panel left return and its recessed far bevel;
  # preserve side wall. This is a read-only appearance hypothesis, not delivery.
  if all(-6.501<q.x<-6.49 and -3.521<q.y<-3.279 for q in p) and f.normal.x<-.9:
   chosen.append(f)
 removed.append({'object':o.name,'faces':len(chosen)})
 bmesh.ops.delete(bm,geom=chosen,context='FACES');bm.to_mesh(o.data);bm.free();o.data.update()
capture('without-front-panel-return',(-10,-7,2.6),(-6.4,-3.45,2.3),61,auto=False)
(DEST/'hypothesis.json').write_text(json.dumps({'removed_for_diagnosis_only':removed,'model_written':False,'intent':'Localize dark stripe to normal mapping or end-surface overlap; omission is not a proposed final open wall.'},indent=2)+'\\n')
"""
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':");text=text[:start]+shots+text[end:]
# Execute only fixed owned capture helpers, no untrusted executable content.
exec(compile(text,str(SOURCE),'exec'),globals())
