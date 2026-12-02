"""Exercise unchanged window mechanism and inner track on the new lower enclosure."""
from pathlib import Path
import importlib.util,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-horizontal-panels18'
ENGINE='C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe'
def main():
    s=importlib.util.spec_from_file_location('panels18_execution',Path(__file__).with_name('prepare.py'));assert s and s.loader
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);env=os.environ.copy();viewer=UNIT/'inspecao'
    out=UNIT/'native';out.mkdir();env['WINDOW16_OUTPUT']=str(out)
    m.run('native-windows',[ENGINE,'--path',str(viewer),'--resolution','1000x1000','--position','0,0','--script','res://native_windows.gd','--log-file',str(out/'engine.log')],env,'WINDOW16_NATIVE_GREEN',timeout=150)
    env['INNER17_REPORT']=str(UNIT/'native-depth.json')
    m.run('native-depth',[ENGINE,'--headless','--path',str(viewer),'--script','res://native_depth.gd','--log-file',str(UNIT/'depth-engine.log')],env,'INNER17_NATIVE_DEPTH_GREEN')
    env['WINDOW16_CLIP_REPORT']=str(UNIT/'native-clips.json')
    m.run('native-clips',[ENGINE,'--headless','--path',str(viewer),'--script','res://native_clip.gd','--log-file',str(UNIT/'clips-engine.log')],env,'WINDOW16_IMPORTED_CLIP_GREEN')
    print('PANELS18_NATIVE_VERIFIED')
if __name__=='__main__':main()
