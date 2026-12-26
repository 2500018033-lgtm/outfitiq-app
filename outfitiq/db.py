import sqlite3, json, uuid, cv2, numpy as np
from pathlib import Path
from color import lab

ROOT = Path(__file__).parent / "data"
(ROOT / "img").mkdir(parents=True, exist_ok=True)

def q(sql, args=()):
    c = sqlite3.connect(ROOT / "wardrobe.db")
    c.row_factory = sqlite3.Row
    with c:
        rows = [dict(r) for r in c.execute(sql, args)]
    c.close()
    return rows

q("""CREATE TABLE IF NOT EXISTS item(id INTEGER PRIMARY KEY, nama TEXT, kategori TEXT, warna TEXT,
warna2 TEXT, hex TEXT, motif TEXT, gaya TEXT, formalitas INT, gambar TEXT, hash TEXT,
dibuat TEXT DEFAULT CURRENT_TIMESTAMP)""")
q("CREATE TABLE IF NOT EXISTS outfit(id INTEGER PRIMARY KEY, nama TEXT, item_ids TEXT, skor INT)")

def dhash(img):
    g = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (9, 8))
    return "".join("1" if v else "0" for v in (g[:, 1:] > g[:, :-1]).ravel())

def duplicate(img, kategori, hexv):
    h = dhash(img)
    for r in q("SELECT * FROM item WHERE kategori=?", (kategori,)):
        if sum(a != b for a, b in zip(h, r["hash"])) <= 8 and np.linalg.norm(lab(hexv) - lab(r["hex"])) < 10:
            return r["nama"]

def add(img, **d):
    path = ROOT / "img" / f"{uuid.uuid4().hex}.jpg"
    cv2.imwrite(str(path), img)
    d.update(gambar=path.name, hash=dhash(img))
    q(f"INSERT INTO item({','.join(d)}) VALUES({','.join('?' * len(d))})", tuple(d.values()))

def items(): return q("SELECT * FROM item ORDER BY id DESC")
def image(r): return str(ROOT / "img" / r["gambar"])
def delete(r):
    q("DELETE FROM item WHERE id=?", (r["id"],))
    Path(image(r)).unlink(missing_ok=True)
def save_outfit(nama, its, skor):
    q("INSERT INTO outfit(nama,item_ids,skor) VALUES(?,?,?)", (nama, json.dumps([i["id"] for i in its]), skor))
