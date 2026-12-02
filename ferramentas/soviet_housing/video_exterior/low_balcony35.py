"""One reference-visible lower balcony: low panel plus guard, no enclosure.

Hidden opposite side/guard count are explicit authorial approximations. This
cosmetic exterior is not a structural safety or playable-interior claim.
"""
def attach(b,x,y,front,back,width,panel,steel):
    depth=front-back
    b('low_open_front_panel',x,y+.67,front,width,.66,.08,panel)
    for side in (-1,1):
        b('low_open_side_panel',x+side*(width/2-.04),y+.67,(front+back)/2,.08,.66,depth,panel)
    # Lower panel top is y+1.00. The modest upper guard ends at y+1.40.
    b('low_open_front_handrail',x,y+1.40,front,width+.08,.045,.055,steel)
    for j in range(11):
        b('low_open_front_baluster',x-width*.45+j*width*.09,y+1.20,front,.022,.40,.025,steel)
    for side in (-1,1):
        b('low_open_corner_post',x+side*width/2,y+1.19,front,.045,.44,.055,steel)
        b('low_open_side_handrail',x+side*width/2,y+1.40,(front+back)/2,.045,.045,depth,steel)
        for fraction in (.12,.37,.62,.87):
            b('low_open_side_baluster',x+side*width/2,y+1.20,back+depth*fraction,.022,.40,.025,steel)
