"""Reference-led facade for the ten-floor revision. Import is side-effect free.
Main glass at +/-12m; four connected glazed corner bays project to +/-13.2m.
Dimensions are artistic proposals. No special grille floor or entrance canopy.
"""
import math


def materials(mats,bpy):
    definitions=[
        ('FacadePier',(.125,.155,.165),.18,.66,1),
        ('FacadeRidge',(.22,.255,.265),.25,.52,1),
        ('FacadeTrim',(.15,.18,.19),.20,.59,1),
        ('FacadeMullion',(.11,.18,.20),.60,.34,1),
        ('FacadeGlass',(.11,.34,.39),.18,.24,.82),
        ('CornerGlass',(.16,.43,.47),.16,.23,.82),
        ('CornerMullion',(.11,.23,.25),.50,.34,1),
        ('CornerFloor',(.63,.65,.62),0,.56,1),
        ('CornerRoof',(.22,.25,.25),0,.84,1),
    ]
    for name,color,metal,rough,alpha in definitions:
        m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,alpha)
        bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1)
        bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal;bs.inputs['Alpha'].default_value=alpha
        if alpha<1:m.surface_render_method='DITHERED';m.use_transparency_overlap=False
        mats[name]=m


def face_box(b,mat,axis,side,u,out,z,width,depth,height):
    """Local facade coordinates: u runs along the wall, out is radial distance."""
    if axis==0:b.box(mat,side*out,u,z,depth,width,height)
    else:b.box(mat,u,side*out,z,width,depth,height)


def extend_floor(b,z):
    """Two disjoint rectangles per corner; no overlapping coplanar floor copies."""
    for sx in (-1,1):
        for sy in (-1,1):
            mat='CornerRoof' if z>1 else 'CornerFloor'
            b.box(mat,sx*12.6,sy*11.1,z-.15,1.2,4.2,.3)
            b.box(mat,sx*10.5,sy*12.6,z-.15,3.0,1.2,.3)


def pier(b,axis,side,u,h,z_offset=0):
    # Recessed web and two projecting edge ribs, not a flat dark stripe.
    face_box(b,'FacadePier',axis,side,u,12.28,z_offset+h/2,.66,.64,h)
    face_box(b,'FacadeRidge',axis,side,u,12.635,z_offset+h/2,.58,.07,h)
    for dx in (-.39,.39):
        face_box(b,'FacadePier',axis,side,u+dx,12.36,z_offset+h/2,.10,.90,h)
        face_box(b,'FacadeRidge',axis,side,u+dx,12.82,z_offset+h/2,.06,.025,h)


def facade(b,h,lobby=False):
    for axis in (0,1):
        for side in (-1,1):
            # Three large recessed window bays, each subdivided with slender mullions.
            for c in (-6,0,6):
                entrance=lobby and axis==1 and side==-1 and c==0
                low=.12 if lobby else .48;high=h-.24
                if not entrance:
                    face_box(b,'FacadeGlass',axis,side,c,12.0,(low+high)/2,5.16,.045,high-low)
                    for du in (-1.72,0,1.72):
                        face_box(b,'FacadeMullion',axis,side,c+du,12.045,(low+high)/2,.055,.11,high-low)
                    for zz in ([2.9] if lobby else [1.43,2.40]):
                        face_box(b,'FacadeMullion',axis,side,c,12.045,zz,5.16,.11,.045)
                # Continuous architectural lintels remain; there is NO grille/vent band.
                for zz,hh,depth,mat in [(h-.16,.25,.40,'FacadeTrim'),(h-.33,.055,.52,'FacadeRidge')]:
                    face_box(b,mat,axis,side,c,12.18,zz,5.20,depth,hh)
                if not lobby:
                    face_box(b,'FacadeTrim',axis,side,c,12.17,.25,5.20,.38,.38)
                    face_box(b,'FacadeRidge',axis,side,c,12.22,.065,5.24,.48,.065)
                    face_box(b,'FacadeRidge',axis,side,c,12.22,.45,5.24,.48,.055)
            for u in (-9,-3,3,9):pier(b,axis,side,u,h)
    # Four genuine L-shaped corner curtain walls, joined to the main body by glazed returns.
    for sx in (-1,1):
        for sy in (-1,1):
            for axis,side,other in [(0,sx,sy),(1,sy,sx)]:
                for j in range(3):
                    u=other*(9.7+j*1.4)
                    face_box(b,'CornerGlass',axis,side,u,13.2,h/2,1.36,.045,h-.12)
                for j in range(4):
                    u=other*(9+j*1.4)
                    face_box(b,'CornerMullion',axis,side,u,13.24,h/2,.045,.09,h)
                count=6 if lobby else 4
                for j in range(count+1):
                    zz=h*j/count
                    face_box(b,'CornerMullion',axis,side,other*11.1,13.24,max(.022,min(h-.022,zz)),4.2,.09,.044)
                # The perpendicular return is only 1.2m long, not an opaque solid corner box.
                if axis==0:
                    b.box('CornerGlass',sx*9,sy*12.6,h/2,.045,1.2,h-.12)
                    b.box('CornerMullion',sx*9,sy*12.6,.04,.09,1.2,.08)
                    b.box('CornerMullion',sx*9,sy*12.6,h-.04,.09,1.2,.08)
                else:
                    b.box('CornerGlass',sx*12.6,sy*9,h/2,1.2,.045,h-.12)
                    b.box('CornerMullion',sx*12.6,sy*9,.04,1.2,.09,.08)
                    b.box('CornerMullion',sx*12.6,sy*9,h-.04,1.2,.09,.08)


def roof_edges(b,z):
    # Main crown sits above the lower caps of the projected glass corners.
    for axis in (0,1):
        for side in (-1,1):
            face_box(b,'FacadePier',axis,side,0,12.15,z+.48,18,.26,.96)
            face_box(b,'FacadeRidge',axis,side,0,12.18,z+.99,18.2,.43,.10)
            for c in (-9,-3,3,9):pier(b,axis,side,c,1.35,z_offset=z)
            for c in (-6,0,6):
                face_box(b,'FacadeTrim',axis,side,c,12.25,z+.20,5.2,.50,.20)
                face_box(b,'FacadeRidge',axis,side,c,12.30,z+.34,5.23,.56,.07)
    for sx in (-1,1):
        for sy in (-1,1):
            for axis,side,other in [(0,sx,sy),(1,sy,sx)]:
                face_box(b,'FacadeTrim',axis,side,other*11.1,13.23,z+.10,4.3,.23,.20)
                face_box(b,'FacadeRidge',axis,side,other*11.1,13.25,z+.235,4.34,.30,.07)
