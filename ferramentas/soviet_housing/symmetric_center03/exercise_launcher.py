"""Scoped Windows HWND capture after exact PID/project identity verification."""
from pathlib import Path
import ctypes
from ctypes import wintypes
import json
import subprocess
import time
import psutil
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-center03'
PROJECT = UNIT / 'inspecao'


def main():
    subprocess.run(['C:/Windows/System32/wscript.exe', str(ROOT / 'Ver secao simetrica.vbs')], check=True)
    matches = []
    for _ in range(40):
        matches = []
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time']):
            args = proc.info['cmdline'] or []
            if 'godot' in (proc.info['name'] or '').lower() and '--path' in args and 'res://inspection.tscn' in args and any(arg.lower().replace('/', '\\') == str(PROJECT).lower() for arg in args):
                matches.append(proc.info)
        if matches:
            break
        time.sleep(.2)
    assert len(matches) == 1
    process = matches[0]
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    windows = []
    def each(hwnd, param):
        pid = ctypes.c_ulong()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == process['pid'] and user.IsWindowVisible(hwnd):
            windows.append(hwnd)
        return True
    callback = callback_type(each)
    for _ in range(40):
        windows.clear()
        user.EnumWindows(callback, 0)
        if windows:
            break
        time.sleep(.2)
    assert windows
    hwnd = windows[0]
    time.sleep(1)
    user.GetWindowDC.argtypes = [wintypes.HWND]
    user.GetWindowDC.restype = wintypes.HDC
    user.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    gdi.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi.CreateCompatibleDC.restype = wintypes.HDC
    gdi.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    gdi.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi.SelectObject.restype = wintypes.HGDIOBJ
    gdi.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi.DeleteDC.argtypes = [wintypes.HDC]
    rectangle = wintypes.RECT()
    assert user.GetWindowRect(hwnd, ctypes.byref(rectangle))
    width, height = rectangle.right - rectangle.left, rectangle.bottom - rectangle.top
    class Header(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('width', wintypes.LONG), ('height', wintypes.LONG), ('planes', wintypes.WORD), ('bits', wintypes.WORD), ('compression', wintypes.DWORD), ('image_size', wintypes.DWORD), ('xppm', wintypes.LONG), ('yppm', wintypes.LONG), ('colors', wintypes.DWORD), ('important', wintypes.DWORD)]
    hdc = user.GetWindowDC(hwnd)
    memory = gdi.CreateCompatibleDC(hdc)
    bitmap = gdi.CreateCompatibleBitmap(hdc, width, height)
    previous = gdi.SelectObject(memory, bitmap)
    try:
        user.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
        assert user.PrintWindow(hwnd, memory, 2)
        header = Header(ctypes.sizeof(Header), width, -height, 1, 32, 0, width * height * 4, 0, 0, 0, 0)
        buffer = ctypes.create_string_buffer(width * height * 4)
        gdi.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
        assert gdi.GetDIBits(memory, bitmap, 0, height, buffer, ctypes.byref(header), 0) == height
        path = UNIT / 'launcher-window.png'
        Image.frombuffer('RGB', (width, height), buffer.raw, 'raw', 'BGRX', 0, 1).save(path)
    finally:
        gdi.SelectObject(memory, previous)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(memory)
        user.ReleaseDC(hwnd, hdc)
    log = (PROJECT / 'visualizacao-secao-simetrica.log').read_text(encoding='utf-8', errors='replace')
    assert 'Godot Engine' in log and all(key not in log for key in ('ERROR:', 'SCRIPT ERROR', 'Parse Error'))
    with (UNIT / 'launcher-runtime.json').open('x', encoding='utf-8') as file:
        json.dump({'process': process, 'window': hwnd, 'capture': str(path), 'viewer_left_open': True}, file, indent=2)
    print('EXACT_LAUNCHER_CAPTURE', path, process['pid'])


if __name__ == '__main__':
    main()
