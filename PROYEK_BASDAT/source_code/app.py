import streamlit as st
from utils.db import run_query

st.set_page_config(
    page_title="Database Analytics Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Sistem Analitik & Dashboard Interaktif Basis Data")
st.markdown(
    "Aplikasi analitik interaktif berbasis **Python**, **SQL**, dan **Streamlit** "
    "untuk mengeksplorasi performa penjualan pada database relasional **Chinook** dan **ClassicModels**."
)

st.divider()

# Identitas Pengembang
with st.container(border=True):
    st.subheader("👩‍💻 Identitas Pengembang")
    st.caption("**Program Studi:** S1 Statistika - FMIPA UNY")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("**1. Anindya Rahmadhani**")
        st.write("NIM: `25031030014`")
        
    with col2:
        st.markdown("**2. Diajeng Siti Ajijah**")
        st.write("NIM: `25031030060`")
        
    with col3:
        st.markdown("**3. Sarmudion Efendi**")
        st.write("NIM: `25031030061`")
        
    with col4:
        st.markdown("**4. Yemima Tesafany**")
        st.write("NIM: `25031030069`")

st.subheader("🗄️ Ringkasan & Status Koneksi Database")
col1, col2 = st.columns(2)

# Kartu Database 1: Chinook
with col1:
    with st.container(border=True):
        st.markdown("### 🎵 1. Database Chinook")
        st.write(
            "Merepresentasikan operasional toko media musik digital, mencakup data "
            "pelanggan, transaksi invoice, katalog lagu, album, artis, genre, hingga agen penjualan."
        )
        try:
            df_ch = run_query(
                "chinook",
                """
                SELECT 
                    SUM(Total) AS total_pendapatan,
                    COUNT(InvoiceId) AS total_transaksi,
                    COUNT(DISTINCT CustomerId) AS total_pelanggan
                FROM invoice
                """,
            ).iloc[0]
            st.success("Status Koneksi: Terhubung ke MySQL (`chinook`)")
            m1, m2, m3 = st.columns(3)
            m1.metric("Pendapatan", f"${df_ch['total_pendapatan']:,.2f}")
            m2.metric("Transaksi", f"{int(df_ch['total_transaksi']):,}")
            m3.metric("Pelanggan", f"{int(df_ch['total_pelanggan']):,}")
        except Exception as e:
            st.error(f"Gagal terhubung ke Chinook: {e}")

        st.page_link("pages/1_Chinook.py", label="Buka Dashboard Chinook →", icon="🎵")

# Kartu Database 2: ClassicModels
with col2:
    with st.container(border=True):
        st.markdown("### 🚗 2. Database ClassicModels")
        st.write(
            "Merepresentasikan distribusi skala model kendaraan klasik (B2B), mencakup data "
            "lini produk, pesanan, detail pengiriman, pembayaran pelanggan, serta kinerja kantor cabang."
        )
        try:
            df_cm = run_query(
                "classicmodels",
                """
                SELECT 
                    (SELECT COUNT(*) FROM orders) AS total_order,
                    (SELECT COUNT(*) FROM customers) AS total_pelanggan,
                    (SELECT ROUND(SUM(amount), 2) FROM payments) AS total_pembayaran
                """,
            ).iloc[0]
            st.success("Status Koneksi: Terhubung ke MySQL (`classicmodels`)")
            m1, m2, m3 = st.columns(3)
            m1.metric("Pembayaran", f"${df_cm['total_pembayaran']:,.2f}")
            m2.metric("Total Order", f"{int(df_cm['total_order']):,}")
            m3.metric("Pelanggan", f"{int(df_cm['total_pelanggan']):,}")
        except Exception as e:
            st.error(f"Gagal terhubung ke ClassicModels: {e}")

        st.page_link("pages/2_Classicmodels.py", label="Buka Dashboard ClassicModels →", icon="🚗")