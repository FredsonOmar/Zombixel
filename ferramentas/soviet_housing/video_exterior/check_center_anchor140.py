"""140 independent child-center anchor observer; recipe geometry, not aesthetics."""
from pathlib import Path
import argparse,json,sys
import numpy as np


def main():
    p=argparse.ArgumentParser();p.add_argument('records');a=p.parse_args();source=Path(a.records);data=json.loads(source.read_text());failures=[];checked=0;distances=[]
    for group in data['families']:
        if group['retained']:continue
        checked+=1;parent=group['parent'];xy=np.asarray([r['center'] for r in group['children']])-parent['center'];s,c=np.sin(parent['angle']),np.cos(parent['angle']);u=(xy[:,0]*c+xy[:,1]*s)/parent['radii'][0];v=(-xy[:,0]*s+xy[:,1]*c)/parent['radii'][1];minimum=float(np.sqrt(u*u+v*v).min());distances.append(minimum)
        if minimum>=.15:failures.append({'family':group['parent_index'],'nearest_normalized_center_distance':minimum})
    if checked!=72:raise RuntimeError(('Wrong number of split families',checked))
    print(json.dumps({'records':str(source),'checked':checked,'failures':len(failures),'nearest_distance_range':[min(distances),max(distances)],'failed_families':failures},indent=2),flush=True)
    return 1 if failures else 0


if __name__=='__main__':sys.exit(main())
