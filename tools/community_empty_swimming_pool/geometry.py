"""Original free-standing pool shell; authored metres, Z up."""
def pieces():
    raw = [
      ('floor','interior',(-4.5,-2.5,0),(4.5,2.5,.2)),
      ('wall_south','interior',(-4.5,-2.5,.2),(4.5,-2.2,1.2)),
      ('wall_north','interior',(-4.5,2.2,.2),(4.5,2.5,1.2)),
      ('wall_west','interior',(-4.5,-2.2,.2),(-4.0,2.2,1.2)),
      ('wall_east','interior',(4.2,-2.2,.2),(4.5,2.2,1.2)),
      ('coping_south','coping',(-4.5,-2.5,1.2),(4.5,-2.0,1.4)),
      ('coping_north','coping',(-4.5,2.0,1.2),(4.5,2.5,1.4)),
      ('coping_west','coping',(-4.5,-2.0,1.2),(-4.0,2.0,1.4)),
      ('coping_east','coping',(4.0,-2.0,1.2),(4.5,2.0,1.4)),
      ('step_high','interior',(-4.0,-1.6,.2),(-3.4,1.6,1.05)),
      ('step_middle','interior',(-3.4,-1.6,.2),(-2.6,1.6,.77)),
      ('step_low','interior',(-2.6,-1.6,.2),(-1.8,1.6,.49)),
    ]
    return [{'name':n,'material':m,'min':list(lo),'max':list(hi)} for n,m,lo,hi in raw]

def box_mesh(box):
    x,y,z=box['min']; X,Y,Z=box['max']
    return ([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)])
