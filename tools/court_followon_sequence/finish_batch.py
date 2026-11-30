"""Reconcile all three reserved units and their already-completed acceptance."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
from geometry import ROOT,sha
from verify_delivery import verify


def main():
    manifest=json.loads((Path(__file__).parent/'manifest.json').read_text(encoding='utf8'));items=manifest['items'];assert len(items)==3 and [i['asset_id'] for i in items]==manifest['order'] and len(set(manifest['order']))==3
    reports=[verify(i['asset_id']) for i in items];assert all((ROOT/r['model']).is_file() and sha(ROOT/r['model'])==r['sha256'] for r in reports)
    board=Image.new('RGB',(1800,560),'white');draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
    for i,(item,report) in enumerate(zip(items,reports)):
        source=ROOT/'output'/item['asset_id'].replace('_','-')/'final-renders/overview.png';image=Image.open(source);image.load();image=image.convert('RGB');image.thumbnail((600,465));board.paste(image,(i*600,48));draw.text((i*600+12,7),item['label'],font=font,fill='black');draw.text((i*600+12,518),f"{report['triangles']:,} triângulos · {report['meshes']} malhas".replace(',','.'),font=small,fill='black')
    out=ROOT/'output/court-followon-sequence';boardfile=out/'prancha-lote.png';board.save(boardfile)
    result={'status':'three_visual_resources_delivered_for_evaluation','completed_ids':[r['asset_id'] for r in reports],'pending_ids':[],'designs':len(reports),'state_files':len(reports),'triangles_total':sum(r['triangles'] for r in reports),'meshes_total':sum(r['meshes'] for r in reports),'render_images_total':sum(r['render_views'] for r in reports),'negative_controls_total':sum(r['negative_controls'] for r in reports),'geometry_check_groups_total':sum(r['geometry_check_groups'] for r in reports),'items':reports,'board':boardfile.relative_to(ROOT).as_posix(),'board_sha256':sha(boardfile),'pending_scope':['human appearance review','Godot import/gameplay regression; STOP preserved','collision, LOD, animations, functional systems and world/gameplay integration','main visual catalog republication; per-item viewers only'],'note':'Current bounded production unit complete, not complete game backlog; standing no-intermediate-approval authorization retained.'}
    (out/'batch-delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print('BATCH_TOTALS',json.dumps({k:v for k,v in result.items() if k not in ['items']},ensure_ascii=False))

if __name__=='__main__':main()
