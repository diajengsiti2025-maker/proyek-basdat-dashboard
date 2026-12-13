import plotly.express as px
import streamlit as st
from utils.db import run_query

st.set_page_config(page_title="Dashboard Chinook", page_icon="🎵", layout="wide")

st.title("🎵 Dashboard Analisis Penjualan Media Digital (Chinook)")
st.caption("Evaluasi tren pendapatan, preferensi genre & artis, sebaran pasar geografis, serta kinerja agen penjualan.")

# --- SIDEBAR FILTER INTERAKTIF ---
st.sidebar.header("🔍 Filter Data Chinook")

df_tahun = run_query("chinook", "SELECT DISTINCT YEAR(InvoiceDate) AS Tahun FROM invoice ORDER BY Tahun DESC")
df_negara = run_query("chinook", "SELECT DISTINCT Country AS Negara FROM customer WHERE Country IS NOT NULL ORDER BY Negara ASC")

opsi_tahun = ["Semua Tahun"] + df_tahun["Tahun"].astype(str).tolist()
pilih_tahun = st.sidebar.selectbox("Tahun Transaksi", opsi_tahun)
pilih_negara = st.sidebar.multiselect("Negara Pelanggan", df_negara["Negara"].tolist())

# Menyusun kondisi WHERE dinamis yang aman
kondisi = []
params = {}

if pilih_tahun != "Semua Tahun":
    kondisi.append("YEAR(i.InvoiceDate) = :tahun")
    params["tahun"] = int(pilih_tahun)

if pilih_negara:
    placeholders = ", ".join([f":neg_{idx}" for idx in range(len(pilih_negara))])
    kondisi.append(f"c.Country IN ({placeholders})")
    for idx, neg in enumerate(pilih_negara):
        params[f"neg_{idx}"] = neg

where_clause = f"WHERE {' AND '.join(kondisi)}" if kondisi else ""

# --- BAGIAN 1: KPI UTAMA ---
query_kpi = f"""
SELECT 
    COALESCE(SUM(i.Total), 0) AS TotalPendapatan,
    COUNT(DISTINCT i.InvoiceId) AS TotalTransaksi,
    COALESCE(ROUND(AVG(i.Total), 2), 0) AS RataRataTransaksi,
    COUNT(DISTINCT i.CustomerId) AS TotalPelangganAktif
FROM invoice i
INNER JOIN customer c ON i.CustomerId = c.CustomerId
{where_clause}
"""
kpi = run_query("chinook", query_kpi, params).iloc[0]

query_lagu = f"""
SELECT COALESCE(SUM(il.Quantity), 0) AS TotalLaguTerjual
FROM invoiceline il
INNER JOIN invoice i ON il.InvoiceId = i.InvoiceId
INNER JOIN customer c ON i.CustomerId = c.CustomerId
{where_clause}
"""
total_lagu = run_query("chinook", query_lagu, params).iloc[0]["TotalLaguTerjual"]

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Pendapatan", f"${kpi['TotalPendapatan']:,.2f}")
k2.metric("Total Transaksi (Invoice)", f"{int(kpi['TotalTransaksi']):,}")
k3.metric("Total Lagu Terjual", f"{int(total_lagu):,} Track")
k4.metric("Rata-rata Nilai Transaksi", f"${kpi['RataRataTransaksi']:,.2f}")

st.divider()

# --- BAGIAN 2: VISUALISASI TREN & GENRE ---
col_g1, col_g2 = st.columns(2)

with col_g1:
    st.subheader("📈 Tren Pendapatan Penjualan per Bulan")
    q_tren = f"""
    SELECT 
        DATE_FORMAT(i.InvoiceDate, '%Y-%m') AS PeriodeBulan,
        COUNT(i.InvoiceId) AS JumlahInvoice,
        SUM(i.Total) AS TotalPendapatan
    FROM invoice i
    INNER JOIN customer c ON i.CustomerId = c.CustomerId
    {where_clause}
    GROUP BY PeriodeBulan
    ORDER BY PeriodeBulan ASC
    """
    df_tren = run_query("chinook", q_tren, params)
    fig_tren = px.line(
        df_tren,
        x="PeriodeBulan",
        y="TotalPendapatan",
        markers=True,
        labels={"PeriodeBulan": "Periode Bulan", "TotalPendapatan": "Pendapatan ($)"},
    )
    st.plotly_chart(fig_tren, use_container_width=True)

with col_g2:
    st.subheader("🎸 Top 10 Genre Musik Terlaris")
    q_genre = f"""
    SELECT 
        g.Name AS Genre,
        SUM(il.Quantity) AS JumlahLaguTerjual,
        SUM(il.UnitPrice * il.Quantity) AS TotalPendapatan
    FROM genre g
    INNER JOIN track t ON g.GenreId = t.GenreId
    INNER JOIN invoiceline il ON t.TrackId = il.TrackId
    INNER JOIN invoice i ON il.InvoiceId = i.InvoiceId
    INNER JOIN customer c ON i.CustomerId = c.CustomerId
    {where_clause}
    GROUP BY g.GenreId, g.Name
    ORDER BY TotalPendapatan DESC
    LIMIT 10
    """
    df_genre = run_query("chinook", q_genre, params)
    fig_genre = px.bar(
        df_genre,
        x="TotalPendapatan",
        y="Genre",
        orientation="h",
        color="TotalPendapatan",
        color_continuous_scale="Blues",
        labels={"TotalPendapatan": "Total Pendapatan ($)", "Genre": "Genre Musik"},
    )
    fig_genre.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False)
    st.plotly_chart(fig_genre, use_container_width=True)

# --- BAGIAN 3: SEBARAN NEGARA & FORMAT MEDIA ---
col_g3, col_g4 = st.columns(2)

with col_g3:
    st.subheader("🌍 Distribusi Pendapatan per Negara")
    # Threshold HAVING disesuaikan otomatis saat filter aktif agar grafik tetap informatif
    min_belanja = 40 if (pilih_tahun == "Semua Tahun" and not pilih_negara) else 0
    params_negara = {**params, "min_belanja": min_belanja}
    q_negara = f"""
    SELECT 
        c.Country AS Negara,
        COUNT(DISTINCT c.CustomerId) AS JumlahPelanggan,
        COUNT(i.InvoiceId) AS JumlahTransaksi,
        SUM(i.Total) AS TotalPendapatan
    FROM customer c
    INNER JOIN invoice i ON c.CustomerId = i.CustomerId
    {where_clause}
    GROUP BY c.Country
    HAVING SUM(i.Total) > :min_belanja
    ORDER BY TotalPendapatan DESC
    """
    df_neg_chart = run_query("chinook", q_negara, params_negara)
    fig_negara = px.bar(
        df_neg_chart,
        x="Negara",
        y="TotalPendapatan",
        hover_data=["JumlahPelanggan", "JumlahTransaksi"],
        labels={"Negara": "Negara", "TotalPendapatan": "Pendapatan ($)"},
    )
    st.plotly_chart(fig_negara, use_container_width=True)

with col_g4:
    st.subheader("💿 Proporsi Jenis Format Media")
    q_media = f"""
    SELECT 
        mt.Name AS JenisMedia,
        SUM(il.Quantity) AS JumlahTerjual,
        SUM(il.UnitPrice * il.Quantity) AS TotalPendapatan
    FROM mediatype mt
    INNER JOIN track t ON mt.MediaTypeId = t.MediaTypeId
    INNER JOIN invoiceline il ON t.TrackId = il.TrackId
    INNER JOIN invoice i ON il.InvoiceId = i.InvoiceId
    INNER JOIN customer c ON i.CustomerId = c.CustomerId
    {where_clause}
    GROUP BY mt.MediaTypeId, mt.Name
    ORDER BY JumlahTerjual DESC
    """
    df_media = run_query("chinook", q_media, params)
    fig_media = px.pie(
        df_media,
        names="JenisMedia",
        values="JumlahTerjual",
        hole=0.45,
        labels={"JenisMedia": "Format Media", "JumlahTerjual": "Unit Terjual"},
    )
    st.plotly_chart(fig_media, use_container_width=True)

# --- BAGIAN 4: TOP 10 ARTIS & PERINGKAT SALES AGENT (CTE + WINDOW FUNCTION) ---
col_g5, col_g6 = st.columns(2)

with col_g5:
    st.subheader("🎤 Top 10 Artis dengan Pendapatan Tertinggi")
    q_artis = f"""
    SELECT 
        ar.Name AS NamaArtis,
        COUNT(DISTINCT al.AlbumId) AS JumlahAlbum,
        SUM(il.Quantity) AS TotalLaguTerjual,
        SUM(il.UnitPrice * il.Quantity) AS TotalPendapatan
    FROM artist ar
    INNER JOIN album al ON ar.ArtistId = al.ArtistId
    INNER JOIN track t ON al.AlbumId = t.AlbumId
    INNER JOIN invoiceline il ON t.TrackId = il.TrackId
    INNER JOIN invoice i ON il.InvoiceId = i.InvoiceId
    INNER JOIN customer c ON i.CustomerId = c.CustomerId
    {where_clause}
    GROUP BY ar.ArtistId, ar.Name
    ORDER BY TotalPendapatan DESC
    LIMIT 10
    """
    df_artis = run_query("chinook", q_artis, params)
    fig_artis = px.bar(
        df_artis,
        x="TotalPendapatan",
        y="NamaArtis",
        orientation="h",
        labels={"TotalPendapatan": "Pendapatan ($)", "NamaArtis": "Nama Artis"},
    )
    fig_artis.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_artis, use_container_width=True)

with col_g6:
    st.subheader("🏆 Peringkat Kinerja Sales Support Agent")
    q_agen = f"""
    WITH PenjualanAgen AS (
        SELECT 
            e.EmployeeId,
            CONCAT(e.FirstName, ' ', e.LastName) AS NamaAgen,
            e.Title AS Jabatan,
            COUNT(DISTINCT c.CustomerId) AS JumlahPelangganDipegang,
            SUM(i.Total) AS TotalPenjualan
        FROM employee e
        INNER JOIN customer c ON e.EmployeeId = c.SupportRepId
        INNER JOIN invoice i ON c.CustomerId = i.CustomerId
        {where_clause}
        GROUP BY e.EmployeeId, NamaAgen, e.Title
    )
    SELECT 
        RANK() OVER (ORDER BY TotalPenjualan DESC) AS Peringkat,
        NamaAgen,
        Jabatan,
        JumlahPelangganDipegang,
        TotalPenjualan
    FROM PenjualanAgen
    """
    df_agen = run_query("chinook", q_agen, params)
    fig_agen = px.bar(
        df_agen,
        x="NamaAgen",
        y="TotalPenjualan",
        text_auto=".2f",
        color="NamaAgen",
        labels={"NamaAgen": "Sales Agent", "TotalPenjualan": "Total Penjualan ($)"},
    )
    st.plotly_chart(fig_agen, use_container_width=True)

st.divider()

# --- BAGIAN 5: TABEL HASIL ANALISIS SQL ---
st.subheader("📋 Tabel Analisis Pelanggan")
tab1, tab2 = st.tabs(["Top 15 Pelanggan Terbesar", "Pelanggan di Atas Rata-Rata Belanja (Subquery)"])

with tab1:
    q_top_cust = f"""
    SELECT 
        CONCAT(c.FirstName, ' ', c.LastName) AS NamaPelanggan,
        c.Country AS Negara,
        CONCAT(e.FirstName, ' ', e.LastName) AS SupportRep,
        COUNT(i.InvoiceId) AS FrekuensiBeli,
        SUM(i.Total) AS TotalBelanja
    FROM customer c
    INNER JOIN invoice i ON c.CustomerId = i.CustomerId
    LEFT JOIN employee e ON c.SupportRepId = e.EmployeeId
    {where_clause}
    GROUP BY c.CustomerId, NamaPelanggan, c.Country, SupportRep
    ORDER BY TotalBelanja DESC
    LIMIT 15
    """
    st.dataframe(run_query("chinook", q_top_cust, params), use_container_width=True)

with tab2:
    q_above_avg = f"""
    SELECT 
        CONCAT(c.FirstName, ' ', c.LastName) AS NamaPelanggan,
        c.Email,
        c.Country AS Negara,
        SUM(i.Total) AS TotalBelanja
    FROM customer c
    INNER JOIN invoice i ON c.CustomerId = i.CustomerId
    {where_clause}
    GROUP BY c.CustomerId, NamaPelanggan, c.Email, c.Country
    HAVING SUM(i.Total) > (
        SELECT AVG(TotalPerPelanggan)
        FROM (
            SELECT SUM(Total) AS TotalPerPelanggan
            FROM invoice
            GROUP BY CustomerId
        ) AS SubRataRata
    )
    ORDER BY TotalBelanja DESC
    """
    st.dataframe(run_query("chinook", q_above_avg, params), use_container_width=True)

# --- BAGIAN 6: INSIGHT ANALISIS ---
st.subheader("💡 Interpretasi & Insight Utama")
st.info(
    """
    1. **Dominasi Genre & Katalog:** Genre **Rock** mendominasi pendapatan dan volume unduhan secara signifikan dibandingkan genre lainnya, disusul oleh **Latin** dan **Metal**, sehingga promosi katalog utama dapat difokuskan pada genre tersebut.
    2. **Konsentrasi Pasar Geografis:** **Amerika Serikat (USA)** dan **Kanada** merupakan kontributor pendapatan terbesar di kawasan Amerika Utara, sementara **Prancis**, **Brasil**, dan **Jerman** memimpin pasar internasional.
    3. **Preferensi Format Media:** Format **MPEG audio file** mendominasi proporsi penjualan lagu digital dibandingkan format audio terproteksi maupun video, menandakan preferensi pelanggan terhadap kompatibilitas lintas perangkat.
    4. **Efektivitas Sales Support Agent:** Seluruh basis pelanggan terdistribusi kepada tiga *Sales Support Agent* utama, dengan **Jane Peacock** mencatatkan kontribusi total penjualan tertinggi.
    """
)