"""Render-treatment proposal: pixelate the existing AK GLB, never remodel it.

Low-resolution WebGL raster, no antialiasing, nearest-neighbor presentation.
The original renderer/model bytes remain embedded for offline orbit and zoom.
This is a pixelated 3D render, not a manually redrawn sprite or voxel mesh.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'docs/main/previews'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Review source changed; cannot find unique anchor: ' + old[:90])
    return text.replace(old, new, 1)


def main():
    model = ROOT / 'assets/weapons/ak47_classic.glb'
    original_hash = hashlib.sha256(model.read_bytes()).hexdigest()
    page = (PREVIEW / 'ak47-classic-review.html').read_text(encoding='utf-8')
    page = replace_once(page, 'antialias:true,alpha:false,powerPreference:',
                        'antialias:false,alpha:false,preserveDrawingBuffer:true,powerPreference:')
    page = replace_once(page, 'renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));',
                        'renderer.setPixelRatio(1);')
    page = replace_once(page, "function resize(){const r=viewer.getBoundingClientRect();if(r.width<1||r.height<1)return;renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix()}",
        """let pixelResolution=144;
   function resize(){const r=viewer.getBoundingClientRect();if(r.width<1||r.height<1)return;const size=pixelResolution||Math.round(r.width);renderer.setSize(size,size,false);camera.aspect=1;camera.updateProjectionMatrix();renderer.domElement.style.imageRendering=pixelResolution?'pixelated':'auto';window.__pixelReviewState={resolution:size,mode:pixelResolution?'pixelated':'original',sourceGeometryUnchanged:true};}
   document.querySelector('#pixel-size').addEventListener('change',e=>{pixelResolution=Number(e.target.value);resize()});
   const compare=document.querySelector('#compare');compare.addEventListener('click',()=>{pixelResolution=pixelResolution?0:Number(document.querySelector('#pixel-size').value);compare.setAttribute('aria-pressed',String(!pixelResolution));compare.textContent=pixelResolution?'Ver render original':'Voltar à versão pixelizada';resize()});""")
    # Keep model more legible on the same square without changing its geometry.
    page = replace_once(page, '))*1.48;', '))*1.22;')
    page = replace_once(page, "window.__modelViewerTest={selectModel,setView,errors,renderer,controls,camera,scene};",
                        "window.__modelViewerTest={selectModel,setView,errors,renderer,controls,camera,scene};window.__pixelReview={resize,setResolution(value){pixelResolution=value;resize()},render(){renderer.render(scene,camera)},capture(){renderer.render(scene,camera);return renderer.domElement.toDataURL('image/png')}};")
    page = replace_once(page, '<title>Visualizador interativo de modelos 3D</title>', '<title>AK-47 · render pixelizado</title>')
    page = replace_once(page, '<section class="viewer" id="viewer"',
        '<div class="pixel-toolbar"><label>Pixels <select id="pixel-size"><option value="96">Grandes · 96 px</option><option value="144" selected>Médios · 144 px</option><option value="192">Finos · 192 px</option></select></label><button id="compare" type="button" aria-pressed="false">Ver render original</button></div><section class="viewer" id="viewer"')
    page = replace_once(page,
        '<p class="review-note">Madeira marrom e metal escuro · pouco desgaste · sem marcas. Arraste para girar; use a roda para aproximar. Modelo visual em avaliação, ainda não integrado ao jogo.</p>',
        '<p class="review-note">A mesma AK-47, renderizada em baixa resolução e ampliada sem suavização. Arraste para girar; use a roda para aproximar. Modelo 3D original preservado. Proposta visual, não integrada ao jogo.</p>')
    page = replace_once(page, '</head>', '''<style>
    main{max-width:606px}#model-title{font-size:19px}.viewer{width:582px;max-width:100%;aspect-ratio:1}
    .viewer canvas{image-rendering:pixelated!important;width:100%!important;height:100%!important}
    .pixel-toolbar{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:0 0 10px;font-size:13px}
    .pixel-toolbar select,.pixel-toolbar button{font:inherit;padding:6px 8px;color:var(--foreground,#25302c);background:var(--card,#f6f6f6);border:1px solid var(--border,#aaa);border-radius:4px}
    .pixel-toolbar button{cursor:pointer}.pixel-toolbar label{display:flex;align-items:center;gap:6px}
    </style></head>''')
    # The comparison mode overrides the pixelated rule explicitly.
    page = page.replace("renderer.domElement.style.imageRendering=pixelResolution?'pixelated':'auto';",
                        "renderer.domElement.style.setProperty('image-rendering',pixelResolution?'pixelated':'auto','important');")
    page = page.replace("$('#model-title').textContent=modelData[slug].label;", "$('#model-title').textContent='AK-47 · versão pixelizada';")
    encoded = page.encode('utf-8')
    assert len(encoded) < 512 * 1024
    path = PREVIEW / 'ak47-pixel-review.html'
    path.write_bytes(encoded)
    assert hashlib.sha256(model.read_bytes()).hexdigest() == original_hash
    metadata = {'id':'ak47-pixel-review','source_model':'assets/weapons/ak47_classic.glb',
        'source_sha256':original_hash,'status':'awaiting_visual_approval','runtime_integrated':False,
        'method':'Existing GLB rendered at 144x144, antialias disabled, nearest-neighbor upscale. Optional 96/192 pixel grids and original-render comparison.',
        'geometry_changed':False,'textures_changed':False,'manual_pixel_redraw':False,
        'reference':'User-supplied 3D-to-pixel-art comparison, style only; no image pixels or character content copied.',
        'recipe':'ferramentas/build_ak47_pixel_review.py','preview':'docs/main/previews/ak47-pixel-review.html'}
    (PREVIEW/'ak47-pixel-review.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'preview':str(path),'bytes':len(encoded),'original_preserved':True},ensure_ascii=False))


if __name__ == '__main__':
    main()
