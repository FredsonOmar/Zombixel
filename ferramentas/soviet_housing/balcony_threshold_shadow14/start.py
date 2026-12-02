"""Fresh14 ownership and bounded read-only shadow experiment."""
from pathlib import Path
import hashlib,json,subprocess,os,shutil
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
OLD=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not UNIT.exists(),'Existing14 must be recovered, not overwritten'
    prior=json.loads((OLD/'claim.json').read_text())
    protected=dict(prior['protected'])
    for p in [OLD/'final/secao_madeira_pintada.glb',OLD/'delivery.json',OLD/'comparacao-madeira.png',ROOT/'Ver secao simetrica.vbs']:
        protected[str(p)]=sha(p)
    assert sha(OLD/'final/secao_madeira_pintada.glb')=='85744ee81eb16444985423e22bd72db10171db115ba0aea6bc450c9d7f31aca1'
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    assert shutil.disk_usage(ROOT).free>2_000_000_000
    UNIT.mkdir()
    claim={'owner':'soviet-housing-conversation-video-exterior','unit':'balcony-threshold-shadow14','source_model':str(OLD/'final/secao_madeira_pintada.glb'),'source_sha256':sha(OLD/'final/secao_madeira_pintada.glb'),'source_viewer':str(OLD/'inspecao'),'protected':protected,'scope':'Only the serrated threshold shadow identified by the user; freeze wood13,glass,opening and unrelated appearance. Diagnose before selecting geometry versus presentation correction.','appearance_approval':False}
    (UNIT/'claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8')
    (UNIT/'INVESTIGACAO.md').write_text('# Soleira14\n\nUsuário confirmou a faixa serrilhada embaixo, não a sombra grande. Madeira13 está mais parecida; isso não é aceite integral.\n\nHipóteses em ordem: (1) precisão/cobertura do shadow map da câmera ortográfica; (2) acne de profundidade na soleira; (3) faces coincidentes. Controles: fonte13, sombra global desligada apenas no diagnóstico, far40 e alcance30 separadamente. Sem correção publicada antes de inspeção.\n',encoding='utf-8')
    out=UNIT/'diagnostic';out.mkdir()
    env=os.environ.copy();env['THRESHOLD_OUTPUT']=str(out)
    args=['C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe','--path',str(OLD/'inspecao'),'--resolution','1000x1000','--position','0,0','--log-file',str(out/'engine.log'),'--script',str(ROOT/'ferramentas/soviet_housing/balcony_threshold_shadow14/diagnose.gd')]
    with (out/'raw.log').open('x',encoding='utf-8') as log:
        r=subprocess.run(args,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
    print('DIAGNOSTIC_EXIT',r.returncode)
    assert r.returncode==0
    text=(out/'raw.log').read_text();assert 'THRESHOLD14_DIAG_COMPLETE' in text and all(x not in text for x in ['ERROR:','SCRIPT ERROR','Parse Error'])
    print((out/'diagnosis.json').read_text())
if __name__=='__main__':main()
