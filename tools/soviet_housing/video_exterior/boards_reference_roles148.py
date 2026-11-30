"""Corrected reference-role comparison; unchanged144 and148, not new geometry."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment148/reference-role-correction';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());roles=json.loads(Path(c['roles']).read_text());assert roles['primary_appearance']['path']==c['primary'];assert roles['supplementary_profile']['path']==c['support_only'];assert sha(c['primary'])==roles['primary_appearance']['sha256'];assert sha(c['support_only'])==roles['supplementary_profile']['sha256'];before=json.loads(Path(c['baseline_capture']).read_text());after=json.loads((OUT/'capture-front148/manifest.json').read_text());assert before['scene']==after['scene']
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop,refcrop in [('comparacao-alvo-original.jpg',None,None),('alvo-original-detalhe.jpg',(200,200,600,600),(650,300,1150,700))]:
        boards.append(make(name,(1200,700),[('134: referência principal',Path(c['primary']),refcrop),('144: base preservada',Path(before['render']),crop),('148: ensaio anterior',Path(after['render']),crop)],['Modelos existentes, sem alteração de geometria neste passo; mesma câmera e luz nos renders.','Foto: outra luz/escala.144a148tem mudanças compostas; não é um teste de um parâmetro.'],560))
    with (OUT/'boards.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'role_registry':c['roles'],'role_registry_sha256':sha(c['roles']),'only_primary134_used_as_appearance_target':True,'supplementary_profile_image_not_used_as_main_target':True,'same_scene_for_captured_models':True,'overview_whole_model_perimeters':True,'no_new_geometry_or_material':True,'compound144_to148_comparison_not_single_parameter_AB':True,'appearance_approved':False},f,ensure_ascii=False,indent=2)
    print('CORRECTED_PRIMARY_REFERENCE_BOARDS_OK')


if __name__=='__main__':main()
