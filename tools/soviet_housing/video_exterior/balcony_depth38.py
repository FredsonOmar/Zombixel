"""One stack's anchored projection-depth trial, not a measured reconstruction.

Do not translate the backing into the wall: shorten only existing projections.
Keep previous color pixels, front-width/height, back plane and support contacts.
"""
def front_depth(back,previous):
    if previous<=back:raise ValueError('Balcony front must project past back')
    return back+(previous-back)*.6

def low_paint_uv(p,n):
    # The unchanged36albedo now follows the same shorter front panel.
    return ((p[0]-12.33)/2.34 if abs(n[2])>.45 and p[2]>5.219 else .92,(4.25-p[1])/.66)
