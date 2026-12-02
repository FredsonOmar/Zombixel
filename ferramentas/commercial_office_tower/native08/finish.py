"""Publish native08 receipts only after real resource, launcher and runner outcomes."""
from pathlib import Path
import datetime,hashlib,json,os,re
import psutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-08';PROJECT=OUT/'godot-inspection';HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def write_new(p,value):
    with p.open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
def main():
    assert load(OUT/'ownership.json')['owner']=='commercial-native08-20261117'
    assert load(HERE.parent/'ownership.json')['owner']=='commercial-tower-20261117-current'
    qa=OUT/'launcher-acceptance-final/native-qa';native=load(qa/'native-report.json');independent=load(qa/'independent-verification.json');launcher=load(OUT/'launcher-acceptance-final/report.json');pin=load(OUT/'viewer-pin.json')
    assert native['count']==685 and native['failures']==0 and len(native['captures'])==41
    previous=load(OUT/'candidate-verified/native-report.json')
    inspected={c['name']:c for c in previous['captures']}
    assert {c['name'] for c in native['captures']}==set(inspected)
    assert all(c['sha256']==inspected[c['name']]['sha256'] and c['camera']==inspected[c['name']]['camera'] for c in native['captures'])
    assert independent['passed'] and launcher['passed'] and len(launcher['results'])==2
    assert all(sha(PROJECT/n)==h for n,h in pin['source_files'].items())
    protected=load(OUT/'contract.json')['protected'];assert all(sha(Path(p))==h for p,h in protected.items())
    assert sha(ROOT/'Abrir edificio comercial - revestimento corrigido.vbs')==launcher['launcher_sha256']
    assert sha(HERE/'launch.py')==launcher['supervisor_sha256']
    campaign=load(OUT/'campaign-regression/state.json');assert campaign['phase'] in ['finished','timeout'] and campaign['lock_released']
    if campaign['phase']=='finished':
        summary=load(Path(campaign['summary']));assert summary['codigo']==campaign['exit']
        if summary['codigo']==0:assert summary['verificacoes']>0 and summary['verificacoes_gameplay']>0 and all(s['status']=='aprovado' for s in summary['suites'])
        campaign_result={'status':summary['status'],'exit':summary['codigo'],'summary':campaign['summary'],'checks_gameplay':summary['verificacoes_gameplay'],'checks_resources':summary['verificacoes_recursos'],'suite_count':len(summary['suites']),'campaign_sources_edited':False}
    else:
        text=(OUT/'campaign-regression/runner.log').read_text(encoding='utf8',errors='replace')
        lines=re.findall(r'^([a-z_0-9]+): (aprovado|falhou|bloqueado); (\d+) verificações; (\d+) falhas$',text,re.MULTILINE)
        campaign_result={'status':'incomplete_timeout','reason':campaign['reason'],'state':str(OUT/'campaign-regression/state.json'),'runner_log':str(OUT/'campaign-regression/runner.log'),'completed_suite_progress_lines':[{'name':n,'status':s,'checks':int(c),'failures':int(f)} for n,s,c,f in lines],'completed_suite_count':len(lines),'full_regression_approved':False,'summary_available':False,'campaign_sources_edited':False}
    remaining=[]
    for p in psutil.process_iter(['name','cmdline']):
        args=p.info['cmdline'] or []
        if (p.info['name'] or '').lower().startswith('godot') and str(PROJECT) in args:remaining.append(p.pid)
    assert not remaining
    for c in native['captures']:assert sha(Path(c['path']))==c['sha256']
    for c in launcher['results']:assert sha(Path(c['capture']))==c['capture_sha256']
    board=OUT/'Comparacao revestimento UV no Godot.png';assert board.is_file()
    source_snapshot=OUT/'source-final';source_snapshot.mkdir(exist_ok=False)
    import shutil
    for p in HERE.iterdir():
        if p.is_file():shutil.copy2(p,source_snapshot/p.name)
    sources={str(p):sha(p) for p in HERE.iterdir() if p.is_file()}
    result={'status':'native08_resource_and_launcher_verified','scope':'Only native coating texture-channel routing; glass07 and GLB04 preserved','model':str(PROJECT/'model.glb'),'model_sha256':sha(PROJECT/'model.glb'),'native_checks':native['count'],'native_failures':0,'capture_count':len(native['captures']),'material_count':9,'coating_surface_instances':33,'mesh_instances':254,'mapping':'Native UV = color/glTF TEXCOORD_1; Native UV2 = normal/roughness/glTF TEXCOORD_0','original_maps_factors_and_native_geometry_preserved':True,'decoded_map_use_comparisons':27,'independent_uv_controls_tests':3,'launcher':str(ROOT/'Abrir edificio comercial - revestimento corrigido.vbs'),'launcher_test':str(OUT/'launcher-acceptance-final/report.json'),'qa':str(qa/'native-report.json'),'independent_verification':str(qa/'independent-verification.json'),'board':str(board),'board_sha256':sha(board),'native_capture_sha256':{c['name']:c['sha256'] for c in native['captures']},'current_source_files':{n:sha(PROJECT/n) for n in pin['source_files']},'tool_sources':sources,'protected_unchanged':protected,'owned_native_viewers_remaining':remaining,'general_campaign_regression':campaign_result,'visual_review':{'role':'parent assistant','board_and_launcher_inspected':True,'seven_scene_views_inspected':True,'human_aesthetic_approved':False,'assessment':'Technical channel correction, visually subtle; not photorealism.'},'limitations':['Original importer still warns about distinct UV sets; native shader consumer bypasses the limitation, not the importer itself.','No global StandardMaterial/Web renderer pixel parity claim.','Reflections and interior assets remain simplified; no traced refraction.','Shader not reexported into GLB and no campaign integration.'],'historical_pending_receipt':'current-pending.json superseded for native08; retained unmodified','utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    result['general_campaign_regression']=campaign_result
    result['visual_review']['final_frames_and_cameras_equal_inspected_prior_full_pass']=True
    result['visual_review']['final_frame_equivalence_count']=len(native['captures'])
    write_new(OUT/'delivery-native-uv.json',result)
    write_new(OUT/'current-native08.json',{'delivery':str(OUT/'delivery-native-uv.json'),'delivery_sha256':sha(OUT/'delivery-native-uv.json'),'model_sha256':result['model_sha256'],'launcher':result['launcher'],'scope':result['scope'],'human_aesthetic_approved':False})
    print(json.dumps({'status':result['status'],'campaign':result['general_campaign_regression'],'delivery':str(OUT/'delivery-native-uv.json')},ensure_ascii=False))
if __name__=='__main__':main()
