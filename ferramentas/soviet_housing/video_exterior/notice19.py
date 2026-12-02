"""Primary entrance notice assembly: approximate visible plate arrangement.
No readable text, recreated symbols, hardware identity or concealed installation.
Uses existing materials; X/depth placement retained from18, only heights/layout.
"""
def attach(b,x,notice,paper,steel,dark,frame):
    b('primary_notice_housing',x-1.53,1.98,4.62,.40,1.12,.25,notice)
    b('primary_notice_lower_blank',x-1.53,1.96,4.752,.29,.32,.014,paper)
    b('primary_notice_upper_blank',x-1.58,2.36,4.752,.17,.12,.014,paper)
    b('primary_notice_upper_inset',x-1.58,2.36,4.764,.10,.055,.009,dark)
    b('primary_notice_mid_blank',x-1.57,2.17,4.752,.14,.095,.014,paper)
    # The existing control assembly moves as one unit, no invented extra keys.
    b('primary_intercom_backplate',x-1.53,1.50,4.762,.25,.29,.025,steel)
    b('primary_intercom_face',x-1.53,1.50,4.781,.20,.24,.014,dark)
    for j in range(4):b('primary_intercom_button',x-1.48,1.43+j*.045,4.795,.028,.023,.014,frame)
    for j in range(3):b('primary_intercom_speaker_slot',x-1.58,1.56-j*.025,4.795,.06,.008,.014,frame)
