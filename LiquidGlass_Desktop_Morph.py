"""
Liquid Glass Morph - Windows 11 Desktop Live Companion
======================================================
Runs a click-through, always-on-top 32-bit alpha floating layer tightly
anchored to your cursor. It NEVER hides or breaks your real cursor:
  - Always-animated iridescent pearl/aqua liquid glass glow at rest
  - Automatically MORPHS into a directional stretched liquid-glass teardrop
    as you move faster (velocity + direction reactive!)
  - Expands a crystal pearl ripple on every left or right click!

Zero third-party packages required (uses built-in Python + Windows DLLs).
Double-click to run, or run from PowerShell:  python LiquidGlass_Desktop_Morph.py
Press Ctrl+C in the terminal (or close the console window) to quit cleanly.
"""
import ctypes
from ctypes import wintypes
import math
import os
import struct
import sys
import time
import zlib

if sys.platform != "win32":
    print("This companion runs on Windows 10/11.")
    print("Tip: Open LiquidGlass_Live_Web_Demo.html in any browser to test on any OS!")
    sys.exit(0)

# Enable Per-Monitor DPI awareness so coordinates match exact cursor pixels
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# Load pre-rendered Liquid Glass premultiplied BGRA sprite bank
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SPRITE_PATH = os.path.join(SCRIPT_DIR, "liquid_sprites.zbin")
if not os.path.exists(SPRITE_PATH):
    print(f"Missing {SPRITE_PATH}. Keep liquid_sprites.zbin in the same folder!")
    sys.exit(1)

with open(SPRITE_PATH, "rb") as _f:
    _raw = _f.read()

magic, SZ, N_IDLE, N_DIR, N_STRETCH, N_RIP = struct.unpack_from("<4sHHHHH", _raw, 0)
if magic != b"LGSP":
    raise ValueError("Invalid liquid_sprites.zbin header")
_pixels = zlib.decompress(_raw[14:])
FRAME_BYTES = SZ * SZ * 4

def slice_frame(idx):
    off = idx * FRAME_BYTES
    return memoryview(_pixels)[off:off + FRAME_BYTES]

IDLE_FRAMES = [slice_frame(i) for i in range(N_IDLE)]
MORPH_BASE = N_IDLE
MORPH_FRAMES = [
    [slice_frame(MORPH_BASE + s * N_DIR + d) for d in range(N_DIR)]
    for s in range(N_STRETCH)
]
RIP_BASE = N_IDLE + N_STRETCH * N_DIR
RIP_FRAMES = [slice_frame(RIP_BASE + r) for r in range(N_RIP)]

# Win32 Structures & Exact 64-bit Safe Prototypes
user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32

WS_POPUP = 0x80000000
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_SHOWNOACTIVATE = 4
ULW_ALPHA = 2
AC_SRC_OVER = 0
AC_SRC_ALPHA = 1
VK_LBUTTON = 0x01
VK_RBUTTON = 0x02

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]

class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_byte),
        ("BlendFlags", ctypes.c_byte),
        ("SourceConstantAlpha", ctypes.c_byte),
        ("AlphaFormat", ctypes.c_byte),
    ]

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]

class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

# Explicit 64-bit safe prototypes
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.RegisterClassExW.restype = wintypes.ATOM
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID
]
user32.CreateWindowExW.restype = wintypes.HWND
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.UpdateLayeredWindow.argtypes = [
    wintypes.HWND, wintypes.HDC, ctypes.POINTER(POINT), ctypes.POINTER(SIZE),
    wintypes.HDC, ctypes.POINTER(POINT), wintypes.COLORREF,
    ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD
]
user32.UpdateLayeredWindow.restype = wintypes.BOOL
user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.DestroyWindow.argtypes = [wintypes.HWND]
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateDIBSection.argtypes = [
    wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
    ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD
]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wintypes.HDC]
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HINSTANCE

@WNDPROC
def wnd_proc(hwnd, msg, wparam, lparam):
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

def make_overlay_window(cls_name):
    hinst = kernel32.GetModuleHandleW(None)
    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.lpfnWndProc = wnd_proc
    wc.hInstance = hinst
    wc.lpszClassName = cls_name
    user32.RegisterClassExW(ctypes.byref(wc))
    ex = WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
    hwnd = user32.CreateWindowExW(ex, cls_name, "", WS_POPUP, 0, 0, SZ, SZ, None, None, hinst, None)
    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    return hwnd

def make_dib_dc(screen_dc):
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = SZ
    bmi.bmiHeader.biHeight = -SZ  # top-down DIB
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0
    bits = ctypes.c_void_p()
    hbm = gdi32.CreateDIBSection(mem_dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    gdi32.SelectObject(mem_dc, hbm)
    return mem_dc, hbm, bits

def blit_frame(hwnd, screen_dc, mem_dc, bits, frame_buf, x, y, alpha=235):
    src_buf = (ctypes.c_char * FRAME_BYTES).from_buffer_copy(frame_buf)
    ctypes.memmove(bits, src_buf, FRAME_BYTES)
    pt_dst = POINT(int(x - SZ // 2), int(y - SZ // 2))
    sz = SIZE(SZ, SZ)
    pt_src = POINT(0, 0)
    blend = BLENDFUNCTION(AC_SRC_OVER, 0, max(0, min(255, int(alpha))), AC_SRC_ALPHA)
    user32.UpdateLayeredWindow(hwnd, screen_dc, ctypes.byref(pt_dst), ctypes.byref(sz),
                               mem_dc, ctypes.byref(pt_src), 0, ctypes.byref(blend), ULW_ALPHA)

def main():
    print("Liquid Glass Morph overlay is LIVE!")
    print("Move your mouse quickly to morph its shape, click for a pearl ripple.")
    print("Press Ctrl+C in this window to close cleanly.")
    screen_dc = user32.GetDC(None)
    hwnd_main = make_overlay_window("LiquidGlassMorphMain")
    hwnd_rip = make_overlay_window("LiquidGlassMorphRipple")
    dc_main, bm_main, bits_main = make_dib_dc(screen_dc)
    dc_rip, bm_rip, bits_rip = make_dib_dc(screen_dc)

    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    sx, sy = float(pt.x), float(pt.y)
    px_prev, py_prev = sx, sy
    vx_s, vy_s = 0.0, 0.0
    prev_click = False
    rip_active = False
    rip_x, rip_y, rip_t = 0.0, 0.0, 0.0
    t0 = time.perf_counter()

    try:
        while True:
            now = time.perf_counter()
            user32.GetCursorPos(ctypes.byref(pt))
            cx, cy = float(pt.x), float(pt.y)

            # Smooth spring follow so the morphing liquid glass trails slightly behind speed!
            dx, dy = cx - px_prev, cy - py_prev
            px_prev, py_prev = cx, cy
            vx_s = vx_s * 0.72 + dx * 0.28
            vy_s = vy_s * 0.72 + dy * 0.28
            speed = math.hypot(vx_s, vy_s)

            sx += (cx - sx) * 0.48
            sy += (cy - sy) * 0.48

            if speed > 3.2:
                # Direction-aligned velocity-stretched liquid droplet morph!
                ang = math.atan2(vy_s, vx_s)
                d_idx = int(round((ang % (2.0 * math.pi)) / (2.0 * math.pi) * N_DIR)) % N_DIR
                if speed < 10.0:
                    s_idx = 0
                elif speed < 22.0:
                    s_idx = 1
                else:
                    s_idx = 2
                frame = MORPH_FRAMES[s_idx][d_idx]
                blit_frame(hwnd_main, screen_dc, dc_main, bits_main, frame, sx + 5, sy + 5, alpha=230)
            else:
                # Always-animated iridescent liquid-glass aura pulsing at rest
                idle_idx = int(((now - t0) * 10.0) % N_IDLE)
                blit_frame(hwnd_main, screen_dc, dc_main, bits_main, IDLE_FRAMES[idle_idx], sx + 4, sy + 4, alpha=215)

            # Click ripple trigger
            clicked = bool((user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000) or
                           (user32.GetAsyncKeyState(VK_RBUTTON) & 0x8000))
            if clicked and not prev_click:
                rip_active = True
                rip_x, rip_y, rip_t = cx, cy, now
            prev_click = clicked

            if rip_active:
                age = now - rip_t
                dur = 0.34
                if age >= dur:
                    rip_active = False
                    blit_frame(hwnd_rip, screen_dc, dc_rip, bits_rip, RIP_FRAMES[-1], rip_x, rip_y, alpha=0)
                else:
                    r_idx = min(N_RIP - 1, int((age / dur) * N_RIP))
                    blit_frame(hwnd_rip, screen_dc, dc_rip, bits_rip, RIP_FRAMES[r_idx], rip_x, rip_y, alpha=235)

            time.sleep(0.016)  # ~60 FPS
    except KeyboardInterrupt:
        pass
    finally:
        for h in (bm_main, bm_rip): gdi32.DeleteObject(h)
        for d in (dc_main, dc_rip): gdi32.DeleteDC(d)
        user32.ReleaseDC(None, screen_dc)
        user32.DestroyWindow(hwnd_main)
        user32.DestroyWindow(hwnd_rip)
        print("Closed cleanly.")

if __name__ == "__main__":
    main()
