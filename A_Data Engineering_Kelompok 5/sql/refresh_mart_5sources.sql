-- DDL Tabel Tambahan untuk 4 Sumber Data Baru (Database: air_quality_dw)
CREATE TABLE IF NOT EXISTS fact_weather_hourly (
    kota VARCHAR(100) NOT NULL,
    waktu DATETIME NOT NULL,
    temperature_2m DECIMAL(5,2),
    relative_humidity_2m INT,
    precipitation DECIMAL(6,2),
    wind_speed_10m DECIMAL(5,2),
    PRIMARY KEY (kota, waktu)
);

CREATE TABLE IF NOT EXISTS dim_demografi_kota (
    kota VARCHAR(100) NOT NULL,
    provinsi VARCHAR(100) NOT NULL,
    tahun INT NOT NULL,
    jumlah_penduduk BIGINT,
    luas_wilayah_km2 DECIMAL(10,2),
    kepadatan_per_km2 DECIMAL(12,2),
    PRIMARY KEY (kota, tahun)
);

CREATE TABLE IF NOT EXISTS dim_kendaraan_kota (
    kota VARCHAR(100) NOT NULL,
    tahun INT NOT NULL,
    sepeda_motor BIGINT,
    mobil_penumpang BIGINT,
    bus_truk BIGINT,
    total_kendaraan BIGINT,
    PRIMARY KEY (kota, tahun)
);

CREATE TABLE IF NOT EXISTS fact_hotspot_daily (
    kota VARCHAR(100) NOT NULL,
    tanggal DATE NOT NULL,
    jumlah_hotspot INT,
    avg_frp_mw DECIMAL(8,2),
    confidence_level VARCHAR(20),
    PRIMARY KEY (kota, tanggal)
);

-- Data Mart Gabungan 5 Sumber Data (Analytic Serving)
CREATE TABLE IF NOT EXISTS mart_air_quality_multifactor (
    tanggal DATE NOT NULL,
    kota VARCHAR(100) NOT NULL,
    provinsi VARCHAR(100),
    avg_pm2_5 DECIMAL(8,2),
    avg_pm10 DECIMAL(8,2),
    avg_us_aqi INT,
    avg_temp_c DECIMAL(5,2),
    total_curah_hujan_mm DECIMAL(8,2),
    avg_kecepatan_angin DECIMAL(5,2),
    jumlah_penduduk BIGINT,
    kepadatan_per_km2 DECIMAL(12,2),
    total_kendaraan BIGINT,
    jumlah_hotspot INT,
    refreshed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (tanggal, kota)
);

INSERT INTO mart_air_quality_multifactor (
    tanggal, kota, provinsi, avg_pm2_5, avg_pm10, avg_us_aqi,
    avg_temp_c, total_curah_hujan_mm, avg_kecepatan_angin,
    jumlah_penduduk, kepadatan_per_km2, total_kendaraan, jumlah_hotspot
)
SELECT
    DATE(aq.waktu) AS tanggal,
    aq.kota,
    MAX(d.provinsi) AS provinsi,
    ROUND(AVG(aq.pm2_5), 2) AS avg_pm2_5,
    ROUND(AVG(aq.pm10), 2) AS avg_pm10,
    ROUND(AVG(aq.us_aqi)) AS avg_us_aqi,
    ROUND(AVG(w.temperature_2m), 2) AS avg_temp_c,
    ROUND(SUM(w.precipitation), 2) AS total_curah_hujan_mm,
    ROUND(AVG(w.wind_speed_10m), 2) AS avg_kecepatan_angin,
    MAX(d.jumlah_penduduk) AS jumlah_penduduk,
    MAX(d.kepadatan_per_km2) AS kepadatan_per_km2,
    MAX(k.total_kendaraan) AS total_kendaraan,
    COALESCE(MAX(h.jumlah_hotspot), 0) AS jumlah_hotspot
FROM air_quality_hourly_hop aq
LEFT JOIN fact_weather_hourly w
    ON aq.kota = w.kota AND aq.waktu = w.waktu
LEFT JOIN dim_demografi_kota d
    ON aq.kota = d.kota AND YEAR(aq.waktu) = d.tahun
LEFT JOIN dim_kendaraan_kota k
    ON aq.kota = k.kota AND YEAR(aq.waktu) = k.tahun
LEFT JOIN fact_hotspot_daily h
    ON aq.kota = h.kota AND DATE(aq.waktu) = h.tanggal
GROUP BY DATE(aq.waktu), aq.kota
ON DUPLICATE KEY UPDATE
    provinsi = VALUES(provinsi),
    avg_pm2_5 = VALUES(avg_pm2_5),
    avg_pm10 = VALUES(avg_pm10),
    avg_us_aqi = VALUES(avg_us_aqi),
    avg_temp_c = VALUES(avg_temp_c),
    total_curah_hujan_mm = VALUES(total_curah_hujan_mm),
    avg_kecepatan_angin = VALUES(avg_kecepatan_angin),
    jumlah_penduduk = VALUES(jumlah_penduduk),
    kepadatan_per_km2 = VALUES(kepadatan_per_km2),
    total_kendaraan = VALUES(total_kendaraan),
    jumlah_hotspot = VALUES(jumlah_hotspot);
