"""Select inherited central window reveal faces, never the exterior wall plane.

The pier side faces extend invisibly behind adjacent solids; keeping those faces
whole preserves the exact old triangulation instead of manufacturing new trim.
"""
def is_primary_return(face):
    if not face or not all(4.1399<=p[2]<=4.5001 for p in face):return False
    x0,x1=min(p[0] for p in face),max(p[0] for p in face)
    y0,y1=min(p[1] for p in face),max(p[1] for p in face)
    zspan=max(p[2] for p in face)-min(p[2] for p in face)
    if zspan<.0029:return False
    for floor in range(1,5):
        base=.55+floor*2.7
        side=(x1-x0<=.0061 and any(abs((x0+x1)/2-edge)<.004 for edge in (6.92,8.08)) and y0>=base-.0001 and y1<=base+2.7001)
        head=(y1-y0<=.0061 and abs((y0+y1)/2-(base+2.16))<.004 and x0>=6.9199 and x1<=8.0801)
        if side or head:return True
    return False
