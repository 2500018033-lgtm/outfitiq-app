import numpy as np, color, matcher, db, tempfile, pathlib
for n, h in color.PALETTE.items(): assert color.nearest(h)[1] < .01, n
img = np.full((480, 640, 3), 230, np.uint8); img[80:400, 180:460] = (70, 39, 27)  # navy, BGR
crop, c = color.analyze(img); print("warna:", c[0][:3]); assert c[0][0] == "Navy"
db.ROOT = pathlib.Path(tempfile.mkdtemp()); (db.ROOT/"img").mkdir()
db.q("CREATE TABLE item(id INTEGER PRIMARY KEY,nama,kategori,warna,warna2,hex,motif,gaya,formalitas,gambar,hash,dibuat)")
db.q("CREATE TABLE outfit(id INTEGER PRIMARY KEY,nama,item_ids,skor)")
for k, h in [("Atasan", "#FFFFF0"), ("Bawahan", "#1B2746"), ("Atasan", "#D5121E")]:
    db.add(crop, nama=k+h, kategori=k, warna="x", hex=h, motif="Polos", gaya="Casual", formalitas=2)
assert db.duplicate(crop, "Bawahan", "#1B2746")
r = matcher.recommend(db.items()); assert len(r) == 2
assert all(sorted(i["kategori"] for i in x["items"]) == ["Atasan", "Bawahan"] for x in r)
print("skor:", [x["score"] for x in r]); db.save_outfit("a", r[0]["items"], r[0]["score"])
db.delete(db.items()[0]); assert len(db.items()) == 2
print("SEMUA TES LOLOS")
