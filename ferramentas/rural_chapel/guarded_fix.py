"""Repair only an entirely proven inverse handedness; retain raw, fail closed."""
from pathlib import Path
import json,struct,hashlib,sys
from audit_glb import Audit
ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/'output/rural-chapel/chapel_raw.glb'
OUT=ROOT/'output/rural-chapel/chapel_candidate.glb'
def main():
 a=Audit(RAW); a.parse(); a.images(); a.primitives()
 total=a.stats['totals']; assert a.errors and all('tangent handedness mismatches UV' in e for e in a.errors)
 assert total['tangent_samples']>0 and total['tangent_samples']==total['tangent_handedness_bad'] and total['tangent_direction_bad']==0 and total['degenerate_geometry']==total['degenerate_uv']==total['tangent_bad']==total['normal_bad']==0
 raw=bytearray(RAW.read_bytes()); before=hashlib.sha256(raw).hexdigest(); jl=struct.unpack_from('<I',raw,12)[0]; binstart=12+8+jl+8
 ids={p['attributes']['TANGENT'] for m in a.doc['meshes'] for p in m['primitives']}; offsets=[]
 for i in ids:
  acc=a.doc['accessors'][i]; view=a.doc['bufferViews'][acc['bufferView']]; assert acc['componentType']==5126 and acc['type']=='VEC4'
  stride=view.get('byteStride',16); start=binstart+view.get('byteOffset',0)+acc.get('byteOffset',0)
  for j in range(acc['count']):
   off=start+stride*j+12; val=struct.unpack_from('<f',raw,off)[0]; assert abs(val)==1; struct.pack_into('<f',raw,off,-val); offsets.append(off)
 OUT.write_bytes(raw)
 b=Audit(OUT); b.parse(); b.images(); b.primitives(); assert not b.errors,b.errors
 print(json.dumps({'raw_sha256':before,'candidate_sha256':hashlib.sha256(raw).hexdigest(),'corner_samples':total['tangent_samples'],'raw_bad':total['tangent_handedness_bad'],'corrected_accessors':len(ids),'changed_w_values':len(offsets),'final_totals':b.stats['totals']},indent=2))
if __name__=='__main__': main()
