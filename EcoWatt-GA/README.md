# EcoWatt GA — Versi Bahasa Mudah

Website pengatur jam pemakaian perangkat listrik rumah. Pengguna memasukkan nama alat, Watt, lama pemakaian, jam biasa dipakai, serta batas jam mulai. Algoritma Genetika mencoba menggeser jam perangkat fleksibel untuk menekan beban puncak.

## Menjalankan

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Masuk ke folder `EcoWatt-GA` yang berisi `app.py` dulu sebelum menjalankan perintah.

## Cara menggunakan
1. Edit empat baris contoh alat sesuai kondisi rumahmu. Daya Watt dapat dilihat dari label alat.
2. Isi jam dalam angka 0–23, misalnya 8 untuk 08.00.
3. Atur batas daya rumah di sidebar. Pengaturan lanjutan boleh dibiarkan.
4. Klik **Cari jadwal listrik yang lebih baik**.
5. Baca rekomendasi jam, grafik, dan unduh hasil jika diperlukan.

Angka awal adalah contoh yang harus diganti pengguna, bukan data pengukuran rumah. Ini **bukan IoT real-time**. Menurunkan beban puncak tidak selalu mengurangi total energi atau biaya listrik.
