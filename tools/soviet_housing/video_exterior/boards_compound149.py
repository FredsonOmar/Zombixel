"""149 primary134 comparisons; source144 and matched low-grain control kept distinct."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment149';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());prior=json.loads(Path(c['source_capture']).read_text());rows={case:json.loads((OUT/('capture-'+case)/'manifest.json').read_text()) for case in ('control_lowgrain149','candidate149')};assert sha(c['primary_reference'])==c['primary_reference_sha256']
    for row in [prior]+list(rows.values()):assert row['scene']==prior['scene'] and sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;ref=Path(c['primary_reference']);boards=[]
    boards.append(make('comparacao-corpos149.jpg',(1600,700),[('134: alvo principal',ref,None),('144: base preservada',Path(prior['render']),None),('149: controle reduzido',Path(rows['control_lowgrain149']['render']),None),('149: corpos irregulares',Path(rows['candidate149']['render']),None)],['Controle e candidato: mesmo relevo fino, mapas, câmera e luz. Só o candidato recebe corpos amplos.','134é o alvo principal; foto em outra luz/escala.144a149contém mudanças compostas.'],560))
    crop=(200,200,600,600);rcrop=(650,300,1150,700)
    boards.append(make('corpos-detalhe149.jpg',(1200,700),[('134: alvo principal',ref,rcrop),('144: base preservada',Path(prior['render']),crop),('149: estudo de corpos',Path(rows['candidate149']['render']),crop)],['Mesma câmera/luz dos modelos;144a149muda relevo fino e organização maior.','Grão espacial não foi reduzido: mudou sua altura. Foto em outra luz/escala; estudo não aprovado.'],560))
    boards.append(make('controle-corpos149.jpg',(1200,700),[('134: alvo principal',ref,rcrop),('149: controle sem corpos',Path(rows['control_lowgrain149']['render']),crop),('149: com corpos amplos',Path(rows['candidate149']['render']),crop)],['O par isola os corpos amplos; o grão reduzido é comum às duas amostras.','Sem trocar alvo pela foto suplementar. Não são medidas físicas nem integração no prédio.'],560))
    with (OUT/'boards149.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'only_primary134_used_as_appearance_target':True,'same_scene_for_all_model_captures':True,'overview_whole_unit_perimeters':True,'compound144_to149_comparison':True,'matched_control_isolates_primary_bodies':True,'building_changed':False,'appearance_approved':False},f,ensure_ascii=False,indent=2)
    print('COMPOUND149_BOARDS_OK')


if __name__=='__main__':main()
