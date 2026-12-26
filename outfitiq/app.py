import json, time, cv2, av, numpy as np, streamlit as st
from streamlit_webrtc import webrtc_streamer, VideoProcessorBase
import db, matcher
from auto import AutoCapture
import batch
from color import PALETTE, analyze, center_box, white_gains

KAT = ["Atasan", "Bawahan", "Dress", "Outer", "Hijab", "Sepatu", "Tas", "Aksesori"]
MOTIF = ["Polos", "Garis", "Kotak-kotak", "Floral", "Geometris", "Abstrak", "Lainnya"]
GAYA = ["Casual", "Smart Casual", "Formal", "Elegant", "Minimalist", "Streetwear", "Feminine", "Classic", "Sporty"]
ACARA = {"Bebas": None, "Olahraga": 1, "Hangout": 1, "Kuliah": 2, "Kencan": 3, "Seminar": 4,
         "Presentasi": 4, "Pesta": 4, "Wawancara kerja": 5, "Pernikahan": 5, "Acara formal": 5}
st.set_page_config("OUTFITIQ", layout="wide")

class Camera(VideoProcessorBase):
    frame = None
    def __init__(self):
        self.auto = AutoCapture()

    def recv(self, f):
        img = cv2.flip(f.to_ndarray(format="bgr24"), 1)  # balik arah cermin
        self.frame = img.copy()
        status = self.auto.update(self.frame, time.time())
        x, y, w, h = center_box(img)
        salah = status in ("TERLALU DEKAT", "TERLALU JAUH")
        warna = (0, 0, 255) if salah else (235, 245, 250)
        cv2.rectangle(img, (x, y), (x + w, y + h), warna, 2)
        cv2.putText(img, status, (x + 8, y + 30), cv2.FONT_HERSHEY_SIMPLEX, .8, warna, 2)
        return av.VideoFrame.from_ndarray(img, format="bgr24")

def decode(file):
    return cv2.imdecode(np.frombuffer(file.getvalue(), np.uint8), cv2.IMREAD_COLOR)

def beep(teks):
    st.html(f"""<script>/* {time.time()} */
    const c = window.oiqAudio || (window.oiqAudio = new AudioContext()); c.resume();
    const o = c.createOscillator(); o.frequency.value = 880; o.connect(c.destination);
    o.start(); o.stop(c.currentTime + .15);
    const u = new SpeechSynthesisUtterance("{teks}"); u.lang = "id-ID";
    speechSynthesis.cancel(); speechSynthesis.speak(u);
    </script>""", unsafe_allow_javascript=True)

@st.fragment(run_every=0.25)
def watch(ctx):
    cam = ctx.video_processor
    if not cam: return
    a = cam.auto
    if a.shot is not None and "shot" not in st.session_state:
        st.session_state.shot, a.shot = a.shot, None
        st.rerun()
    if a.status in ("TERLALU DEKAT", "TERLALU JAUH"):
        st.error(a.status.capitalize())
        if time.time() - st.session_state.get("last_beep", 0) > 2.5:
            st.session_state.last_beep = time.time()
            beep(a.status.capitalize())
    else:
        st.info(a.status.capitalize())
def scanner():
    st.write("Posisikan satu pakaian di dalam kotak, dengan latar polos yang warnanya berbeda.")
    left, right = st.columns(2)
    with left:
        ctx = webrtc_streamer(key="cam", video_processor_factory=Camera, async_processing=True,
              media_stream_constraints={"video": {"width": 640, "frameRate": 20}, "audio": False})
        frame = ctx.video_processor.frame if ctx.video_processor else None
        if st.button("Rekam latar kosong", type="primary"):
            if frame is None: st.warning("Kamera belum aktif. Tekan START dulu.")
            else: ctx.video_processor.auto.set_background(frame)
        watch(ctx)
        if st.button("Kalibrasi dengan kertas putih"):
            if frame is None: st.warning("Kamera belum aktif.")
            else:
                st.session_state.gains = white_gains(frame); st.success("Kalibrasi tersimpan.")
        up = st.file_uploader("Atau unggah foto", ["jpg", "jpeg", "png"])
        if up and st.button("Analisis foto"):
            st.session_state.shot = decode(up)
    shot = st.session_state.get("shot")
    if shot is None: return
    crop, colors = analyze(shot, st.session_state.get("gains"))
    name, hexv, _, dist = colors[0]
    with right:
        if st.button("Buang hasil"):
            del st.session_state.shot
            st.rerun()
        st.image(crop, channels="BGR", width=220)
        sure = "cukup dekat" if dist < 5 else "perkiraan, mohon periksa"
        st.write(f"Warna terbaca: **{name}** `{hexv}` ({sure})")
        for n2, h2, p, _ in colors[1:]:
            st.caption(f"Warna sekunder: {n2} {h2}, {p:.0%}")
        kat = st.selectbox("Kategori", KAT, KAT.index(batch.guess(crop)[0]))
        warna = st.selectbox("Koreksi warna", list(PALETTE), index=list(PALETTE).index(name))
        if warna != name: hexv = PALETTE[warna]
        motif = st.selectbox("Motif", MOTIF)
        gaya = st.selectbox("Gaya", GAYA)
        form = st.slider("Formalitas (1 santai, 5 resmi)", 1, 5, 2)
        nama = st.text_input("Nama", f"{kat} {warna}")
        dup = db.duplicate(crop, kat, hexv)
        ok = st.checkbox(f"Mirip dengan “{dup}”. Tetap simpan") if dup else True
        if st.button("Simpan ke lemari", disabled=not ok):
            db.add(crop, nama=nama, kategori=kat, warna=warna, warna2=", ".join(c[0] for c in colors[1:]),
                   hex=hexv, motif=motif, gaya=gaya, formalitas=form)
            del st.session_state.shot
            st.toast("Tersimpan"); st.rerun()

def show(its):
    for col, i in zip(st.columns(6), its):
        col.image(db.image(i), width="stretch")
        col.caption(f"{i['nama']} ({i['kategori']}, {i['warna']})")

def wardrobe():
    data = db.items()
    a, b, c = st.columns(3)
    cari = a.text_input("Cari nama").lower()
    kat = b.selectbox("Kategori", ["Semua"] + KAT)
    warna = c.selectbox("Warna", ["Semua"] + sorted({i["warna"] for i in data}))
    if not data: st.info("Lemari masih kosong. Mulai dari Pindai.")
    for i in data:
        if cari not in i["nama"].lower() or kat not in ("Semua", i["kategori"]) or warna not in ("Semua", i["warna"]):
            continue
        with st.expander(f"{i['nama']} | {i['kategori']} | {i['warna']}"):
            st.image(db.image(i), width=180)
            nama = st.text_input("Nama", i["nama"], key=f"n{i['id']}")
            k = st.selectbox("Kategori", KAT, KAT.index(i["kategori"]), key=f"k{i['id']}")
            w = st.selectbox("Warna", list(PALETTE), list(PALETTE).index(i["warna"]), key=f"w{i['id']}")
            if st.button("Simpan perubahan", key=f"s{i['id']}"):
                hx = PALETTE[w] if w != i["warna"] else i["hex"]
                db.q("UPDATE item SET nama=?,kategori=?,warna=?,hex=? WHERE id=?", (nama, k, w, hx, i["id"]))
                st.rerun()
            if st.button("Hapus", key=f"d{i['id']}"):
                db.delete(i); st.rerun()

def matching():
    a, b = st.columns(2)
    acara = a.selectbox("Acara", list(ACARA))
    gaya = b.selectbox("Gaya", ["Bebas"] + GAYA)
    res = matcher.recommend(db.items(), ACARA[acara], None if gaya == "Bebas" else gaya)
    if not res: st.info("Tambahkan minimal satu atasan dan satu bawahan, atau satu dress.")
    for n, r in enumerate(res):
        st.subheader(f"Pilihan {n + 1}: skor {r['score']}/100")
        show(r["items"]); st.write(r["why"])
        nama = st.text_input("Nama outfit", f"Outfit {acara} {n + 1}", key=f"o{n}")
        if st.button("Simpan outfit", key=f"so{n}"):
            db.save_outfit(nama, r["items"], r["score"]); st.toast("Outfit tersimpan")

def saved():
    by_id = {i["id"]: i for i in db.items()}
    rows = db.q("SELECT * FROM outfit ORDER BY id DESC")
    if not rows: st.info("Belum ada outfit tersimpan.")
    for o in rows:
        ids = json.loads(o["item_ids"])
        st.subheader(f"{o['nama']} (skor {o['skor']})")
        show([by_id[x] for x in ids if x in by_id])
        if any(x not in by_id for x in ids): st.caption("Sebagian item sudah dihapus dari lemari.")
        if st.button("Hapus outfit", key=f"x{o['id']}"):
            db.q("DELETE FROM outfit WHERE id=?", (o["id"],)); st.rerun()

def dashboard():
    data = db.items()
    a, b, c = st.columns(3)
    a.metric("Total pakaian", len(data))
    b.metric("Outfit tersimpan", len(db.q("SELECT id FROM outfit")))
    c.metric("Baru (7 hari)", len(db.q("SELECT id FROM item WHERE dibuat >= datetime('now','-7 day')")))
    if not data: st.info("Lemari masih kosong. Mulai dari Pindai.")
    for judul, key in (("Per kategori", "kategori"), ("Per warna", "warna")):
        if data:
            st.subheader(judul)
            vals = [i[key] for i in data]
            st.bar_chart(
                         {"nama": list(set(vals)), "jumlah": [vals.count(v) for v in set(vals)]}, x="nama", y="jumlah")

PAGES = {"Dashboard": dashboard, "Pindai": scanner, "Unggah banyak": batch.page, "Lemari": wardrobe,
         "Padukan outfit": matching, "Outfit tersimpan": saved}
page = st.sidebar.radio("OUTFITIQ", list(PAGES))
st.title(page)
PAGES[page]()
