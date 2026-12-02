"""Independent tangent/bitangent check against actual exported triangle UVs.
This inspects attributes; it never changes or repairs an asset.
"""
import math


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def length(a):
    return math.sqrt(dot(a,a))


def triangle_basis(points,uvs,normals,tangents):
    e1,e2=sub(points[1],points[0]),sub(points[2],points[0])
    d1,d2=sub(uvs[1],uvs[0]),sub(uvs[2],uvs[0])
    det=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(det)<1e-16:
        return {'uv_degenerate':True,'bad_corners':3,'checked_corners':0,'min_tangent_alignment':None,'min_signed_bitangent_alignment':None}
    t=tuple((e1[i]*d2[1]-e2[i]*d1[1])/det for i in range(3))
    b=tuple((e2[i]*d1[0]-e1[i]*d2[0])/det for i in range(3))
    bad=0
    min_t=min_b=1.0
    for n,tangent in zip(normals,tangents):
        projected=tuple(t[i]-n[i]*dot(n,t) for i in range(3))
        denominator=length(projected)*length(tangent[:3])
        denominator_b=length(b)*length(cross(n,tangent[:3]))
        if denominator<1e-20 or denominator_b<1e-20:
            bad+=1
            continue
        align=dot(projected,tangent[:3])/denominator
        handed=dot(cross(n,tangent[:3]),b)*tangent[3]/denominator_b
        min_t,min_b=min(min_t,align),min(min_b,handed)
        # B need not be orthogonal to T for a skew UV projection; its SIGN must
        # match W. Requiring a magnitude near 1 would reject valid skew UVs.
        if align<.98 or handed<=1e-6:
            bad+=1
    return {'uv_degenerate':False,'bad_corners':bad,'checked_corners':3,'min_tangent_alignment':min_t,'min_signed_bitangent_alignment':min_b}


def audit_tangent_basis(audit):
    totals={'triangles':0,'checked_corners':0,'bad_corners':0,'uv_degenerate_triangles':0,'attribute_errors':[],'min_tangent_alignment':1.0,'min_signed_bitangent_alignment':1.0}
    for mesh in audit.doc.get('meshes',[]):
        for prim in mesh.get('primitives',[]):
            try:
                if prim.get('mode',4)!=4:
                    raise ValueError('Only explicit triangle primitives are accepted for this batch')
                attrs=prim['attributes']
                pos=audit.accessor(attrs['POSITION'])[1]
                uv=audit.accessor(attrs['TEXCOORD_0'])[1]
                ns=audit.accessor(attrs['NORMAL'])[1]
                ts=audit.accessor(attrs['TANGENT'])[1]
                indices=[v[0] for v in audit.accessor(prim['indices'])[1]] if 'indices' in prim else list(range(len(pos)))
                if len(indices)%3 or not len(pos)==len(uv)==len(ns)==len(ts):
                    raise ValueError('Attribute or triangle count mismatch')
                for i in range(0,len(indices),3):
                    ids=indices[i:i+3]
                    r=triangle_basis([pos[j] for j in ids],[uv[j] for j in ids],[ns[j] for j in ids],[ts[j] for j in ids])
                    totals['triangles']+=1
                    totals['checked_corners']+=r['checked_corners']
                    totals['bad_corners']+=r['bad_corners']
                    totals['uv_degenerate_triangles']+=int(r['uv_degenerate'])
                    for key in ['min_tangent_alignment','min_signed_bitangent_alignment']:
                        if r[key] is not None:
                            totals[key]=min(totals[key],r[key])
            except (KeyError,IndexError,TypeError,ValueError) as exc:
                totals['attribute_errors'].append(mesh.get('name','unnamed')+': '+str(exc))
    totals['passed']=bool(totals['triangles']) and not (totals['bad_corners'] or totals['uv_degenerate_triangles'] or totals['attribute_errors'])
    return totals
