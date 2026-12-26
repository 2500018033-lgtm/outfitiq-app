import numpy as np
from auto import AutoCapture
bg = np.full((480, 640, 3), 220, np.uint8)
def obj(y1, y2, x1, x2):
    f = bg.copy(); f[y1:y2, x1:x2] = (70, 39, 27); return f
a = AutoCapture(); a.set_background(bg)
assert a.update(bg, 0) == "TUNJUKKAN PAKAIAN"
ok = obj(80, 400, 180, 460)
a.update(ok, 1); assert a.update(ok, 1.1) == "TAHAN DIAM" and a.shot is None
a.update(ok, 3); assert a.shot is not None
a.shot = None; a.update(ok, 9); assert a.shot is None  # tidak memotret dua kali
for t in range(12): a.update(bg, 10 + t)
a.update(ok, 30); a.update(ok, 30.1); a.update(ok, 32); assert a.shot is not None
assert a.update(obj(0, 480, 20, 620), 40) == "TERLALU DEKAT"
print("TES OTOMATIS LOLOS")
