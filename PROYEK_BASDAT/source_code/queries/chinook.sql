-- ==================================================================
-- KUMPULAN QUERY ANALISIS DATABASE CHINOOK (FILE: queries/chinook.sql)
-- ==================================================================

-- 1. [FILTER 1] Mengambil daftar Tahun Transaksi unik untuk dropdown filter Streamlit
SELECT DISTINCT 
    YEAR(InvoiceDate) AS Tahun
FROM invoice
ORDER BY Tahun DESC;

-- 2. [FILTER 2] Mengambil daftar Negara Pelanggan unik untuk dropdown filter Streamlit
SELECT DISTINCT 
    Country AS Negara
FROM customer
WHERE Country IS NOT NULL
ORDER BY Negara ASC;

-- 3. [KPI 1, 2, & 3] Ringkasan Metrik Utama (Total Pendapatan, Total Transaksi, Rata-rata Nilai Invoice)
SELECT 
    SUM(Total) AS TotalPendapatan,
    COUNT(InvoiceId) AS TotalTransaksi,
    ROUND(AVG(Total), 2) AS RataRataTransaksi,
    COUNT(DISTINCT CustomerId) AS TotalPelangganAktif
FROM invoice;

-- 4. [KPI 4] Total Lagu (Track) yang Terjual Sepanjang Waktu
SELECT 
    SUM(Quantity) AS TotalLaguTerjual
FROM invoiceline;

-- 5. [GRAFIK 1 - LINE CHART] Tren Pendapatan Penjualan per Bulan
SELECT 
    DATE_FORMAT(InvoiceDate, '%Y-%m') AS PeriodeBulan,
    COUNT(InvoiceId) AS JumlahInvoice,
    SUM(Total) AS TotalPendapatan
FROM invoice
GROUP BY PeriodeBulan
ORDER BY PeriodeBulan ASC;

-- 6. [GRAFIK 2 - BAR CHART] Top 10 Genre Musik Berdasarkan Pendapatan dan Jumlah Lagu Terjual
SELECT 
    g.Name AS Genre,
    SUM(il.Quantity) AS JumlahLaguTerjual,
    SUM(il.UnitPrice * il.Quantity) AS TotalPendapatan
FROM genre g
INNER JOIN track t ON g.GenreId = t.GenreId
INNER JOIN invoiceline il ON t.TrackId = il.TrackId
GROUP BY g.GenreId, g.Name
ORDER BY TotalPendapatan DESC
LIMIT 10;

-- 7. [GRAFIK 3 - BAR / MAP CHART] Distribusi Pendapatan per Negara (Hanya negara dengan total belanja > $40)
SELECT 
    c.Country AS Negara,
    COUNT(DISTINCT c.CustomerId) AS JumlahPelanggan,
    COUNT(i.InvoiceId) AS JumlahTransaksi,
    SUM(i.Total) AS TotalPendapatan
FROM customer c
INNER JOIN invoice i ON c.CustomerId = i.CustomerId
GROUP BY c.Country
HAVING SUM(i.Total) > 40
ORDER BY TotalPendapatan DESC;

-- 8. [GRAFIK 4 - PIE / DONUT CHART] Proporsi Penjualan Berdasarkan Jenis Format Media (MediaType)
SELECT 
    mt.Name AS JenisMedia,
    SUM(il.Quantity) AS JumlahTerjual,
    SUM(il.UnitPrice * il.Quantity) AS TotalPendapatan
FROM mediatype mt
INNER JOIN track t ON mt.MediaTypeId = t.MediaTypeId
INNER JOIN invoiceline il ON t.TrackId = il.TrackId
GROUP BY mt.MediaTypeId, mt.Name
ORDER BY JumlahTerjual DESC;

-- 9. [ANALISIS LANJUTAN - JOIN 4 TABEL] Top 10 Artis dengan Penjualan Tertinggi
SELECT 
    ar.Name AS NamaArtis,
    COUNT(DISTINCT al.AlbumId) AS JumlahAlbum,
    SUM(il.Quantity) AS TotalLaguTerjual,
    SUM(il.UnitPrice * il.Quantity) AS TotalPendapatan
FROM artist ar
INNER JOIN album al ON ar.ArtistId = al.ArtistId
INNER JOIN track t ON al.AlbumId = t.AlbumId
INNER JOIN invoiceline il ON t.TrackId = il.TrackId
GROUP BY ar.ArtistId, ar.Name
ORDER BY TotalPendapatan DESC
LIMIT 10;

-- 10. [TABEL DATA - JOIN & CONCAT] Rincian Top 15 Pelanggan dengan Belanja Tertinggi beserta Agen Penjualannya
SELECT 
    CONCAT(c.FirstName, ' ', c.LastName) AS NamaPelanggan,
    c.Country AS Negara,
    CONCAT(e.FirstName, ' ', e.LastName) AS SupportRep,
    COUNT(i.InvoiceId) AS FrekuensiBeli,
    SUM(i.Total) AS TotalBelanja
FROM customer c
INNER JOIN invoice i ON c.CustomerId = i.CustomerId
LEFT JOIN employee e ON c.SupportRepId = e.EmployeeId
GROUP BY c.CustomerId, NamaPelanggan, c.Country, SupportRep
ORDER BY TotalBelanja DESC
LIMIT 15;

-- 11. [KOMPLEKS - SUBQUERY] Daftar Pelanggan yang Total Belanjanya di Atas Rata-rata Belanja Seluruh Pelanggan
SELECT 
    CONCAT(c.FirstName, ' ', c.LastName) AS NamaPelanggan,
    c.Email,
    c.Country AS Negara,
    SUM(i.Total) AS TotalBelanja
FROM customer c
INNER JOIN invoice i ON c.CustomerId = i.CustomerId
GROUP BY c.CustomerId, NamaPelanggan, c.Email, c.Country
HAVING SUM(i.Total) > (
    SELECT AVG(TotalPerPelanggan)
    FROM (
        SELECT SUM(Total) AS TotalPerPelanggan
        FROM invoice
        GROUP BY CustomerId
    ) AS SubRataRata
)
ORDER BY TotalBelanja DESC;

-- 12. [KOMPLEKS - CTE & WINDOW FUNCTION] Peringkat Penjualan Karyawan (Sales Support Agent)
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
    GROUP BY e.EmployeeId, NamaAgen, e.Title
)
SELECT 
    RANK() OVER (ORDER BY TotalPenjualan DESC) AS Peringkat,
    NamaAgen,
    Jabatan,
    JumlahPelangganDipegang,
    TotalPenjualan
FROM PenjualanAgen;