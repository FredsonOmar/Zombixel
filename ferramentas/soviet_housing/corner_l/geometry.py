"""Local closed-shell geometry for the L-study; no imports with production effects."""
import math
from build_ak47_classic import unit, cross, sub, triangulate


def solid_plan(model,name,plan,low,high,material):
    faces=[]
    for ids in triangulate(plan):
        bottom=[(plan[i][0],low,plan[i][1]) for i in ids]
        top=[(plan[i][0],high,plan[i][1]) for i in reversed(ids)]
        faces.extend((bottom,top))
    for (x0,z0),(x1,z1) in zip(plan,plan[1:]+plan[:1]):
        faces.append([(x1,low,z1),(x0,low,z0),(x0,high,z0),(x1,high,z1)])
    model.mesh(name,faces,material)


def pipe(model,name,a,b,radius,material,segments=12):
    axis=unit(sub(b,a));basis=(0,1,0) if abs(axis[1])<.9 else (1,0,0)
    u=unit(cross(axis,basis));v=cross(axis,u)
    rings=[]
    for center in (a,b):
        rings.append([tuple(center[k]+radius*(u[k]*math.cos(i*math.tau/segments)+v[k]*math.sin(i*math.tau/segments)) for k in range(3)) for i in range(segments)])
    faces=[]
    for i in range(segments):
        j=(i+1)%segments;face=[rings[0][i],rings[0][j],rings[1][j],rings[1][i]]
        normal=cross(sub(face[1],face[0]),sub(face[2],face[0]))
        if sum(x*y for x,y in zip(normal,sub(rings[0][i],a)))<0:face.reverse()
        faces.append(face)
    for ring,target in ((rings[0],tuple(-c for c in axis)),(rings[1],axis)):
        face=ring[:]
        if sum(x*y for x,y in zip(cross(sub(face[1],face[0]),sub(face[2],face[0])),target))<0:face.reverse()
        faces.append(face)
    model.mesh(name,faces,material)


def dish(model,box,name,x,y,z,material,metal):
    # Shallow concave dish, reverse shell and rim; y is supporting deck elevation.
    axis=unit((.15,.40,.90));u=unit(cross((0,1,0),axis));v=cross(axis,u)
    center=(x,y+.90,z);radius=.42;count=24
    rings=[]
    for r in (radius/3,radius*2/3,radius):
        rings.append([tuple(center[k]+r*(u[k]*math.cos(i*math.tau/count)+v[k]*math.sin(i*math.tau/count))+axis[k]*.13*(r/radius)**2 for k in range(3)) for i in range(count)])
    front=[[center,rings[0][i],rings[0][(i+1)%count]] for i in range(count)]
    for inner,outer in zip(rings,rings[1:]):
        for i in range(count):
            j=(i+1)%count;front.append([inner[i],outer[i],outer[j],inner[j]])
    faces=front+[[tuple(p[k]-axis[k]*.018 for k in range(3)) for p in reversed(f)] for f in front]
    rim=rings[-1]
    for i in range(count):
        j=(i+1)%count
        faces.append([rim[i],tuple(rim[i][k]-axis[k]*.018 for k in range(3)),tuple(rim[j][k]-axis[k]*.018 for k in range(3)),rim[j]])
    model.mesh(name,faces,material)
    box(name+'_base',x,y+.07,z,.5,.14,.5,metal)
    pipe(model,name+'_post',(x,y+.1,z),(x,y+.88,z),.035,metal)
    feed=tuple(center[k]+axis[k]*.4 for k in range(3))
    start=tuple(center[k]-v[k]*.31 for k in range(3))
    pipe(model,name+'_arm',start,feed,.012,metal,8)
    box(name+'_feed',*feed,.07,.065,.08,metal)
