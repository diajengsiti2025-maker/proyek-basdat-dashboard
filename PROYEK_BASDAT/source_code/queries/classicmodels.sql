-- ==============================================================================
-- KUMPULAN QUERY ANALISIS DATABASE CLASSICMODELS (FILE: queries/classicmodels.sql)
-- ==============================================================================
USE classicmodels;

-- 1. [GRAFIK - BAR CHART] Kontribusi Revenue dan Unit Terjual per Lini Produk (Product Line)
SELECT pl.productLine,
       COUNT(DISTINCT p.productCode)                    AS jumlah_produk,
       SUM(od.quantityOrdered)                          AS total_unit_terjual,
       ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS total_revenue
FROM productlines pl
JOIN products p       ON p.productLine = pl.productLine
JOIN orderdetails od  ON od.productCode = p.productCode
GROUP BY pl.productLine
ORDER BY total_revenue DESC;

-- 2. [TABEL DATA - HAVING] Top 10 Pelanggan dengan Total Pembayaran > $100,000
SELECT c.customerNumber,
       c.customerName,
       c.country,
       COUNT(py.checkNumber)   AS jumlah_pembayaran,
       SUM(py.amount)          AS total_pembayaran
FROM customers c
JOIN payments py ON py.customerNumber = c.customerNumber
GROUP BY c.customerNumber, c.customerName, c.country
HAVING SUM(py.amount) > 100000
ORDER BY total_pembayaran DESC
LIMIT 10;

-- 3. [KPI / RINGKASAN] Distribusi Jumlah Order Berdasarkan Status Pesanan
SELECT status,
       COUNT(*) AS jumlah_order
FROM orders
GROUP BY status
ORDER BY jumlah_order DESC;

-- 4. [ANALISIS PELANGGAN] Statistik Credit Limit Pelanggan per Negara (Minimal 3 Pelanggan)
SELECT country,
       COUNT(*)                     AS jumlah_pelanggan,
       ROUND(AVG(creditLimit), 2)   AS rata_rata_credit_limit,
       MIN(creditLimit)             AS credit_limit_min,
       MAX(creditLimit)             AS credit_limit_max
FROM customers
GROUP BY country
HAVING COUNT(*) >= 3
ORDER BY rata_rata_credit_limit DESC;

-- 5. [GRAFIK - BAR CHART] Kinerja Penjualan dan Jumlah Pelanggan per Sales Rep
SELECT e.employeeNumber,
       CONCAT(e.firstName, ' ', e.lastName)  AS nama_sales,
       COUNT(DISTINCT c.customerNumber)      AS jumlah_pelanggan,
       ROUND(SUM(py.amount), 2)              AS total_pembayaran_pelanggan
FROM employees e
JOIN customers c  ON c.salesRepEmployeeNumber = e.employeeNumber
JOIN payments py  ON py.customerNumber = c.customerNumber
WHERE e.jobTitle = 'Sales Rep'
GROUP BY e.employeeNumber, e.firstName, e.lastName
ORDER BY total_pembayaran_pelanggan DESC;

-- 6. [GRAFIK - PIE / DONUT CHART] Total Order dan Revenue per Kantor Cabang (Offices)
SELECT o.officeCode,
       o.city,
       o.country,
       COUNT(DISTINCT ord.orderNumber)                   AS jumlah_order,
       ROUND(SUM(od.quantityOrdered * od.priceEach), 2)  AS total_revenue
FROM offices o
JOIN employees e      ON e.officeCode = o.officeCode
JOIN customers c      ON c.salesRepEmployeeNumber = e.employeeNumber
JOIN orders ord       ON ord.customerNumber = c.customerNumber
JOIN orderdetails od  ON od.orderNumber = ord.orderNumber
GROUP BY o.officeCode, o.city, o.country
ORDER BY total_revenue DESC;

-- 7. [GRAFIK - BAR CHART] Top 10 Produk Terlaris Berdasarkan Kuantitas Unit Terjual
SELECT p.productCode,
       p.productName,
       p.productLine,
       SUM(od.quantityOrdered) AS total_terjual
FROM products p
JOIN orderdetails od ON od.productCode = p.productCode
GROUP BY p.productCode, p.productName, p.productLine
ORDER BY total_terjual DESC
LIMIT 10;

-- 8. [TABEL DATA - HAVING] Daftar Produk dengan Total Profit di Atas $50,000
SELECT p.productCode,
       p.productName,
       p.buyPrice,
       ROUND(AVG(od.priceEach), 2)                                   AS rata_rata_harga_jual,
       ROUND(SUM((od.priceEach - p.buyPrice) * od.quantityOrdered), 2) AS total_profit
FROM products p
JOIN orderdetails od ON od.productCode = p.productCode
GROUP BY p.productCode, p.productName, p.buyPrice
HAVING total_profit > 50000
ORDER BY total_profit DESC;

-- 9. [GRAFIK - LINE CHART] Tren Revenue dan Jumlah Order Bulanan Tahun 2004 (Non-Cancelled)
SELECT MONTH(o.orderDate)                                 AS bulan,
       COUNT(DISTINCT o.orderNumber)                      AS jumlah_order,
       ROUND(SUM(od.quantityOrdered * od.priceEach), 2)   AS revenue_bulanan
FROM orders o
JOIN orderdetails od ON od.orderNumber = o.orderNumber
WHERE YEAR(o.orderDate) = 2004
  AND o.status <> 'Cancelled'
GROUP BY MONTH(o.orderDate)
ORDER BY bulan;

-- 10. [TABEL DATA - DATEDIFF] Analisis Durasi Pengiriman (Hari) per Status Order
SELECT status,
       COUNT(*)                                        AS jumlah_order,
       ROUND(AVG(DATEDIFF(shippedDate, orderDate)), 1) AS rata_rata_hari_kirim,
       MIN(DATEDIFF(shippedDate, orderDate))           AS tercepat,
       MAX(DATEDIFF(shippedDate, orderDate))           AS terlama
FROM orders
WHERE shippedDate IS NOT NULL
GROUP BY status
ORDER BY rata_rata_hari_kirim DESC;

-- 11. [KOMPLEKS - SUBQUERY] Pelanggan dengan Total Pembayaran di Atas Rata-Rata Seluruh Pelanggan
SELECT c.customerNumber,
       c.customerName,
       c.country,
       SUM(py.amount) AS total_pembayaran
FROM customers c
JOIN payments py ON py.customerNumber = c.customerNumber
GROUP BY c.customerNumber, c.customerName, c.country
HAVING SUM(py.amount) > (
        SELECT AVG(total_per_pelanggan)
        FROM (
            SELECT SUM(amount) AS total_per_pelanggan
            FROM payments
            GROUP BY customerNumber
        ) AS t
)
ORDER BY total_pembayaran DESC;

-- 12. [KOMPLEKS - CTE & WINDOW FUNCTION] Peringkat Top 3 Pelanggan per Negara Berdasarkan Revenue
WITH revenue_pelanggan AS (
    SELECT c.customerNumber,
           c.customerName,
           c.country,
           SUM(od.quantityOrdered * od.priceEach) AS total_revenue
    FROM customers c
    JOIN orders o        ON o.customerNumber = c.customerNumber
    JOIN orderdetails od ON od.orderNumber = o.orderNumber
    GROUP BY c.customerNumber, c.customerName, c.country
),
ranking AS (
    SELECT *,
           RANK() OVER (PARTITION BY country ORDER BY total_revenue DESC) AS peringkat
    FROM revenue_pelanggan
)
SELECT country,
       peringkat,
       customerName,
       ROUND(total_revenue, 2) AS total_revenue
FROM ranking
WHERE peringkat <= 3
ORDER BY country, peringkat;

-- 13. [LEFT JOIN - NULL CHECK] Daftar Pelanggan Terdaftar yang Belum Pernah Melakukan Order
SELECT c.customerNumber,
       c.customerName,
       c.country,
       c.creditLimit
FROM customers c
LEFT JOIN orders o ON o.customerNumber = c.customerNumber
WHERE o.orderNumber IS NULL
ORDER BY c.customerName;