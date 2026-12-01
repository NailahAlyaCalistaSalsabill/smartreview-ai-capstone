# SmartReview AI: Asisten Komplain Pelanggan

Aplikasi web berbasis **Streamlit**, **Google GenAI SDK**, dan **Pydantic** untuk menganalisis ulasan atau komplain pelanggan secara terstruktur, melakukan sanitasi PII otomatis, serta menyusun draf balasan sesuai SOP toko—dilengkapi **Mode Cadangan Lokal (*Fallback Mode*)** agar tetap berjalan saat layanan API mengalami kendala (`503`) atau API Key tidak diisi.

## Fitur Utama
- **Analisis Terstruktur (`Pydantic`)**: Menghasilkan `sentimen`, `kategori`, `urgensi`, `ringkasan_masalah`, dan `draf_balasan`.
- **Acuan SOP Toko & *Few-Shot Prompting***: Menyesuaikan draf balasan dengan kebijakan retur (maksimal 7 hari & video *unboxing*), *refund* dana, pelacakan resi, dan kode voucher `MAAF15` untuk urgensi tinggi.
- **Sanitasi PII Otomatis**: Menyensor nomor HP (`[NO_HP_DISENSOR]`) dan email (`[EMAIL_DISENSOR]`) sebelum diproses secara *stateless*.
- **Mode Cadangan Lokal (`analisis_cadangan`)**: Otomatis aktif jika terjadi *error* pada pemanggilan API atau API Key dikosongkan.

## Struktur Proyek
- `app.py` — Aplikasi utama Streamlit, sanitasi PII, integrasi GenAI SDK, dan mode cadangan lokal.
- `requirements.txt` — Daftar dependensi Python.
- `README.md` — Dokumentasi proyek dan tautan luaran.

## Cara Menjalankan di Lokal
1. Pasang dependensi:
   ```bash
   pip install -r requirements.txt