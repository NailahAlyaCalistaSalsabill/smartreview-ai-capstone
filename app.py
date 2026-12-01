import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import json
import time
import re

st.set_page_config(page_title="SmartReview AI - Capstone GenAI", page_icon="🤖", layout="centered")
st.title("SmartReview AI: Asisten Komplain Pelanggan")
st.caption("Capstone Project Generative AI — Integrasi RAG, Few-Shot Prompting & Structured Output")

SOP_TOKO = """
KEBIJAKAN RESMI TOKO:
1. Retur/Tukar Barang: Berlaku maksimal 7 hari setelah barang diterima, wajib menyertakan video unboxing.
2. Refund Dana: Hanya berlaku jika stok pengganti kosong, diproses 2x24 jam kerja.
3. Keterlambatan Ekspedisi: Di luar kendali toko, namun admin wajib membantu melacak resi ke pihak kurir.
4. Voucher Kompensasi: Diberikan voucher diskon Rp15.000 (kode: MAAF15) khusus untuk komplain dengan urgensi TINGGI akibat kesalahan toko.
"""

class HasilAnalisis(BaseModel):
    sentimen: str = Field(description="Positif, Netral, atau Negatif")
    kategori: str = Field(description="Produk Rusak, Pengiriman, Pelayanan, atau Lainnya")
    urgensi: str = Field(description="Rendah, Sedang, atau Tinggi")
    ringkasan_masalah: str = Field(description="Ringkasan inti keluhan dalam 1 kalimat")
    draf_balasan: str = Field(description="Balasan sopan kepada pelanggan sesuai SOP toko")

def sanitasi_pii(teks):
    teks = re.sub(r'\b08\d{8,11}\b', '[NO_HP_DISENSOR]', teks)
    teks = re.sub(r'\S+@\S+', '[EMAIL_DISENSOR]', teks)
    return teks

def analisis_cadangan(teks_bersih):
    t = teks_bersih.lower()
    if any(k in t for k in ["rusak", "salah", "ukuran", "cacat", "kurang", "bocor", "pecah"]):
        kategori = "Produk Rusak"
        urgensi = "Tinggi" if any(k in t for k in ["besok", "segera", "penting", "parah", "kecewa"]) else "Sedang"
        ringkasan = "Pelanggan mengeluhkan ketidaksesuaian ukuran atau kondisi produk yang diterima."
        voucher = " Sebagai permohonan maaf, silakan gunakan kode voucher MAAF15 untuk pesanan berikutnya." if urgensi == "Tinggi" else ""
        balasan = (
            "Halo Kak, mohon maaf atas ketidaknyamanannya. Kakak bisa mengajukan retur atau tukar barang "
            "maksimal 7 hari setelah barang diterima dengan menyertakan video unboxing ya." + voucher
        )
    elif any(k in t for k in ["kirim", "paket", "sampai", "lama", "resi", "ekspedisi", "kurir", "terlambat"]):
        kategori = "Pengiriman"
        urgensi = "Tinggi" if any(k in t for k in ["besok", "segera", "lama banget", "belum sampai"]) else "Sedang"
        ringkasan = "Pelanggan menanyakan atau mengeluhkan keterlambatan proses pengiriman paket."
        balasan = (
            "Halo Kak, terima kasih sudah menghubungi kami. Terkait pengiriman, admin siap membantu melacak "
            "status resi ke pihak ekspedisi agar paket Kakak bisa segera terpantau."
        )
    elif any(k in t for k in ["refund", "dana", "uang", "kembali"]):
        kategori = "Pelayanan"
        urgensi = "Sedang"
        ringkasan = "Pelanggan mengajukan pertanyaan atau proses pengembalian dana."
        balasan = (
            "Halo Kak, refund dana berlaku apabila stok pengganti kosong dan diproses maksimal 2x24 jam kerja. "
            "Tim kami siap membantu pengecekan detail pesanan Kakak ya."
        )
    else:
        kategori = "Lainnya"
        urgensi = "Rendah"
        ringkasan = "Pelanggan menyampaikan ulasan atau pertanyaan umum terkait layanan toko."
        balasan = (
            "Halo Kak, terima kasih atas ulasan dan masukannya. Tim kami siap membantu jika ada hal lain "
            "yang ingin ditanyakan terkait pesanan Kakak."
        )

    sentimen = "Negatif" if any(k in t for k in ["rusak", "salah", "lama", "kecewa", "parah", "belum sampai", "komplain"]) else "Netral"
    return {
        "sentimen": sentimen,
        "kategori": kategori,
        "urgensi": urgensi,
        "ringkasan_masalah": ringkasan,
        "draf_balasan": balasan,
    }

with st.sidebar:
    st.header("Pengaturan & Keamanan")
    api_key = st.text_input("Masukkan Gemini API Key:", type="password")
    st.info("**Keamanan & Privasi:** Data input pelanggan otomatis disanitasi dan tidak disimpan secara permanen (Stateless).")
    with st.expander("Lihat Dokumen SOP (Konteks RAG)"):
        st.text(SOP_TOKO)

ulasan_input = st.text_area(
    "Masukkan Ulasan / Komplain Pelanggan:",
    placeholder="Contoh: Paket saya sudah 5 hari belum sampai, padahal butuh cepat. Tolong dicek!",
    height=120
)

if st.button("Analisis & Buat Balasan", type="primary"):
    if not ulasan_input.strip():
        st.warning("Silakan masukkan teks ulasan terlebih dahulu.")
    else:
        start_time = time.time()
        teks_bersih = sanitasi_pii(ulasan_input)
        mode_cadangan = False
        hasil = None
        usage = None

        if api_key.strip():
            try:
                client = genai.Client(api_key=api_key.strip())
                instruksi_sistem = f"""
                Anda adalah Customer Service AI profesional. Analisis ulasan pelanggan berdasarkan SOP berikut:
                {SOP_TOKO}

                Contoh gaya bahasa balasan (Few-Shot):
                - Keluhan: "Baju yang dikirim ukurannya salah, saya pesan L yang datang S."
                - Balasan: "Halo Kak, mohon maaf atas ketidaknyamanannya. Kakak bisa mengajukan penukaran ukuran maksimal 7 hari sejak barang diterima dengan melampirkan video unboxing ya. Sebagai permohonan maaf, silakan gunakan kode voucher MAAF15 untuk pesanan berikutnya."
                """
                response = client.models.generate_content(
                    model="gemini-3.8-flash",
                    contents=f"Analisis ulasan pelanggan berikut: '{teks_bersih}'",
                    config=types.GenerateContentConfig(
                        system_instruction=instruksi_sistem,
                        response_mime_type="application/json",
                        response_schema=HasilAnalisis,
                        temperature=0.2,
                    ),
                )
                hasil = json.loads(response.text)
                usage = response.usage_metadata
            except Exception:
                mode_cadangan = True
                hasil = analisis_cadangan(teks_bersih)
        else:
            mode_cadangan = True
            hasil = analisis_cadangan(teks_bersih)

        latency = round(time.time() - start_time, 2)

        if mode_cadangan:
            st.info("Menjalankan **Mode Cadangan Lokal (Fallback)** karena API Key kosong atau layanan model sedang sibuk (`503`).")
        else:
            st.success(f"Analisis Selesai dalam {latency} detik!")

        col1, col2, col3 = st.columns(3)
        col1.metric("Sentimen", hasil["sentimen"])
        col2.metric("Kategori", hasil["kategori"])
        col3.metric("Urgensi", hasil["urgensi"])

        st.subheader("Ringkasan Masalah")
        st.write(hasil["ringkasan_masalah"])

        st.subheader("Draf Balasan Siap Kirim")
        st.text_area("Salin balasan ini:", value=hasil["draf_balasan"], height=120)

        with st.expander("Metrik Evaluasi & Estimasi Biaya (Modul 10-13)"):
            st.write(f"- **Latensi Respons:** {latency} detik")
            if usage and usage.prompt_token_count is not None and usage.candidates_token_count is not None:
                input_tok = usage.prompt_token_count
                output_tok = usage.candidates_token_count
                estimasi_biaya_usd = (input_tok * 0.075 / 1_000_000) + (output_tok * 0.30 / 1_000_000)
                st.write(f"- **Penggunaan Token:** {input_tok} input tokens | {output_tok} output tokens")
                st.write(f"- **Estimasi Biaya per Request:** ${estimasi_biaya_usd:.6f} USD")
            else:
                st.write("- **Penggunaan Token:** 0 tokens (Mode Cadangan Lokal)")
                st.write("- **Estimasi Biaya per Request:** $0.000000 USD")