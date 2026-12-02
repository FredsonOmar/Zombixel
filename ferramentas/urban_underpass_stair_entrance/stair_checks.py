"""Read-only nominal transition checks on actual exported stair triangles."""
import numpy as np
import acceptance as a

def measure(m,spec):
    contract=spec['stair_contract'];seq=contract['sequence'];rows=[]
    previous=contract['lower_landing_z'];last_x=spec['stair_dimensions']['lower_landing']['x'][1]
    if len(seq)!=12 or set(x['part'] for x in seq)!={f'tread_{i:02d}' for i in range(1,13)}:return dict(passed=False,error='semantic stair inventory')
    for i,row in enumerate(seq):
        if row['part'] not in m:return dict(passed=False,error='missing '+row['part'])
        t=m[row['part']];lo=t.reshape(-1,3).min(0);hi=t.reshape(-1,3).max(0);rise=hi[2]-previous
        ok=abs(hi[2]-row['tread_z'])<=a.T and abs(lo[0]-last_x)<=a.T and abs(hi[0]-lo[0]-contract['run'])<=a.T and abs(rise-contract['rise'])<=a.T and abs(hi[1]-lo[1]-2.2)<=a.T
        rows.append(dict(part=row['part'],top_z_m=hi[2],rise_m=rise,run_m=hi[0]-lo[0],passed=bool(ok)))
        previous=hi[2];last_x=hi[0]
    u=m['upper_landing'];lo=u.reshape(-1,3).min(0);hi=u.reshape(-1,3).max(0)
    lower=m['foundation'][:,:,2].max();exit_rise=hi[2]-previous
    end=abs(exit_rise-contract['exit_rise'])<=a.T and abs(hi[2]-contract['upper_landing_z'])<=a.T and abs(lo[0]-last_x)<=a.T
    return dict(passed=bool(all(r['passed'] for r in rows) and abs(lower-contract['lower_landing_z'])<=a.T and end),rise_count=len(rows),rows=rows,lower_landing_z_m=lower,upper_landing_z_m=hi[2],exit_rise_m=exit_rise,level_upper_landing=bool(end))

def verify(m,spec):
    current=measure(m,spec);controls={}
    for name in ('tread_01','tread_06','tread_12','upper_landing'):
        controls[name+'_raised_2mm']=not measure({**m,name:m[name]+[0,0,.002]},spec)['passed']
    narrow=m['tread_06'].copy();narrow[:,:,0]=narrow[:,:,0].mean()+.5*(narrow[:,:,0]-narrow[:,:,0].mean())
    controls['half_run_red']=not measure({**m,'tread_06':narrow},spec)['passed']
    controls['missing_last_tread_red']=not measure({k:v for k,v in m.items() if k!='tread_12'},spec)['passed']
    controls['extra_entry_rise_red']=not measure({**m,'foundation':m['foundation']+[0,0,.002]},spec)['passed']
    return dict(passed=current['passed'] and all(controls.values()),measurement=current,negative_controls=controls)
