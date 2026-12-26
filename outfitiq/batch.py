import cv2, numpy as np, streamlit as st
from pathlib import Path
import db
from color import PALETTE, analyze

KAT = ["Atasan", "Bawahan", "Dress", "Outer", "Hijab", "Sepatu", "Tas", "Aksesori"]
# urutan kelas sesuai model: dress, hat, longsleeve, outwear, pants, shirt, shoes, shorts, skirt, t-shirt
PETA = ["Dress", "Aksesori", "Atasan", "Outer", "Bawahan", "Atasan", "Sepatu", "Bawahan", "Bawahan", "Atasan"]

@st.cache_resource
def model():
    return cv2.dnn.readNetFromONNX(str(Path(__file__).parent / "pakaian.onnx"))

def guess(img):
    """img BGR -> (kategori, keyakinan 0-1)"""
    s = 160 / min(img.shape[:2])
    r = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    y, x = max(0, (r.shape[0] - 160) // 2), max(0, (r.shape[1] - 160) // 2)
    r = cv2.resize(r[y:y+160, x:x+160], (160, 160))
    net = model()
    net.setInput(cv2.dnn.blobFromImage(r, 1 / 255, swapRB=True))
    p = net.forward()[0]
    return PETA[int(p.argmax())], float(p.max())

def page():
    st.write("Satu foto berisi satu barang. Kategori ditebak otomatis, periksa sebelum menyimpan.")
    st.caption("Tas, hijab, jam tangan, dan ikat pinggang belum dikenali model: pilih manual.")
    nomor = st.session_state.get("batch_no", 0)
    files = st.file_uploader("Pilih foto", ["jpg", "jpeg", "png"], accept_multiple_files=True, key=f"up{nomor}")
    hasil = []
    for f in files or []:
        img = cv2.imdecode(np.frombuffer(f.getvalue(), np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            st.error(f"{f.name} tidak bisa dibaca."); continue
        s = min(1, 800 / max(img.shape[:2]))
        img = cv2.resize(img, None, fx=s, fy=s)
        k, yakin = guess(img)
        colors = analyze(img)[1]
        warna, hexv = colors[0][0], colors[0][1]
        key = f.file_id
        a, b = st.columns([1, 3])
        a.image(img, channels="BGR", width=150)
        kat = b.selectbox("Kategori", KAT, KAT.index(k), key=f"k{key}")
        b.caption(f"Tebakan: {k} ({yakin:.0%})" + ("" if yakin >= .7 else " - ragu, mohon periksa"))
        baru = b.selectbox("Warna", list(PALETTE), list(PALETTE).index(warna), key=f"w{key}")
        if baru != warna: hexv = PALETTE[baru]
        dup = db.duplicate(img, kat, hexv)
        ikut = b.checkbox("Simpan" + (f" (mirip dengan {dup})" if dup else ""), not dup, key=f"c{key}")
        if ikut:
            hasil.append((img, dict(nama=f"{kat} {baru}", kategori=kat, warna=baru,
                         warna2=", ".join(c[0] for c in colors[1:]), hex=hexv,
                         motif="Polos", gaya="Casual", formalitas=2)))
    if hasil and st.button(f"Simpan {len(hasil)} barang", type="primary"):
        for img, d in hasil: db.add(img, **d)
        st.session_state.batch_no = nomor + 1
        st.toast(f"{len(hasil)} barang tersimpan"); st.rerun()
