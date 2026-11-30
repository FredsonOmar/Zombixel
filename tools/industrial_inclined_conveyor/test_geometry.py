"""Offline exported-triangle conveyor checks. python -B test_geometry.py MODEL.glb
Requires numpy and repository reference readers. Blender author coordinates after glTF conversion.
Finite ray samples, in metres; no collision, engineering, or visual certification.
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]

import geometry_common as REF

def collect(path):
    return REF.collect(path)

NAMES = ('Belt_Top', 'Belt_Return', 'Belt_End_Low', 'Belt_End_High',
         'Drum_Low', 'Drum_High', 'Rail_Left', 'Rail_Right',
         'Support_Low_Left', 'Support_Low_Right', 'Support_High_Left', 'Support_High_Right',
         'Foot_Low_Left', 'Foot_Low_Right', 'Foot_High_Left', 'Foot_High_Right')

def index_nodes(nodes):
    out = {}
    for n, f in nodes:
        out.setdefault(n, []).append(f)
    return out

def void_observer(faces, x, y, lo, hi):
    h = REF.heights(faces, x, y)
    return [float(z) for z in h if lo + .015 < z < hi - .015]

def inspect(nodes):
    errors = []
    groups = index_nodes(nodes)
    for n in NAMES:
        if len(groups.get(n, [])) != 1:
            errors.append('required unique mesh: ' + n)
    def one(n):
        a = groups.get(n, [])
        return a[0] if len(a) == 1 else None
    checks = {'required_names': {n: len(groups.get(n, [])) for n in NAMES}}
    top, ret = one('Belt_Top'), one('Belt_Return')
    if top is not None and ret is not None:
        tl, th = top.min(axis=(0, 1)), top.max(axis=(0, 1))
        rl, rh = ret.min(axis=(0, 1)), ret.max(axis=(0, 1))
        left, right = max(tl[0], rl[0], -3), min(th[0], rh[0], 3)
        yl, yh = max(tl[1], rl[1]), min(th[1], rh[1])
        samples = []
        if right-left < 5.5 or yh-yl < .2:
            errors.append('belt runs lack common longitudinal/width coverage')
        else:
            for x in np.linspace(left+.1, right-.1, 7):
                for y in np.linspace(yl+.15*(yh-yl), yh-.15*(yh-yl), 3):
                    t, r = REF.heights(top, x, y), REF.heights(ret, x, y)
                    tv = float(max(t)) if len(t) else None
                    rv = float(max(r)) if len(r) else None
                    # Frozen authored datum: drum centres follow this grade;
                    # upper belt exterior is offset .43 m along its normal.
                    expected = 1.7 + (x+3)*.25 + .43*np.sqrt(1+.25**2)
                    samples.append({'x':float(x), 'y':float(y), 'top_z':tv, 'return_z':rv})
                    if tv is None or rv is None or abs(tv-expected) > .015 or tv-rv < .70:
                        errors.append('belt surface, grade or return gap at %.3f,%.3f' % (x,y))
                    if len(t) and not .06 <= float(max(t)-min(t)) <= .19:
                        errors.append('top belt thickness at %.3f,%.3f' % (x,y))
                    if len(r) and not .06 <= float(max(r)-min(r)) <= .19:
                        errors.append('return belt thickness at %.3f,%.3f' % (x,y))
        checks['belt_samples'] = samples
        obstacles = [(n, f) for n, f in nodes if n not in ('Belt_Top','Belt_Return')]
        void_samples = []
        if right-left >= 5.5 and yh-yl >= .2:
            # Deliberately sample the middle away from end drums and trestles.
            # Inter-roller windows, not the deliberately occupied roller axes.
            for x in (-.425, .425, 1.275):
                for y in np.linspace(yl+.3*(yh-yl), yh-.3*(yh-yl), 3):
                    t, r = REF.heights(top,x,y), REF.heights(ret,x,y)
                    if not len(t) or not len(r): continue
                    low, high = float(max(r)), float(min(t))
                    hits = [n for n,f in obstacles if void_observer(f,x,y,low,high)]
                    below = [n for n,f in obstacles if void_observer(f,x,y,.08,low-.08)]
                    void_samples.append({'x':x,'y':float(y),'return_gap_hits':hits,'underframe_hits':below})
                    if hits: errors.append('return void obstructed at %.3f,%.3f: %s' % (x,y,hits))
                    if below: errors.append('underframe void obstructed at %.3f,%.3f: %s' % (x,y,below))
        checks['void_samples'] = void_samples
        # Exact observer control: add a triangle spanning a sampled void ray.
        if void_samples:
            s = void_samples[len(void_samples)//2]; x,y = s['x'],s['y']
            t, r = REF.heights(top,x,y), REF.heights(ret,x,y)
            z = (float(min(t))+float(max(r)))/2
            cap = np.array([[[x-1,y-1,z],[x+1,y-1,z],[x,y+1,z]]])
            checks['synthetic_cap_detected'] = bool(void_observer(cap,x,y,float(max(r)),float(min(t))))
            if not checks['synthetic_cap_detected']: errors.append('synthetic cap observer failed')
    checks['drums'] = []
    for end,x in (('Low',-3),('High',3)):
        drum=one('Drum_'+end)
        if drum is not None:
            lo,hi=drum.min(axis=(0,1)),drum.max(axis=(0,1))
            dx,dz=float(hi[0]-lo[0]),float(hi[2]-lo[2])
            checks['drums'].append({'node':'Drum_'+end,'x_diameter_m':dx,'z_diameter_m':dz,'center_x_m':float((hi[0]+lo[0])/2)})
            if abs(dx-.7)>.12 or abs(dz-.7)>.12 or abs((hi[0]+lo[0])/2-x)>.12:
                errors.append('drum envelope or endpoint: Drum_'+end)
    for name in ('Rail_Left','Rail_Right'):
        f = one(name)
        if f is not None:
            lo,hi = f.min(axis=(0,1)),f.max(axis=(0,1))
            if hi[0]-lo[0] < 5.5: errors.append('rail does not span conveyor: '+name)
    if all(one(n) is not None for n in ('Rail_Left','Rail_Right')):
        a,b = (float(one(n)[:,:,1].mean()) for n in ('Rail_Left','Rail_Right'))
        if a*b >= 0: errors.append('rails not on opposite sides of centerline')
    return {'passed':not errors,'errors':errors,'checks':checks,
            'limitations':['Author frame assumes standard Blender glTF Y-up export, converted to X travel/Y width/Z up.',
                           'Rays are finite samples, not proof of a clear volume; other cross members may intersect sampled void.',
                           'Top exterior follows drum-centre datum plus .43 m normal offset; grade tolerance .015 m. Nine void rays lie in explicitly inter-roller windows, not over the rollers.',
                           'No engine, render, structural or physical certification.']}

def cli(run):
    path = Path(sys.argv[1]) if len(sys.argv)==2 else None
    report = {'passed':False, 'model':str(path) if path else None, 'sha256':None}
    try:
        if path is None: raise ValueError('usage: python -B script.py MODEL.glb')
        report['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        report.update(run(collect(path)))
    except Exception as exc:
        report['errors'] = [type(exc).__name__ + ': ' + str(exc)]
    print(json.dumps(report, allow_nan=False))
    return 0 if report['passed'] else 1

if __name__ == '__main__': sys.exit(cli(inspect))
