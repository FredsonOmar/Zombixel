"""Primary entrance silhouette study: low left wing and raised main canopy.
Artistic geometry inferred from same-shot frames, not surveyed roof/structure.
Builder coordinates are X horizontal, Y up, Z out from facade.
"""
def prism(x0,x1,z0,z1,b0,b1,t0,t1):
    p=[(x0,b0,z0),(x1,b0,z0),(x1,b1,z1),(x0,b1,z1),
       (x0,t0,z0),(x1,t0,z0),(x1,t1,z1),(x0,t1,z1)]
    assert x1>x0 and z1>z0 and t0>b0 and t1>b1
    return [[p[i] for i in ids] for ids in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0))]

def attach(model,box,components,concrete,metal):
    def wedge(name,x0,x1,z0,z1,b0,b1,t0,t1,mat):
        faces=prism(x0,x1,z0,z1,b0,b1,t0,t1)
        model.mesh(name,faces,mat)
        components.append({'name':name,'material':model.doc['materials'][mat]['name'],'vertices':[list(v) for face in faces for v in face],
            'scope':'primary entrance canopy silhouette; slope and hidden construction artistic, not measured'})
    # Underside remains at the existing support contact. The left wing retains
    # the lower height and full back-to-front cover above the left thin panel.
    box('primary_canopy_low_left',6.27,3.075,5.00,.72,.11,1.90,concrete)
    # Study64 reduces only upper front thickness. The underside50, supports,
    # fixture mounting, retained back top and low left wing stay unchanged.
    wedge('primary_canopy_main_rise',6.60,9.09,4.05,6.06,3.02,3.29,3.13,3.38,concrete)
    box('primary_canopy_front_fascia',7.845,3.34,6.075,2.57,.09,.03,metal)
    box('primary_canopy_wing_fascia',6.255,3.075,5.97,.75,.11,.04,metal)
    box('primary_canopy_low_left_flashing',5.89,3.075,5.00,.04,.11,1.90,metal)
    for label,x in (('junction',6.595),('right',9.105)):
        wedge('primary_canopy_'+label+'_sloping_edge',x-.015,x+.015,4.05,6.09,3.105,3.355,3.145,3.395,metal)
