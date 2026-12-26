import cv2, numpy as np
from skimage.color import rgb2lab, deltaE_ciede2000

_P = """Pure White FFFFFF,Ivory FFFFF0,Off White F5F3EE,Cream F6EBC8,Beige D9C7A7,Sand C9B38C,Taupe 8B7D6B,Greige B8AFA0,Khaki B5A572,
Light Gray CFCFCF,Silver Gray B4B6B8,Slate Gray 6E7B86,Charcoal 3B3F42,Black 111111,Chocolate Brown 5C3A24,Dark Brown 3E2A1E,Mocha 8A6650,Espresso 3B2620,
Camel BF9060,Caramel A96B32,Tan D2B48C,Terracotta C4674A,Rust A94A24,Pure Red D5121E,Crimson B11236,Burgundy 6E1423,Maroon 741B1B,Brick Red A23B32,
Dusty Rose BF8087,Dusty Pink D4A0A0,Blush Pink EBC0C0,Baby Pink F4C6D2,Salmon F08C7A,Coral F46F5B,Peach F7C3A1,Mauve A98295,Fuchsia D6249F,
Orange F27A1A,Burnt Orange C05A14,Mustard C99A1E,Golden Yellow F4C21F,Lemon Yellow F8E94A,Butter Yellow F7E59A,
Emerald 12875A,Forest Green 25552F,Olive 6F6F2E,Sage Green A3B18A,Mint ADE1C3,Lime 9BD12F,Army Green 4B5320,Bottle Green 0F4D36,Matcha Green 93A95C,
Navy 1B2746,Midnight Blue 161B46,Royal Blue 3159C9,Sky Blue 8CC6E8,Baby Blue B7D4EF,Powder Blue B5CDD9,Denim Blue 4A6C8C,Steel Blue 4A7FAE,Dusty Blue 7F99AD,
Turquoise 36C5BE,Teal 137A7F,Periwinkle 9DA6E3,Lavender C3B1E1,Lilac C8A2C8,Violet 7B4FB0,Plum 733A68,Eggplant 4A2C4E"""
PALETTE = {e.strip().rsplit(" ", 1)[0]: "#" + e.strip().rsplit(" ", 1)[1] for e in _P.split(",")}

def rgb(h): return [int(h[i:i+2], 16) for i in (1, 3, 5)]
def lab(h): return rgb2lab(np.array([[rgb(h)]]) / 255.0)[0, 0]
_LABS = np.array([lab(h) for h in PALETTE.values()])

def nearest(hexv):
    d = deltaE_ciede2000(np.tile(lab(hexv), (len(_LABS), 1)), _LABS)
    i = int(d.argmin())
    return list(PALETTE)[i], float(d[i])

def center_box(img):
    h, w = img.shape[:2]
    return int(w*.2), int(h*.08), int(w*.6), int(h*.84)

def white_gains(img):
    x, y, w, h = center_box(img)
    m = img[y+h//4:y+3*h//4, x+w//4:x+3*w//4].reshape(-1, 3).mean(0)
    return m.max() / np.maximum(m, 1)

def analyze(img, gains=None):
    """img BGR -> (potongan pakaian, [(nama, hex, porsi, deltaE)])"""
    if gains is not None:
        img = np.clip(img * gains, 0, 255).astype(np.uint8)
    s = 400 / max(img.shape[:2])
    img = cv2.resize(img, None, fx=s, fy=s)
    x, y, w, h = center_box(img)
    mask = np.zeros(img.shape[:2], np.uint8)
    cv2.grabCut(img, mask, (x, y, w, h), np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_RECT)
    fg = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    if fg.sum() < .05 * fg.size:
        fg = np.zeros_like(fg); fg[y:y+h, x:x+w] = True
    px = img[fg].astype(np.float32)
    k = min(3, len(np.unique(px, axis=0)))
    _, lb, c = cv2.kmeans(px, k, None, (3, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(lb.ravel(), minlength=k) / len(lb)
    out = []
    for i in share.argsort()[::-1]:
        b, g, r = c[i].round().astype(int)
        hx = f"#{r:02X}{g:02X}{b:02X}"
        name, d = nearest(hx)
        if share[i] >= .12 and name not in [o[0] for o in out]:
            out.append((name, hx, float(share[i]), d))
    return img[y:y+h, x:x+w], out
