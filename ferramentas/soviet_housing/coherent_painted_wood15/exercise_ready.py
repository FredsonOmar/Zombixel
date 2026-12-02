"""Ready-frame launcher acceptance; preserve premature splash attempt separately."""
from pathlib import Path
import ctypes,importlib.util,json,time,psutil
from ctypes import wintypes
from PIL import Image,ImageStat
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
def capture(hwnd,path):
    u,g=ctypes.windll.user32,ctypes.windll.gdi32
    u.GetWindowDC.argtypes=[wintypes.HWND];u.GetWindowDC.restype=wintypes.HDC
    u.ReleaseDC.argtypes=[wintypes.HWND,wintypes.HDC]
    g.CreateCompatibleDC.argtypes=[wintypes.HDC];g.CreateCompatibleDC.restype=wintypes.HDC
    g.CreateCompatibleBitmap.argtypes=[wintypes.HDC,ctypes.c_int,ctypes.c_int];g.CreateCompatibleBitmap.restype=wintypes.HBITMAP
    g.SelectObject.argtypes=[wintypes.HDC,wintypes.HGDIOBJ];g.SelectObject.restype=wintypes.HGDIOBJ
    g.DeleteObject.argtypes=[wintypes.HGDIOBJ];g.DeleteDC.argtypes=[wintypes.HDC]
    rect=wintypes.RECT();assert u.GetWindowRect(hwnd,ctypes.byref(rect));width,height=rect.right-rect.left,rect.bottom-rect.top
    class Header(ctypes.Structure):
        _fields_=[('size',wintypes.DWORD),('width',wintypes.LONG),('height',wintypes.LONG),('planes',wintypes.WORD),('bits',wintypes.WORD),('compression',wintypes.DWORD),('image_size',wintypes.DWORD),('xppm',wintypes.LONG),('yppm',wintypes.LONG),('colors',wintypes.DWORD),('important',wintypes.DWORD)]
    hdc=u.GetWindowDC(hwnd);mem=g.CreateCompatibleDC(hdc);bitmap=g.CreateCompatibleBitmap(hdc,width,height);old=g.SelectObject(mem,bitmap)
    try:
        u.PrintWindow.argtypes=[wintypes.HWND,wintypes.HDC,wintypes.UINT];assert u.PrintWindow(hwnd,mem,2)
        header=Header(ctypes.sizeof(Header),width,-height,1,32,0,width*height*4,0,0,0,0);buf=ctypes.create_string_buffer(width*height*4)
        g.GetDIBits.argtypes=[wintypes.HDC,wintypes.HBITMAP,wintypes.UINT,wintypes.UINT,ctypes.c_void_p,ctypes.c_void_p,wintypes.UINT]
        assert g.GetDIBits(mem,bitmap,0,height,buf,ctypes.byref(header),0)==height
        image=Image.frombuffer('RGB',(width,height),buf.raw,'raw','BGRX',0,1).copy()
        if path:image.save(path)
        return image
    finally:g.SelectObject(mem,old);g.DeleteObject(bitmap);g.DeleteDC(mem);u.ReleaseDC(hwnd,hdc)
def main():
    prior=UNIT/'launcher'
    with (prior/'pixel-review.json').open('x',encoding='utf-8') as f:json.dump({'qualifying':False,'reason':'First helper capture is boot splash, despite exit0 and clean log; model validation remains valid. A ready-frame launch is required.'},f,indent=2)
    out=UNIT/'launcher-ready';out.mkdir()
    s=importlib.util.spec_from_file_location('wood15_ready_launcher',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py');assert s and s.loader
    h=importlib.util.module_from_spec(s);s.loader.exec_module(h);setattr(h,'UNIT',out);setattr(h,'PROJECT',UNIT/'inspecao');h.main()
    r=json.loads((out/'launcher-runtime.json').read_text());p=psutil.Process(r['process']['pid']);assert p.create_time()==r['process']['create_time'] and str(UNIT/'inspecao') in p.cmdline()
    deadline=time.monotonic()+60;ready=False;spread=0.0
    try:
        while time.monotonic()<deadline:
            assert p.is_running()
            image=capture(r['window'],None)
            # The boot logo is below this region; real inspection controls occupy it.
            spread=max(ImageStat.Stat(image.crop((20,45,600,135))).stddev)
            if spread>10:
                image.save(out/'ready-window.png');ready=True;break
            time.sleep(.25)
        assert ready,'Timed out waiting for rendered inspection controls'
    finally:
        if p.is_running():
            assert p.create_time()==r['process']['create_time']
            u=ctypes.windll.user32;u.PostMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p]
            assert u.PostMessageW(r['window'],0x10,None,None);p.wait(timeout=20)
    leftovers=[x.info['pid'] for x in psutil.process_iter(['pid','name','cmdline']) if 'godot' in (x.info['name'] or '').lower() and str(UNIT/'inspecao') in (x.info['cmdline'] or [])]
    assert not leftovers
    with (out/'acceptance.json').open('x',encoding='utf-8') as f:json.dump({'passed':ready,'ready_capture':str(out/'ready-window.png'),'pid':r['process']['pid'],'create_time':r['process']['create_time'],'control_region_stddev':spread,'normal_close':True,'owned_processes_remaining':leftovers,'pixel_inspection_pending':True},f,indent=2)
    print('COHERENT15_READY_LAUNCHER_CAPTURE',out/'ready-window.png')
if __name__=='__main__':main()
