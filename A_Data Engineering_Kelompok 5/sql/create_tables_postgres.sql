-- Jalankan script SQL ini di Supabase SQL Editor atau DBeaver sebelum menjalankan Apache Hop

CREATE TABLE IF NOT EXISTS air_quality_hourly_hop (
    waktu TIMESTAMP NOT NULL,
    tanggal DATE NOT NULL,
    kota VARCHAR(100) NOT NULL,
    provinsi VARCHAR(100) NOT NULL,
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    pm2_5 NUMERIC(10, 2),
    pm10 NUMERIC(10, 2),
    us_aqi INT,
    kategori_aqi VARCHAR(60),
    PRIMARY KEY (waktu, kota)
);

CREATE TABLE IF NOT EXISTS mart_daily_air_quality (
    tanggal DATE NOT NULL,
    kota VARCHAR(100) NOT NULL,
    provinsi VARCHAR(100) NOT NULL,
    avg_pm2_5 NUMERIC(10, 2),
    max_pm2_5 NUMERIC(10, 2),
    avg_pm10 NUMERIC(10, 2),
    avg_us_aqi INT,
    max_us_aqi INT,
    refreshed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (tanggal, kota)
);
