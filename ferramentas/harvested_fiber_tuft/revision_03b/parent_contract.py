"""Parent-only reviewed artistic acceptance formulas for fiber study03B.
This module performs NO file I/O and is not an input imported/read by the
producer. Adopted after reviewing the exported study; not a human design
approval, pre-authoring contract, plant anatomy or physical certification.
"""
import math
import random
import numpy as np

def acceptance_spec():
    # Independently express the reviewed seed/ranges as a matrix of unit draws,
    # then reconstruct all centers/radii with vectorized formulas, not the
    # producer's section arrays, imports or generator implementation.
    stream=random.Random(830176)
    unit=np.array([[stream.random() for column in range(7)] for row in range(64)])
    length=.106+(.149-.106)*unit[:,0]
    offset=-.010+.020*unit[:,1]
    width_radius=.00018+(.00029-.00018)*unit[:,2]
    height_radius=width_radius*(.64+(.76-.64)*unit[:,3])
    lateral_phase=2*math.pi*unit[:,4]
    vertical_phase=2*math.pi*unit[:,5]
    lateral_frequency=1.2+(2.6-1.2)*unit[:,6]
    layer=np.arange(64)//8;lane=np.arange(64)%8
    # Each layer has its own three consecutive draws from its independent seed.
    per_layer=[]
    for index in range(8):
        draw=random.Random(4700+index)
        per_layer.append([draw.random(),draw.random(),draw.random()])
    layer_unit=np.asarray(per_layer)
    shift=(-.0013+.0026*layer_unit[:,0])[layer]
    phase=(2*math.pi*layer_unit[:,1])[layer]
    slope=(-.03+.06*layer_unit[:,2])[layer]
    t=np.linspace(-.5,.5,25)
    x=offset[:,None]+length[:,None]*t[None,:]
    spread=.80+.90*np.square(x/.08)
    y=(lane[:,None]-3.5)*.0018*spread
    y+=.002*np.sin(math.pi*x/.16)
    y+=.00028*np.sin(lateral_frequency[:,None]*math.pi*x/.15+lateral_phase[:,None])
    y+=shift[:,None]+.0014*np.sin(1.3*math.pi*x/.16+phase[:,None])+slope[:,None]*x
    z=height_radius[:,None]+layer[:,None]*.00090*(1+.30*np.square(x/.08))
    z+=.00030*np.square(x/.08)+.00005*(1+np.sin(2.1*math.pi*x/.15+vertical_phase[:,None]))
    section=np.arange(25);edge=np.minimum(section,24-section)
    taper=np.take([.10,.36,.69,.90,1.],np.minimum(edge,4))
    ry=width_radius[:,None]*taper[None,:];rz=height_radius[:,None]*taper[None,:]
    z-=float(np.min(z-rz))
    centers=np.stack([x,y,z],axis=2)
    parts=[]
    for i in range(64):
        sections=[{'center':centers[i,k].tolist(),'radius_y':float(ry[i,k]),'radius_z':float(rz[i,k])} for k in range(25)]
        parts.append({'name':f'fiber_{i+1:02d}','material_role':i%3,'sections':sections})
    colors=[('Pale flaxlike analytical',[.44,.335,.19,1]),('Mid flaxlike analytical',[.405,.305,.17,1]),('Dark flaxlike analytical',[.37,.28,.155,1])]
    return {'asset_id':'harvested_fiber_tuft','revision':'03B-parent-only','cross_vertices':8,'parts':parts,'materials':[{'name':name,'base_color':color,'metallic':0,'roughness':.94} for name,color in colors],'scope':'Separately written post-review analytical acceptance; not read by builder, no producer arrays or current GLB used to generate expectations.'}
