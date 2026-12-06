# StockWise — Panduan model dan penggunaan

StockWise menganalisis kondisi persediaan Polypropylene (PP), bukan mengoptimalkan atau menjalankan pengadaan. Data awal adalah contoh dari program asli. Hasil hanya berlaku pada input dan aturan model. Ambang prototipe belum memiliki rujukan pakar atau literatur yang tercatat; validasi diperlukan sebelum pemakaian operasional.

## Penggunaan

Buka Analisis Persediaan, isi stok, reorder point, kebutuhan harian, perubahan permintaan, lead time, utilisasi gudang dan dua status pemasok. Tekan Analisis kondisi stok. Hasil terdiri dari status, perbandingan stok dan reorder point, cakupan stok dan lead time, faktor penentu serta tindak lanjut evaluasi. Simulasi kecukupan dihitung otomatis di backend jika relevan; bukan rekomendasi jumlah pesanan.

## Dasar aturan

Aturan R01–R10 dan ambang dipertahankan dari kode awal. Stok di bawah reorder point menggunakan < (bukan <=), lead time panjang >14 hari, gudang hampir penuh >85%, permintaan meningkat >0%. Cakupan stok = stok / kebutuhan harian. Risiko stockout ketika cakupan < lead time. Model menampilkan tiga kelompok status: kritis, perlu perhatian (menggabungkan status internal mendesak dan perlu pengadaan), aman menurut model (terkendali). Tidak ada perubahan klasifikasi internal.

| Aturan | Jika | Maka |
|---|---|---|
| R01 | Stok di bawah ROP | Perlu pengadaan ulang |
| R02 | Perlu pengadaan ulang dan permintaan meningkat | Evaluasi jumlah pesanan |
| R03 | Perlu pengadaan ulang dan lead time panjang | Pengadaan mendesak |
| R04 | Evaluasi jumlah pesanan dan gudang hampir penuh | Evaluasi kapasitas gudang |
| R05 | Pengadaan mendesak, pemasok utama tidak tersedia, alternatif tersedia | Gunakan pemasok alternatif |
| R06 | Evaluasi jumlah pesanan dan pengadaan mendesak | Persetujuan manajer |
| R07 | Cakupan stok lebih pendek daripada lead time | Risiko stockout |
| R08 | Perlu pengadaan ulang, pemasok utama dan alternatif tidak tersedia | Eskalasi pemasok |
| R09 | Risiko stockout | Perlu pengadaan ulang dan pengadaan mendesak |
| R10 | Pengadaan mendesak dan pemasok utama tersedia | Konfirmasi pemasok utama |

## Contoh penelusuran (untuk demonstrasi akademik)

Pada data contoh: stok 120 ton, ROP 200 ton, kebutuhan 15 ton/hari, perubahan permintaan 15%, lead time 21 hari, utilisasi 90%, pemasok utama tidak tersedia dan alternatif tersedia. Cakupan stok = 8 hari, selisih = 13 hari. R01 aktif karena stok di bawah ROP; R02 dan R03 kemudian aktif dari fakta pengadaan ulang; R04, R05 dan R06 menyusul; R07 menetapkan risiko stockout, lalu R09 memperkuat fakta pengadaan mendesak. R08 dan R10 tidak aktif. Hasil: KRITIS. Mesin menyimpan conflict set dan working memory per langkah di backend; rincian dapat dilihat dengan menjalankan fungsi analyze pada engine.py.

## Instalasi / deployment

Unggah file utama `Project Aplikasi Kecerdasan  Buatan.py` (dua spasi antara Kecerdasan dan Buatan), engine.py, knowledge_base.json, PANDUAN.md dan requirements.txt ke root repo GitHub. Nama file utama mengikuti URL repo asli; bila pengaturan Streamlit menggunakan nama berbeda, sesuaikan Main file path atau ganti isi file entrypoint yang aktif. Jangan hanya menimpa app (2).py yang merupakan potongan kode.

Lokal: `pip install -r requirements.txt`, lalu `streamlit run "Project Aplikasi Kecerdasan  Buatan.py"`. Tes backend: `python test_engine.py`.

Sumber kode: repository pengguna https://github.com/Fahriansyahz/StockWise. Ini bukan bukti validasi ilmiah aturan atau ambangnya.

## StockWise Assistant

Menu StockWise Assistant dan tombol pada hasil analisis membuka percakapan berbasis aturan. Ketik pertanyaan atau pilih saran pertanyaan. Asisten menggunakan hasil `analyze` terakhir, termasuk fakta awal, status, rekomendasi, jejak aturan, dan skenario internal. Contoh: "Mengapa stok kritis?", "Berapa hari stok bertahan?", "Apa tindak lanjut?", "Mengapa lead time diperlukan?", "Bagaimana agar stok kembali aman?", "Apa aturan yang aktif?". Pengenalan pertanyaan menggunakan pola kata/frasa, bukan model generatif; pertanyaan di luar cakupan mendapat jawaban batasan. Asisten tidak mengubah data, membuat keputusan baru, atau menghitung pesanan optimal. Riwayat chat hanya tersimpan di sesi dan direset setelah analisis baru. Tidak memerlukan API key atau dependensi tambahan. Unggah juga `assistant.py` ke root repository; tes dengan `python -m unittest -v`. 
