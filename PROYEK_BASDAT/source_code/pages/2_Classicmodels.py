import plotly.express as px
import streamlit as st
from utils.db import run_query

st.set_page_config(page_title="Dashboard ClassicModels", page_icon="🚗", layout="wide")

st.title("🚗 Dashboard Analisis Distribusi & Penjualan (ClassicModels)")
st.caption("Evaluasi revenue per lini produk, tren pesanan, efisiensi pengiriman, serta performa pelanggan dan kantor cabang.")

# --- SIDEBAR FILTER INTERAKTIF ---
st.sidebar.header("🔍 Filter Data ClassicModels")

df_tahun = run_query("classicmodels", "SELECT DISTINCT YEAR(orderDate) AS tahun FROM orders ORDER BY tahun DESC")
df_pline = run_query("classicmodels", "SELECT DISTINCT productLine FROM productlines ORDER BY productLine ASC")

opsi_tahun = ["Semua Tahun"] + df_tahun["tahun"].astype(str).tolist()
pilih_tahun = st.sidebar.selectbox("Tahun Pesanan (Order)", opsi_tahun)
pilih_pline = st.sidebar.multiselect("Lini Produk (Product Line)", df_pline["productLine"].tolist())

# Menyusun kondisi WHERE dinamis untuk tabel orders & products
kondisi_order = []
params = {}

if pilih_tahun != "Semua Tahun":
    kondisi_order.append("YEAR(o.orderDate) = :tahun")
    params["tahun"] = int(pilih_tahun)

if pilih_pline:
    placeholders = ", ".join([f":pl_{idx}" for idx in range(len(pilih_pline))])
    kondisi_order.append(f"p.productLine IN ({placeholders})")
    for idx, pl in enumerate(pilih_pline):
        params[f"pl_{idx}"] = pl

where_order = f"WHERE {' AND '.join(kondisi_order)}" if kondisi_order else ""

# --- BAGIAN 1: KPI UTAMA ---
q_kpi = f"""
SELECT 
    COALESCE(ROUND(SUM(od.quantityOrdered * od.priceEach), 2), 0) AS total_revenue,
    COUNT(DISTINCT o.orderNumber) AS total_order,
    COUNT(DISTINCT o.customerNumber) AS total_pelanggan_aktif,
    COALESCE(SUM(od.quantityOrdered), 0) AS total_unit_terjual
FROM orders o
JOIN orderdetails od ON od.orderNumber = o.orderNumber
JOIN products p ON p.productCode = od.productCode
{where_order}
"""
kpi = run_query("classicmodels", q_kpi, params).iloc[0]

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Revenue Penjualan", f"${kpi['total_revenue']:,.2f}")
k2.metric("Jumlah Pesanan (Order)", f"{int(kpi['total_order']):,}")
k3.metric("Total Unit Terjual", f"{int(kpi['total_unit_terjual']):,} Unit")
k4.metric("Pelanggan Bertransaksi", f"{int(kpi['total_pelanggan_aktif']):,}")

st.divider()

# --- BAGIAN 2: TREN BULANAN & REVENUE PER PRODUCT LINE ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("📈 Tren Revenue & Jumlah Order Bulanan")
    kondisi_tren = ["o.status <> 'Cancelled'"] + kondisi_order
    where_tren = f"WHERE {' AND '.join(kondisi_tren)}"
    q_tren = f"""
    SELECT 
        DATE_FORMAT(o.orderDate, '%Y-%m') AS periode,
        COUNT(DISTINCT o.orderNumber) AS jumlah_order,
        ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS revenue_bulanan
    FROM orders o
    JOIN orderdetails od ON od.orderNumber = o.orderNumber
    JOIN products p ON p.productCode = od.productCode
    {where_tren}
    GROUP BY periode
    ORDER BY periode ASC
    """
    df_tren = run_query("classicmodels", q_tren, params)
    fig_tren = px.line(
        df_tren,
        x="periode",
        y="revenue_bulanan",
        markers=True,
        hover_data=["jumlah_order"],
        labels={"periode": "Periode Bulan", "revenue_bulanan": "Revenue ($)"},
    )
    st.plotly_chart(fig_tren, use_container_width=True)

with col2:
    st.subheader("🏎️ Kontribusi Revenue per Product Line")
    q_pline_chart = f"""
    SELECT 
        pl.productLine,
        COUNT(DISTINCT p.productCode) AS jumlah_produk,
        SUM(od.quantityOrdered) AS total_unit_terjual,
        ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS total_revenue
    FROM productlines pl
    JOIN products p ON p.productLine = pl.productLine
    JOIN orderdetails od ON od.productCode = p.productCode
    JOIN orders o ON o.orderNumber = od.orderNumber
    {where_order}
    GROUP BY pl.productLine
    ORDER BY total_revenue DESC
    """
    df_pl_chart = run_query("classicmodels", q_pline_chart, params)
    fig_pl = px.bar(
        df_pl_chart,
        x="total_revenue",
        y="productLine",
        orientation="h",
        color="total_revenue",
        color_continuous_scale="Teal",
        hover_data=["jumlah_produk", "total_unit_terjual"],
        labels={"total_revenue": "Total Revenue ($)", "productLine": "Lini Produk"},
    )
    fig_pl.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False)
    st.plotly_chart(fig_pl, use_container_width=True)

# --- BAGIAN 3: TOP 10 PRODUK TERLARIS & PERFORMA KANTOR CABANG ---
col3, col4 = st.columns(2)

with col3:
    st.subheader("📦 Top 10 Produk Terlaris (Unit Terjual)")
    q_top_prod = f"""
    SELECT 
        p.productName,
        p.productLine,
        SUM(od.quantityOrdered) AS total_terjual
    FROM products p
    JOIN orderdetails od ON od.productCode = p.productCode
    JOIN orders o ON o.orderNumber = od.orderNumber
    {where_order}
    GROUP BY p.productCode, p.productName, p.productLine
    ORDER BY total_terjual DESC
    LIMIT 10
    """
    df_top_prod = run_query("classicmodels", q_top_prod, params)
    fig_prod = px.bar(
        df_top_prod,
        x="total_terjual",
        y="productName",
        orientation="h",
        color="productLine",
        labels={"total_terjual": "Unit Terjual", "productName": "Nama Produk", "productLine": "Lini Produk"},
    )
    fig_prod.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_prod, use_container_width=True)

with col4:
    st.subheader("🏢 Performa Revenue per Kantor Cabang (Offices)")
    q_office = f"""
    SELECT 
        CONCAT(off.city, ' (', off.country, ')') AS kantor_cabang,
        COUNT(DISTINCT o.orderNumber) AS jumlah_order,
        ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS total_revenue
    FROM offices off
    JOIN employees e ON e.officeCode = off.officeCode
    JOIN customers c ON c.salesRepEmployeeNumber = e.employeeNumber
    JOIN orders o ON o.customerNumber = c.customerNumber
    JOIN orderdetails od ON od.orderNumber = o.orderNumber
    JOIN products p ON p.productCode = od.productCode
    {where_order}
    GROUP BY off.officeCode, kantor_cabang
    ORDER BY total_revenue DESC
    """
    df_office = run_query("classicmodels", q_office, params)
    fig_office = px.pie(
        df_office,
        names="kantor_cabang",
        values="total_revenue",
        hole=0.45,
        labels={"kantor_cabang": "Kantor Cabang", "total_revenue": "Total Revenue ($)"},
    )
    st.plotly_chart(fig_office, use_container_width=True)

# --- BAGIAN 4: STATUS ORDER & KINJERJA SALES REP ---
col5, col6 = st.columns(2)

with col5:
    st.subheader("🚚 Ringkasan Status & Durasi Pengiriman Order")
    q_ship = """
    SELECT 
        status,
        COUNT(*) AS jumlah_order,
        ROUND(AVG(DATEDIFF(shippedDate, orderDate)), 1) AS rata_rata_hari_kirim,
        MIN(DATEDIFF(shippedDate, orderDate)) AS tercepat,
        MAX(DATEDIFF(shippedDate, orderDate)) AS terlama
    FROM orders
    WHERE shippedDate IS NOT NULL
    GROUP BY status
    ORDER BY rata_rata_hari_kirim DESC
    """
    st.dataframe(run_query("classicmodels", q_ship), use_container_width=True)

with col6:
    st.subheader("👔 Kinerja Pembayaran per Sales Rep")
    q_sales = """
    SELECT 
        CONCAT(e.firstName, ' ', e.lastName) AS nama_sales,
        COUNT(DISTINCT c.customerNumber) AS jumlah_pelanggan,
        ROUND(SUM(py.amount), 2) AS total_pembayaran_pelanggan
    FROM employees e
    JOIN customers c ON c.salesRepEmployeeNumber = e.employeeNumber
    JOIN payments py ON py.customerNumber = c.customerNumber
    WHERE e.jobTitle = 'Sales Rep'
    GROUP BY e.employeeNumber, nama_sales
    ORDER BY total_pembayaran_pelanggan DESC
    """
    df_sales = run_query("classicmodels", q_sales)
    fig_sales = px.bar(
        df_sales,
        x="nama_sales",
        y="total_pembayaran_pelanggan",
        labels={"nama_sales": "Sales Rep", "total_pembayaran_pelanggan": "Total Pembayaran ($)"},
    )
    st.plotly_chart(fig_sales, use_container_width=True)

st.divider()

# --- BAGIAN 5: TABEL HASIL ANALISIS SQL ---
st.subheader("📋 Tabel Analisis Pelanggan & Profitabilitas")
t1, t2, t3, t4 = st.tabs([
    "Top Pelanggan (> $100k)",
    "Top 3 Pelanggan per Negara (CTE & Window)",
    "Produk Profit > $50k",
    "Pelanggan Belum Pernah Order",
])

with t1:
    q_cust100 = """
    SELECT c.customerNumber, c.customerName, c.country,
           COUNT(py.checkNumber) AS jumlah_pembayaran,
           SUM(py.amount) AS total_pembayaran
    FROM customers c
    JOIN payments py ON py.customerNumber = c.customerNumber
    GROUP BY c.customerNumber, c.customerName, c.country
    HAVING SUM(py.amount) > 100000
    ORDER BY total_pembayaran DESC
    LIMIT 10
    """
    st.dataframe(run_query("classicmodels", q_cust100), use_container_width=True)

with t2:
    q_rank_country = """
    WITH revenue_pelanggan AS (
        SELECT c.customerNumber, c.customerName, c.country,
               SUM(od.quantityOrdered * od.priceEach) AS total_revenue
        FROM customers c
        JOIN orders o ON o.customerNumber = c.customerNumber
        JOIN orderdetails od ON od.orderNumber = o.orderNumber
        GROUP BY c.customerNumber, c.customerName, c.country
    ),
    ranking AS (
        SELECT *,
               RANK() OVER (PARTITION BY country ORDER BY total_revenue DESC) AS peringkat
        FROM revenue_pelanggan
    )
    SELECT country, peringkat, customerName, ROUND(total_revenue, 2) AS total_revenue
    FROM ranking
    WHERE peringkat <= 3
    ORDER BY country, peringkat
    """
    st.dataframe(run_query("classicmodels", q_rank_country), use_container_width=True)

with t3:
    q_profit = """
    SELECT p.productCode, p.productName, p.buyPrice,
           ROUND(AVG(od.priceEach), 2) AS rata_rata_harga_jual,
           ROUND(SUM((od.priceEach - p.buyPrice) * od.quantityOrdered), 2) AS total_profit
    FROM products p
    JOIN orderdetails od ON od.productCode = p.productCode
    GROUP BY p.productCode, p.productName, p.buyPrice
    HAVING total_profit > 50000
    ORDER BY total_profit DESC
    """
    st.dataframe(run_query("classicmodels", q_profit), use_container_width=True)

with t4:
    q_no_order = """
    SELECT c.customerNumber, c.customerName, c.country, c.creditLimit
    FROM customers c
    LEFT JOIN orders o ON o.customerNumber = c.customerNumber
    WHERE o.orderNumber IS NULL
    ORDER BY c.customerName
    """
    st.dataframe(run_query("classicmodels", q_no_order), use_container_width=True)

# --- BAGIAN 6: INSIGHT ANALISIS ---
st.subheader("💡 Interpretasi & Insight Utama")
st.info(
    """
    1. **Lini Produk Unggulan:** **Classic Cars** merupakan penyumbang revenue terbesar secara konsisten, diikuti oleh **Vintage Cars**, sementara lini **Trains** memiliki kontribusi terkecil sehingga memerlukan evaluasi stok atau strategi bundling.
    2. **Pola Musiman Penjualan:** Volume order dan revenue mengalami lonjakan tajam menjelang akhir tahun (**Oktober–November**), mengindikasikan tingginya permintaan restock distributor menjelang musim liburan.
    3. **Peluang Akuisisi Pelanggan Aktif:** Terdapat sejumlah pelanggan terdaftar yang belum pernah melakukan pemesanan (`LEFT JOIN ... WHERE orderNumber IS NULL`), yang dapat dijadikan target prioritas tim *Sales Rep* untuk konversi transaksi perdana.
    4. **Kinerja Kantor Cabang:** Kantor cabang **Paris** dan **San Francisco** memimpin total kontribusi revenue perusahaan dibandingkan cabang lainnya.
    """
)