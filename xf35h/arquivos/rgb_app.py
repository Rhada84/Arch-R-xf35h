#!/usr/bin/env python3
"""Menu de controle do RGB dos analogicos (XF35H no Arch R). So usa SDL2."""
import ctypes as C
import glob, os, select, struct, subprocess, sys, time

DIR = os.path.dirname(os.path.abspath(__file__))

MODES = [
    # coluna 1: cores fixas
    ("VERMELHO", "Red", (255, 40, 40)), ("VERDE", "Green", (40, 220, 70)),
    ("AZUL", "Blue", (60, 110, 255)), ("BRANCO", "White", (240, 240, 240)),
    ("LARANJA", "Orange", (255, 150, 30)), ("ROXO", "Purple", (170, 70, 230)),
    ("CIANO", "Cyan", (40, 220, 230)), ("ARCO-IRIS", "Flow", None),
    ("DESLIGAR", "OFF", (70, 70, 80)),
    # coluna 2: respirando
    ("PULSA VERMELHO", "Breathing_Red", (255, 40, 40)),
    ("PULSA VERDE", "Breathing_Green", (40, 220, 70)),
    ("PULSA AZUL", "Breathing_Blue", (60, 110, 255)),
    ("PULSA BRANCO", "Breathing_White", (240, 240, 240)),
    ("PULSA LARANJA", "Breathing_Orange", (255, 150, 30)),
    ("PULSA ROXO", "Breathing_Purple", (170, 70, 230)),
    ("PULSA CIANO", "Breathing_Cyan", (40, 220, 230)),
    ("PULSA CORES", "Breathing", None),
]
ROWS = 9

# fonte 5x7
FONT = {k: v.split() for k, v in {
 "A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 10001 11110 10001 10001 11110",
 "C":"01110 10001 10000 10000 10000 10001 01110","D":"11110 10001 10001 10001 10001 10001 11110",
 "E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
 "G":"01110 10001 10000 10111 10001 10001 01110","H":"10001 10001 10001 11111 10001 10001 10001",
 "I":"11111 00100 00100 00100 00100 00100 11111","J":"00111 00010 00010 00010 00010 10010 01100",
 "K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111",
 "M":"10001 11011 10101 10101 10001 10001 10001","N":"10001 11001 10101 10011 10001 10001 10001",
 "O":"01110 10001 10001 10001 10001 10001 01110","P":"11110 10001 10001 11110 10000 10000 10000",
 "Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001",
 "S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100",
 "U":"10001 10001 10001 10001 10001 10001 01110","V":"10001 10001 10001 10001 10001 01010 00100",
 "W":"10001 10001 10001 10101 10101 10101 01010","X":"10001 10001 01010 00100 01010 10001 10001",
 "Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
 "-":"00000 00000 00000 11111 00000 00000 00000",":":"00000 00100 00000 00000 00000 00100 00000",
}.items()}

# codigos do joypad (evdev), iguais aos do device tree
UP, DOWN, LEFT, RIGHT = 0x220, 0x221, 0x222, 0x223
BTN_A, BTN_B = 0x131, 0x130


class Rect(C.Structure):
    _fields_ = [(n, C.c_int) for n in "xywh"]


class Surface(C.Structure):
    _fields_ = [("flags", C.c_uint32), ("format", C.c_void_p),
                ("w", C.c_int), ("h", C.c_int)]


sdl = C.CDLL("libSDL2-2.0.so.0")
sdl.SDL_CreateWindow.restype = C.c_void_p
sdl.SDL_CreateWindow.argtypes = [C.c_char_p] + [C.c_int] * 4 + [C.c_uint32]
sdl.SDL_GetWindowSurface.restype = C.POINTER(Surface)
sdl.SDL_GetWindowSurface.argtypes = [C.c_void_p]
sdl.SDL_MapRGB.restype = C.c_uint32
sdl.SDL_MapRGB.argtypes = [C.c_void_p] + [C.c_uint8] * 3
sdl.SDL_FillRect.argtypes = [C.POINTER(Surface), C.POINTER(Rect), C.c_uint32]
sdl.SDL_UpdateWindowSurface.argtypes = [C.c_void_p]
sdl.SDL_GetError.restype = C.c_char_p


def fill(s, x, y, w, h, color):
    sx, sy = s.contents.w / 640, s.contents.h / 480
    r = Rect(int(x * sx), int(y * sy), max(1, int((x + w) * sx) - int(x * sx)),
             max(1, int((y + h) * sy) - int(y * sy)))
    sdl.SDL_FillRect(s, C.byref(r), sdl.SDL_MapRGB(s.contents.format, *color))


def text(s, x, y, msg, size, color):
    for ch in msg:
        for row, bits in enumerate(FONT.get(ch, [])):
            for col, bit in enumerate(bits):
                if bit == "1":
                    fill(s, x + col * size, y + row * size, size, size, color)
        x += 6 * size


def draw(win, sel, active, status):
    s = sdl.SDL_GetWindowSurface(win)
    fill(s, 0, 0, 640, 480, (18, 18, 26))
    text(s, 24, 18, "RGB DOS ANALOGICOS", 4, (255, 255, 255))
    for i, (label, mode, color) in enumerate(MODES):
        x, y = 20 + (i // ROWS) * 310, 70 + (i % ROWS) * 40
        if i == sel:
            fill(s, x, y, 290, 36, (60, 60, 90))
            fill(s, x, y, 4, 36, (255, 255, 255))
        if color:
            fill(s, x + 14, y + 8, 20, 20, color)
        else:
            for n, c in enumerate([(255, 40, 40), (255, 210, 30), (40, 220, 70), (60, 110, 255)]):
                fill(s, x + 14 + n * 5, y + 8, 5, 20, c)
        text(s, x + 46, y + 11, label, 2, (255, 255, 255) if i == sel else (170, 170, 185))
        if mode == active:
            fill(s, x + 270, y + 14, 8, 8, (255, 255, 255))
    text(s, 24, 446, status, 2, (150, 200, 255))
    sdl.SDL_UpdateWindowSurface(win)


def current():
    try:
        with open("/storage/.config/rgb-modo") as f:
            return f.read().strip()
    except OSError:
        return "Flow"


def apply(mode):
    r = subprocess.run(["sh", os.path.join(DIR, "rgb.sh"), mode],
                       capture_output=True, text=True, timeout=10)
    if r.returncode:
        print(r.stdout, r.stderr, file=sys.stderr, flush=True)
    return r.returncode == 0


def move(sel, code):
    n = len(MODES)
    if code == UP:
        return (sel - 1) % n
    if code == DOWN:
        return (sel + 1) % n
    other = sel + ROWS if sel < ROWS else sel - ROWS
    return min(other, n - 1)


def main():
    if sdl.SDL_Init(0x20):  # video
        sys.exit("SDL: %s" % sdl.SDL_GetError())
    win = sdl.SDL_CreateWindow(b"RGB", 0, 0, 640, 480, 0x1001)  # tela cheia
    if not win:
        sys.exit("SDL: %s" % sdl.SDL_GetError())
    sdl.SDL_ShowCursor(0)

    pads = []
    for p in glob.glob("/dev/input/event*"):
        try:
            pads.append(os.open(p, os.O_RDONLY | os.O_NONBLOCK))
        except OSError:
            pass

    active = current()
    sel = next((i for i, m in enumerate(MODES) if m[1] == active), 0)
    hint = "A: APLICAR    B: SAIR"
    status, last = hint, (0, 0.0)
    event = C.create_string_buffer(64)
    while True:
        while sdl.SDL_PollEvent(event):
            if struct.unpack_from("I", event.raw)[0] == 0x100:  # SDL_QUIT
                return
        draw(win, sel, active, status)
        ready = select.select(pads, [], [], 0.1)[0] if pads else time.sleep(0.1) or []
        for fd in ready:
            try:
                data = os.read(fd, 24 * 64)
            except OSError:
                pads.remove(fd)
                continue
            for off in range(0, len(data) - 23, 24):
                _, _, etype, code, value = struct.unpack_from("llHHi", data, off)
                if etype != 1 or value != 1:
                    continue
                if (code, True) == (last[0], time.monotonic() - last[1] < 0.05):
                    continue  # mesmo botao vindo de dois dispositivos
                last = (code, time.monotonic())
                if code == BTN_B:
                    return
                if code in (UP, DOWN, LEFT, RIGHT):
                    sel, status = move(sel, code), hint
                elif code == BTN_A:
                    draw(win, sel, active, "APLICANDO")
                    if apply(MODES[sel][1]):
                        active, status = MODES[sel][1], "APLICADO    B: SAIR"
                    else:
                        status = "ERRO: VEJA O RGB-APP.LOG"


if __name__ == "__main__":
    try:
        main()
    finally:
        sdl.SDL_Quit()
