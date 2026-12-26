# OUTFITIQ (versi inti)

## Menjalankan (Windows, Python 3.12)
1. Ekstrak ZIP, buka folder `outfitiq`, ketik `cmd` di bilah alamat, Enter.
2. `python -m venv venv`
3. `venv\Scripts\activate`   (Mac/Linux: `source venv/bin/activate`)
4. `pip install -r requirements.txt`
5. `streamlit run app.py`
6. Buka http://localhost:8501, menu Pindai, tekan START, izinkan kamera.
7. Kosongkan area di depan kamera, tekan Rekam latar kosong, lalu tunjukkan pakaian (digantung lebih baik). Diam 1 detik, gambar terambil otomatis. Nyalakan volume.

Rekam ulang latar jika kamera digeser atau cahaya berubah.

## Masalah umum
- Kamera tidak muncul: izinkan kamera di browser, tutup Zoom/Meet, atau pakai unggah foto.
- Warna meleset: kalibrasi dengan kertas putih, gunakan cahaya merata, atau koreksi manual.
- Latar ikut terbaca: pakai latar polos yang warnanya berbeda dari pakaian.

Data tersimpan di folder `data/` (cadangkan folder ini).

## Belum ada
Deteksi kategori dan motif otomatis (butuh model fashion), pengukuran FPS/CPU/RAM.
Webcam belum diuji dengan kamera asli.
