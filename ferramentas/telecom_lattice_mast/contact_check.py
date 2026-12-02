"""Checks finite contact samples on the reimported GLB, not structural certification."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2]
def main():
 import bpy
 from mathutils import Vector
 from mathutils.bvhtree import BVHTree
 from collections import Counter
 p=R/'assets/environment_3d/telecom_lattice_mast/mastro_telecom.glb';out=R/'output/telecom-lattice-mast/contact-check.json'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
 def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
 def tree(o):return BVHTree.FromPolygons(verts(o),[list(x.vertices) for x in o.data.polygons],all_triangles=True)
 def near(a,b):
  t=tree(b);return min(t.find_nearest(v)[3] for v in verts(a))
 def get(n):return next(o for o in objects if o.name==n)
 checks=[]
 def check(label,val,limit):
  checks.append({'check':label,'measured_m':val,'limit_m':limit,'pass':val<=limit})
 for i in range(3):
  foot=get('Sapata %d'%i);plate=get('Chapa %d'%i);leg=get('Montante %d'%i)
  check('foot_ground_%d'%i,abs(min(v.z for v in verts(foot))),.001)
  check('foot_plate_%d'%i,near(plate,foot),.001)
  check('plate_leg_%d'%i,near(leg,plate),.14)
  panel=get('Painel antena %d'%i);supports=[o for o in objects if o.name.startswith('Suporte painel %d'%i)]
  if len(supports)!=2:raise RuntimeError('missing antenna supports')
  for n,s in enumerate(supports):
   check('support_leg_%d_%d'%(i,n),near(s,leg),.13);check('support_panel_%d_%d'%(i,n),near(s,panel),.13)
 for i in range(3):
  diagonals=[o for o in objects if o.name.startswith('Diagonal A %d'%i) or o.name.startswith('Diagonal B %d'%i)]
  if len(diagonals)!=10:raise RuntimeError('missing diagonals')
  for n,d in enumerate(diagonals):
   for k in (i,(i+1)%3):check('diagonal_%d_%d_leg_%d'%(i,n,k),near(d,get('Montante %d'%k)),.14)
 result={'model_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'method':'minimum vertex-to-exported-triangle distance on reimported meshes; threshold is conservative, not physics or exhaustive intersection','checks':checks,'passed':all(x['pass'] for x in checks)}
 out.write_text(json.dumps(result,indent=2)+'\n');print('CONTACT',len(checks),result['passed']);
 if not result['passed']:raise RuntimeError('contact failed')
if __name__=='__main__':main()
