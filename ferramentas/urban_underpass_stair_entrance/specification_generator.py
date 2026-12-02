"""Generate the independent nominal contract; no builder or model is read."""
import json
from decimal import Decimal as D
from pathlib import Path


def num(value):
    return float(value)


def box(name, lo, hi, material, role):
    x0, y0, z0 = map(num, lo)
    x1, y1, z1 = map(num, hi)
    parts[name] = {
        'min': [x0, y0, z0], 'max': [x1, y1, z1],
        'vertices': [[x0,y0,z0], [x1,y0,z0], [x1,y1,z0], [x0,y1,z0],
                     [x0,y0,z1], [x1,y0,z1], [x1,y1,z1], [x0,y1,z1]],
        'faces': [[0,3,2,1], [4,5,6,7], [0,1,5,4],
                  [1,2,6,5], [2,3,7,6], [3,0,4,7]],
        'material': material, 'role': role,
    }


def interface(part, support, normal, region):
    interfaces.append({'part': part, 'support': support, 'normal': normal,
                       'contact_region': region})


def region(x0, x1, y0, y1, z0, z1):
    return {'min': list(map(num, [x0,y0,z0])), 'max': list(map(num, [x1,y1,z1]))}


parts, interfaces, openings = {}, [], []
box('foundation', (-3,-1.4,0), (3,1.4,.2), 'concrete', 'Grounded foundation; exposed lower landing is part of its top face')
for side, y0, y1 in [('left', D('-1.4'), D('-1.1')), ('right', D('1.1'), D('1.4'))]:
    wall, coping = 'wall_'+side, 'coping_'+side
    box(wall, (-3,y0,.2), (3,y1,3.15), 'concrete', 'Side retaining wall')
    box(coping, (-3,y0,3.15), (3,y1,3.3), 'coping', 'Wall coping')
    interface(wall, 'foundation', [0,0,1], region(-3,3,y0,y1,.2,.2))
    interface(coping, wall, [0,0,1], region(-3,3,y0,y1,3.15,3.15))

sequence = []
for i in range(12):
    x0 = D('-2') + i*D('.32')
    x1 = x0 + D('.32')
    top = D('.2') + (i+1)*D('.18')
    name = 'tread_%02d' % (i+1)
    box(name, (x0,-1.1,.2), (x1,1.1,top), 'concrete', 'Full solid stair block')
    interface(name, 'foundation', [0,0,1], region(x0,x1,-1.1,1.1,.2,.2))
    if i:
        interface(name, 'tread_%02d' % i, [1,0,0], region(x0,x0,-1.1,1.1,.2,top-D('.18')))
    sequence.append({'part': name, 'index_zero_based': i, 'x': [num(x0),num(x1)], 'tread_z': num(top)})
    # A deliberately small open prism, inset from risers and side walls.
    openings.append({'name': 'clear_above_'+name, 'above_part': name,
                     **region(x0+D('.02'),x1-D('.02'),D('-1.08'),D('1.08'),top,top+D('.10')),
                     'interpretation': 'open interior; boundary contact with tread is allowed'})
box('upper_landing', (D('1.84'),-1.1,.2), (3,1.1,D('2.36')), 'concrete', 'Solid upper landing level with final tread')
interface('upper_landing', 'foundation', [0,0,1], region(1.84,3,-1.1,1.1,.2,.2))
interface('upper_landing', 'tread_12', [1,0,0], region(1.84,1.84,-1.1,1.1,.2,2.36))
openings.extend([
    {'name':'clear_above_lower_landing', 'above_part':'foundation', **region(-2.98,-2.02,-1.08,1.08,.2,.3), 'interpretation':'open interior; boundary contact with landing is allowed'},
    {'name':'clear_above_upper_landing', 'above_part':'upper_landing', **region(1.86,2.98,-1.08,1.08,2.36,2.46), 'interpretation':'open interior; boundary contact with landing is allowed'},
])
contract = {
    'source_coordinate_system': 'right-handed, Z-up; stairs ascend in +X',
    'units': 'metres; nominal',
    'parts': parts,
    'materials': {'concrete': {'role': 'foundation, walls, stair blocks and upper landing'}, 'coping': {'role': 'wall coping'}},
    'required_interfaces': interfaces,
    'interface_convention': 'normal points from support toward part; contact_region is the required complete planar overlap',
    'ground_parts': ['foundation'],
    'opening_volumes': openings,
    'opening_convention': 'Each axis-aligned prism interior must be empty of every part. These are conservative samples, not the complete clearance envelope.',
    'stair_contract': {'sequence': sequence, 'rise': .18, 'run': .32, 'lower_landing_z': .2, 'upper_landing_z': 2.36, 'entry_rise': .18, 'exit_rise': 0},
    'stair_sequence': sequence,
    'stair_dimensions': {'count': 12, 'run': .32, 'rise': .18, 'width': 2.2,
                         'lower_landing': {'x': [-3,-2], 'y': [-1.1,1.1], 'z': .2, 'part':'foundation'},
                         'upper_landing': {'x': [1.84,3], 'y': [-1.1,1.1], 'z': 2.36, 'part':'upper_landing'},
                         'entry_rise': .18, 'exit_rise': 0},
    'flags': {'winding': 'outward; faces are zero-based vertex indices', 'independence': 'nominal design; no builder or exported candidate consulted', 'clearance': 'per-tread prisms are inset from next riser; not a headroom or safety certification'}
}
path = Path(__file__).with_name('specification.json')
with path.open('x', encoding='utf-8', newline='\n') as output:
    json.dump(contract, output, indent=2, allow_nan=False)
    output.write('\n')
print(path)
