"""Local artistic canopy/support fit50, not measured structural reconstruction."""

def lift(z):
    return .27*(z-4.05)/2.01


def support_vertex(point,rail=False):
    x,y,z=point
    return (x,y+lift(z) if rail else y*(1+lift(z)/3.02),z)


def support_old_vertex(point):
    x,y,z=point
    return (x,y/(1+lift(z)/3.02),z)
