# StockWise

StockWise membantu mengecek persediaan bahan baku Polypropylene (PP). Masukkan stok, pemakaian harian, batas pesan ulang, dan kondisi pemasok untuk melihat risiko kekurangan serta tindak lanjut yang bisa dipertimbangkan.

Status persediaan dihitung dengan 10 aturan *forward chaining*. Di halaman **Tanya StockWise**, mode **Persediaan** menjelaskan hasil tersebut. Mode **Umum** menggunakan OpenAI jika API sudah dikonfigurasi. Mode **Otomatis** memilih jalur berdasarkan topik pertanyaan.

## Menjalankan di komputer sendiri

```sh
python -m pip install -r requirements.txt
streamlit run "Project Aplikasi Kecerdasan  Buatan.py"
python -m unittest discover -v
```

## Streamlit Community Cloud

Gunakan aplikasi yang terhubung ke `Fahriansyahz/StockWise` pada branch `main`. Pada **Main file path**, gunakan `Project Aplikasi Kecerdasan  Buatan.py` dengan dua spasi sebelum `Buatan.py`.

Agar mode **Umum** tersedia, isi **Settings → Secrets** dengan konfigurasi berikut. Simpan nilai API key hanya di Secrets.

```toml
OPENAI_API_KEY = "isi-dengan-kunci-proyek"
OPENAI_MODEL = "gpt-4.1-mini"
```

## Struktur proyek

- `engine.py` dan `knowledge_base.json` menghitung status dan saran persediaan.
- `assistant.py` menjawab pertanyaan berdasarkan aturan dan data analisis.
- `general_ai.py` memilih jalur jawaban dan menghubungi layanan OpenAI untuk pertanyaan umum.
- `assets/` menyimpan CSS dan [foto gudang dari Unsplash](https://images.unsplash.com/photo-1553413077-190dd305871c).
- `.agents/skills/stockwise/SKILL.md` berisi panduan kerja untuk pemeliharaan StockWise.
