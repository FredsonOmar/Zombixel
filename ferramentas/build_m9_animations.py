"""Cosmetic node animations from observed video; never a functional simulation.

Preserves the static pistol and AK sources. Appends glTF clips to a derivative,
plus a reusable ejected case. All timings/distances are game-animation choices.
"""
from __future__ import annotations

import base64
import copy
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import struct

from build_ak47_classic import GLB, profile, tube
from m9_visual_refinements import compact_model, refine_front, refine_rear
from m9_detail_seating import seat_exterior_details

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'assets/weapons'
OUT=ROOT/'output/m9-animation'
PREVIEW=ROOT/'docs/main/previews'
DURATIONS={'idle':2.4,'fire':1.35,'last_shot':1.35,'reload':3.2,'rack':1.25,'slide_release':.8,'inspect':2.8,'casing_eject':1.35}
ARMED_HAMMER_ANGLE=-1.15


def read_model(path):
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    model=GLB(); model.doc=json.loads(raw[20:20+size])
    offset=20+size; size,kind=struct.unpack_from('<II',raw,offset)
    assert kind==0x004E4942
    model.data=bytearray(raw[offset+8:offset+8+size])
    model.triangles=sum(model.doc['accessors'][p['indices']]['count']//3 for m in model.doc['meshes'] for p in m['primitives'])
    return model


def node(model,name,**fields):
    i=len(model.doc['nodes']); model.doc['nodes'].append({'name':name,**fields}); return i


def reparent(model,index,parent):
    for n in model.doc['nodes']:
        if index in n.get('children',[]):n['children'].remove(index)
    model.doc['nodes'][parent].setdefault('children',[]).append(index)


def pivot(model,name,children,parent,position):
    i=node(model,name,translation=list(position),children=[])
    model.doc['nodes'][parent].setdefault('children',[]).append(i)
    for child in children:
        reparent(model,child,i)
        model.doc['nodes'][child]['translation']=[-p for p in position]
    return i


def quat(axis,angle):
    h=angle/2
    if isinstance(axis,tuple):
        length=math.sqrt(sum(v*v for v in axis))
        return [math.sin(h)*v/length for v in axis]+[math.cos(h)]
    return [math.sin(h) if k==axis else 0 for k in range(3)]+[math.cos(h)]


def case_geometry(model,parent,brass,dark,projectile=None):
    # Arbitrary game scale, deliberately not dimensions of a real cartridge.
    tube(model,'Case_shell',(-.023,0,0),(.020,0,0),.012,brass,20,inner=.009,parent=parent)
    tube(model,'Case_base',(-.025,0,0),(-.020,0,0),.0132,brass,20,parent=parent)
    tube(model,'Case_mouth_shadow',(.016,0,0),(.017,0,0),.009,dark,20,parent=parent)
    if projectile is not None:
        # Rounded visible tip, cosmetic whole round for the reload display only.
        faces=[]; rings=[]
        for x,r in ((.017,.010),(.028,.010),(.037,.007),(.042,.001)):
            rings.append([(x,math.cos(i*math.tau/20)*r,math.sin(i*math.tau/20)*r) for i in range(20)])
        for a,b in zip(rings,rings[1:]):
            for i in range(20):
                j=(i+1)%20; faces.append([a[i],a[j],b[j],b[i]])
        faces.extend([rings[0][::-1],rings[-1]])
        model.mesh('Copper_visual_tip',faces,projectile,parent)


def track(model,animation,index,path,times,outputs,interpolation='LINEAR'):
    dimensions=4 if path=='rotation' else 3
    # Godot decomposes glTF transforms during import. Exact zero scale creates
    # singular bases and real quaternion errors; subpixel nonzero parking does not.
    if path=='scale':
        outputs=[[max(v,1e-5) for v in row] for row in outputs]
    sampler=len(animation['samplers'])
    time_accessor=model.accessor(times,'SCALAR',1,target=None)
    model.doc['accessors'][time_accessor].update({'min':[min(times)],'max':[max(times)]})
    output=model.accessor(outputs,'VEC4' if dimensions==4 else 'VEC3',dimensions,target=None)
    animation['samplers'].append({'input':time_accessor,'output':output,'interpolation':interpolation})
    animation['channels'].append({'sampler':sampler,'target':{'node':index,'path':path}})


def preview_copy(model):
    # Only the inline derivative is quantized to keep the real host byte cap.
    # Omit unused UVs on plain materials; preserve the textured grip UVs.
    # No topology, index, animation, source GLB, or material changes.
    m=copy.deepcopy(model)
    precision={}
    for mesh in m.doc['meshes']:
        for p in mesh['primitives']:
            material=m.doc['materials'][p['material']]
            if not any('Texture' in key for key in material.get('pbrMetallicRoughness',{})) and not any('Texture' in key for key in material):
                p['attributes'].pop('TEXCOORD_0',None)
            for key,index in p['attributes'].items():
                precision[index]={'POSITION':4,'NORMAL':2,'TEXCOORD_0':3}[key]
    for index,digits in precision.items():
        a=m.doc['accessors'][index]; v=m.doc['bufferViews'][a['bufferView']]
        count=a['count']*{'VEC2':2,'VEC3':3}[a['type']]
        offset=v.get('byteOffset',0)+a.get('byteOffset',0)
        vals=struct.unpack_from('<'+'f'*count,m.data,offset)
        struct.pack_into('<'+'f'*count,m.data,offset,*[round(x,digits) for x in vals])
    compact_model(m)
    return m


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    source=DEST/'m9_reference.glb'; before=hashlib.sha256(source.read_bytes()).hexdigest()
    model=read_model(source)
    nodes=model.doc['nodes']; ids={n['name']:i for i,n in enumerate(nodes)}
    motion=node(model,'WeaponMotion',children=[0]); nodes[0]['name']='M9_Animated_VisualOnly'
    model.doc['scenes'][0]['nodes']=[motion]
    # Sights and slide-mounted exterior controls must travel with the slide.
    reparent(model,ids['SightsModule'],ids['SlideModule'])
    for name,i in list(ids.items()):
        if name.startswith(('Safety_pivot_','Safety_paddle_','Red_safety_dot_','Rear_slide_pin_')):
            reparent(model,i,ids['SlideModule'])
    trigger=pivot(model,'TriggerPivot',[ids['Curved_visual_trigger']],ids['ControlsModule'],(.060,.105,0))
    refine_front(model,ids)
    moving_hammer=refine_rear(model,ids)
    seat_exterior_details(model)
    hammer=pivot(model,'HammerPivot',moving_hammer,ids['ControlsModule'],(.405,.205,0))
    nodes[hammer]['rotation']=quat(2,ARMED_HAMMER_ANGLE)
    brass=model.material('Ejected_case_brass',(.62,.39,.115),.72,.30)
    dark=model.material('Case_dark_mouth',(.019,.014,.008),.10,.65)
    copper=model.material('Display_round_copper_tip',(.48,.22,.095),.62,.36)
    mag_material=model.material('Magazine_satin_dark_steel',(.075,.087,.095),.68,.39)
    magazine=ids['MagazineModule']
    # Fit the existing grip envelope rather than letting the front edge emerge
    # through it. The complete magazine follows one straight model-space axis.
    def magazine_x(y):
        return .363-.255*(y+.333)
    profile(model,'Magazine_body',[(magazine_x(-.346)-.0625,-.346),(magazine_x(-.346)+.0625,-.346),(magazine_x(.108)+.0625,.108),(magazine_x(.108)-.0625,.108)],.055,mag_material,.003,parent=magazine)
    profile(model,'Magazine_top_visual',[(magazine_x(.105)-.057,.105),(magazine_x(.105)+.057,.105),(magazine_x(.131)+.057,.131),(magazine_x(.131)-.057,.131)],.051,mag_material,.002,parent=magazine)
    casing=node(model,'EjectedCasing',scale=[1e-5]*3,translation=[.12,.28,.06],children=[])
    model.doc['scenes'][0]['nodes'].append(casing)
    case_geometry(model,casing,brass,dark)
    round_node=node(model,'DisplayCartridge',scale=[1e-5]*3,translation=[.14,.21,0],children=[])
    nodes[0]['children'].append(round_node)
    case_geometry(model,round_node,brass,dark,copper)
    # Reusable independent shell model for later game integration.
    standalone=GLB(); standalone.doc['nodes'][0]['name']='CosmeticEjectedCase'
    b=standalone.material('Brass',(.62,.39,.115),.72,.30)
    d=standalone.material('Dark_mouth',(.019,.014,.008),.10,.65)
    case_geometry(standalone,0,b,d)
    standalone.save(DEST/'m9_casing.glb')

    model.doc['animations']=[]
    baseline={
        (motion,'translation'):[0,0,0],(motion,'rotation'):[0,0,0,1],
        (ids['SlideModule'],'translation'):[0,0,0],
        (trigger,'rotation'):[0,0,0,1],(hammer,'rotation'):quat(2,ARMED_HAMMER_ANGLE),
        (magazine,'translation'):[0,0,0],(magazine,'rotation'):[0,0,0,1],
        (casing,'translation'):[.12,.28,.06],(casing,'rotation'):[0,0,0,1],(casing,'scale'):[0,0,0],
        (round_node,'translation'):[.14,.21,0],(round_node,'scale'):[0,0,0],
    }
    for name,duration in DURATIONS.items():
        animation={'name':name,'samplers':[],'channels':[],'extras':{'cosmetic_only':True,'loop':name=='idle'}}
        curves={}
        def curve(n,path,t,v,interpolation='LINEAR'):
            curves[n,path]=(t,v,interpolation)
        if name=='idle':
            curve(motion,'translation',[0,.6,1.2,1.8,2.4],[[0,0,0],[0,.003,0],[0,0,0],[0,-.003,0],[0,0,0]])
        if name in ('fire','last_shot','casing_eject'):
            if name!='casing_eject':
                curve(motion,'rotation',[0,.035,.075,.17,.30,duration],[quat(2,a) for a in (0,-.01,-.105,-.045,0,0)])
                curve(motion,'translation',[0,.035,.075,.17,.30,duration],[[0,0,0],[.006,0,0],[.027,.008,0],[.010,.004,0],[0,0,0],[0,0,0]])
                held=name=='last_shot'
                # Separate the cosmetic motions on native 30 Hz sample
                # boundaries too: resampling must not blend a descending
                # hammer through an already-retracted rear panel.
                curve(ids['SlideModule'],'translation',[0,2/30,3/30,4/30,.20,duration],[[0,0,0],[0,0,0],[.085,0,0],[.085 if held else .045,0,0],[.085 if held else 0,0,0],[.085 if held else 0,0,0]])
                curve(trigger,'rotation',[0,.025,.06,.20,.30,duration],[quat(2,a) for a in (0,.19,.23,.23,0,0)])
                curve(hammer,'rotation',[0,1/30,2/30,.12,duration],[quat(2,a) for a in (ARMED_HAMMER_ANGLE,0,ARMED_HAMMER_ANGLE,ARMED_HAMMER_ANGLE,ARMED_HAMMER_ANGLE)])
            t=[0,.054,.055,.13,.25,.44,.68,.90,1.12,1.30,duration]
            p=[[.12,.28,.06],[.12,.28,.06],[.12,.28,.06],[.145,.39,.17],[.19,.46,.34],[.27,.37,.56],[.34,-.05,.75],[.37,-.31,.83],[.40,-.29,.88],[.42,-.34,.91],[.12,.28,.06]]
            curve(casing,'translation',t,p)
            curve(casing,'rotation',t,[quat((.4,.8,.6),a) for a in (0,0,0,.8,2.1,3.8,5.6,6.7,7.4,7.7,0)])
            curve(casing,'scale',[0,.054,.055,1.29,1.30,duration],[[0,0,0],[0,0,0],[1,1,1],[1,1,1],[0,0,0],[0,0,0]],'STEP')
        if name=='reload':
            curve(motion,'rotation',[0,.22,.6,1.6,2.35,2.85,3.2],[quat(2,a) for a in (0,-.38,-.46,-.46,-.35,-.13,0)])
            curve(motion,'translation',[0,.30,2.45,3.2],[[0,0,0],[.015,.035,0],[.015,.035,0],[0,0,0]])
            distances=[0,0,.30,.64,.64,.44,.035,0,0]
            curve(magazine,'translation',[0,.30,.65,1.0,1.2,1.45,1.85,2.05,3.2],[[.255*d,-d,0] for d in distances])
            curve(ids['SlideModule'],'translation',[0,2.05,2.30,2.44,2.60,3.2],[[0,0,0],[0,0,0],[.085,0,0],[.085,0,0],[0,0,0],[0,0,0]])
            curve(round_node,'translation',[0,2.28,2.40,2.52,3.2],[[.14,.21,0],[.14,.21,0],[.12,.27,0],[.055,.289,0],[.14,.21,0]])
            curve(round_node,'scale',[0,2.28,2.29,2.51,2.52,3.2],[[0,0,0],[0,0,0],[1,1,1],[1,1,1],[0,0,0],[0,0,0]],'STEP')
        if name=='rack':
            curve(ids['SlideModule'],'translation',[0,.2,.46,.64,.76,1.25],[[0,0,0],[0,0,0],[.085,0,0],[.085,0,0],[0,0,0],[0,0,0]])
            curve(hammer,'rotation',[0,.04,.18,.46,.76,1.25],[quat(2,a) for a in (0,0,ARMED_HAMMER_ANGLE,ARMED_HAMMER_ANGLE,ARMED_HAMMER_ANGLE,ARMED_HAMMER_ANGLE)])
        if name=='slide_release':
            curve(ids['SlideModule'],'translation',[0,.16,.26,.8],[[.085,0,0],[.085,0,0],[0,0,0],[0,0,0]])
        if name=='inspect':
            curve(motion,'rotation',[0,.55,1.15,1.7,2.25,2.8],[quat(1,a) for a in (0,-.6,-1.2,.45,.8,0)])
            curve(motion,'translation',[0,.65,1.75,2.8],[[0,0,0],[0,.035,0],[0,.035,0],[0,0,0]])
        # Every clip resets all relevant channels, preventing state leakage on
        # reload/fire/restart and permitting native AnimationPlayer playback.
        for (n,path),default in baseline.items():
            t,v,interp=curves.get((n,path),([0,duration],[default,default],'LINEAR'))
            track(model,animation,n,path,t,v,interp)
        model.doc['animations'].append(animation)
    compact_model(model)
    payload=model.save(DEST/'m9_animated.glb')
    preview=preview_copy(model).save(OUT/'m9-animation-preview.glb')
    manifest={'id':'m9-animated','status':'awaiting_visual_approval','runtime_integrated':False,'base_sha256':before,
              'sha256':hashlib.sha256(payload).hexdigest(),'recipe':'ferramentas/build_m9_animations.py',
              'reference':'User supplied Video Project 7.mp4, 23.3s, 1920x1080, 30fps; inspected extracted frames',
              'revision':11,'rear_visual_reference':'image_bd6823.png and closeup image_8d9b2c.png; weapon only, no hand or environment',
              'rigid_screw_correction':'image_153fde.png: rigid circular planar screw heads, shallow full-width recessed slots and round rims; conform only bedding underside; upper assembly seated inside broad grip panel; native keys preserved',
              'low_profile_controls_correction':'image_8185bf.png: replace warped magazine-release stalk by low cap wholly on flat frame; reduce upper grip screw/recess relief; preserve all native keys',
              'detail_seating_correction':'image_9440f4.png: source-triangle seating of grip screws, slots and adjacent surface controls; upper screw footprint moved inside its grip panel; native keys preserved',
              'rear_penetration_correction':'image_2c0857.png and image_d00457.png: replace intersecting solid rear core with exterior cheeks, notch the rear plate, and separate hammer descent from slide travel; cosmetic surfaces only',
              'front_gap_correction':'image_3e933b.png: integrated low front side skirts replace elliptical belly; thin seam above fixed frame, no added filler mesh or animation changes',
              'hammer_visibility_correction':'image_592d42.png: user confirmed the serrated hammer, not the complete slide; lowered armed pose avoids total slide occlusion in reference side views',
              'front_visual_reference':'User correction image_ee4844.png; existing front/top photographs in output/m9-reference/references; exterior geometry only',
              'refinements':['Solid ribbed thumb pad and seated hammer','Crowned rear roof, sloped rear panel and round inset','Magazine fit, connected base and axial reload path','Slide release clip and persistent armed hammer pose','Rounded front hood with seated narrow sight','Broader continuous barrel and shallow dark mouth without silver plug'],
              'source_preserved':True,'clips':[{'name':n,'duration':d} for n,d in DURATIONS.items()],
              'meshes':len(model.doc['meshes']),'triangles':model.triangles,
              'interpretation':'Timings/offsets are cosmetic animation choices. Case trajectory/spin and visible round are authored approximations, not recovered mechanics.',
              'not_in_scope':['Hands/character animation','Gameplay integration','Functional internal mechanisms','Audio','Pixel-art treatment']}
    (DEST/'m9_animated.asset.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    assert hashlib.sha256(source.read_bytes()).hexdigest()==before
    build_viewer(preview)
    print(json.dumps({**manifest,'source_bytes':len(payload),'preview_glb_bytes':len(preview)},ensure_ascii=False))


def build_viewer(payload):
    page=(PREVIEW/'m9-reference-review.html').read_text(encoding='utf-8')
    data={'m9-animated':{'label':'Pistola · animações','description':'Estudo cosmético do vídeo · não integrado ao gameplay','gzip':base64.b64encode(gzip.compress(payload,mtime=0)).decode()}}
    page,count=re.subn(r'(<script id="viewer-models" type="application/json">).*?(</script>)',lambda m:m[1]+json.dumps(data,ensure_ascii=False,separators=(',',':'))+m[2],page,count=1,flags=re.S)
    assert count==1
    # Leave room for magazine removal and the casing's full visible flight.
    # The static viewer's floor otherwise occludes the descending magazine.
    page=page.replace('ground.receiveShadow=true;scene.add(ground);','ground.receiveShadow=true;ground.visible=false;scene.add(ground);')
    page=page.replace('))*1.24;', '))*1.60;')
    page=page.replace('targetY=height*.48','targetY=height*.15')
    page=page.replace("const loader=new GLTFLoader();let current=null", "let mixer=null,clips=[],action=null,selected='idle',playing=true,speed=1,lastTime=performance.now();const loader=new GLTFLoader();let current=null")
    page=page.replace('current=gltf.scene;currentSlug=slug;', 'current=gltf.scene;currentSlug=slug;clips=gltf.animations;mixer=new THREE.AnimationMixer(current);')
    # Hidden casing/round geometry must not inflate rest-pose framing.
    page=page.replace('new THREE.Box3().setFromObject(current)', 'new THREE.Box3().setFromObject(current.getObjectByName("M9_Animated_VisualOnly"))')
    page=page.replace('scene.add(current);', 'scene.add(current);')
    page=page.replace("setView('three-quarter');status.hidden=true;", "setView('three-quarter');status.hidden=true;playClip('idle');")
    page=page.replace('requestAnimationFrame(animate);controls.update();renderer.render(scene,camera)', '''requestAnimationFrame(animate);const now=performance.now(),dt=Math.min((now-lastTime)/1000,.05);lastTime=now;if(mixer&&playing)mixer.update(dt*speed);if(action){$('#timeline').value=String(action.time);$('#clock').textContent=action.time.toFixed(2)+' / '+action.getClip().duration.toFixed(2)+' s'}controls.update();renderer.render(scene,camera)''')
    controls='''<div class="motion-controls">
    <div class="clip-buttons"><button data-clip="fire">Disparar</button><button data-clip="last_shot">Último disparo</button><button data-clip="reload">Recarregar</button><button data-clip="rack">Puxar ferrolho</button><button data-clip="slide_release">Soltar ferrolho</button><button data-clip="casing_eject">Estojo</button><button data-clip="inspect">Inspecionar</button><button data-clip="idle">Repouso</button></div>
    <div class="playback"><button id="pause-motion">Pausar</button><button id="restart-motion">Reiniciar</button><label>Velocidade <select id="motion-speed"><option value="1">1×</option><option value="0.25">0,25×</option><option value="0.1">0,1×</option></select></label><label><input type="checkbox" id="repeat-motion"> Repetir</label></div>
    <label class="scrub">Quadro <input id="timeline" type="range" min="0" max="2.4" step="0.001" value="0"><output id="clock">0 s</output></label><p class="motion-note">Arraste para girar · roda para zoom · câmera lenta e barra de tempo para conferir o estojo. Sem mãos ou gameplay.</p></div>'''
    page=page.replace('</section>', '</section>'+controls,1)
    setup='''
    function playClip(name){
      if(!mixer)return;const clip=clips.find(c=>c.name===name);if(!clip)throw Error('Missing clip '+name);
      mixer.stopAllAction();selected=name;action=mixer.clipAction(clip);action.reset();action.clampWhenFinished=true;
      action.setLoop(name==='idle'||$('#repeat-motion').checked?THREE.LoopRepeat:THREE.LoopOnce,Infinity);action.play();mixer.update(0);playing=true;
      $('#timeline').max=String(clip.duration);$('#timeline').value='0';$('#pause-motion').textContent='Pausar';
      document.querySelectorAll('[data-clip]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.clip===name)));
    }
    function seek(t){if(!action)return;action.paused=false;action.enabled=true;action.time=Math.min(Math.max(t,0),action.getClip().duration);mixer.update(0);playing=false;$('#pause-motion').textContent='Continuar';renderer.render(scene,camera)}
    document.querySelector('.clip-buttons').addEventListener('click',e=>{const b=e.target.closest('[data-clip]');if(b)playClip(b.dataset.clip)});
    $('#pause-motion').onclick=()=>{playing=!playing;$('#pause-motion').textContent=playing?'Pausar':'Continuar'};
    $('#restart-motion').onclick=()=>playClip(selected);
    $('#motion-speed').onchange=e=>speed=Number(e.target.value);
    $('#repeat-motion').onchange=()=>{if(action)action.setLoop(selected==='idle'||$('#repeat-motion').checked?THREE.LoopRepeat:THREE.LoopOnce,Infinity)};
    $('#timeline').oninput=e=>seek(Number(e.target.value));
    window.__weaponAnimation={play:playClip,seek,pause:()=>{playing=false},resume:()=>{playing=true},setSpeed:v=>{speed=v},get clips(){return clips.map(c=>({name:c.name,duration:c.duration}))},get state(){return {clip:selected,time:action?.time,playing,speed}},getNode:name=>current.getObjectByName(name)};
    '''
    page=page.replace('   await selectModel(Object.keys(modelData)[0]);',setup+'\n   await selectModel(Object.keys(modelData)[0]);')
    page=page.replace('</head>','''<style>.motion-controls{width:min(600px,100%);font-size:12px;color:var(--foreground,#303743)}.clip-buttons,.playback{display:flex;flex-wrap:wrap;gap:6px;margin:9px 0}.motion-controls button,.motion-controls select{font:inherit;color:inherit;background:var(--card,#f0f3f6);border:1px solid var(--border,#bbc2cb);border-radius:5px;padding:7px 10px}.motion-controls button[aria-pressed=true]{border-color:var(--accent,#537faf);box-shadow:inset 0 0 0 1px var(--accent,#537faf)}.playback label{display:flex;align-items:center;gap:5px}.scrub{display:flex;align-items:center;gap:7px}.scrub input{flex:1;min-width:40px}.motion-note{font-size:11px;color:var(--muted-foreground,#65707c);margin:7px 0}.views{display:none!important}[hidden]{display:none!important}</style></head>''')
    encoded=page.encode('utf-8')
    assert len(encoded)<512*1024,('animated preview exceeds host cap',len(encoded))
    (PREVIEW/'m9-animation-review.html').write_bytes(encoded)
    print(json.dumps({'animation_preview_bytes':len(encoded)}))


if __name__=='__main__':
    build()
