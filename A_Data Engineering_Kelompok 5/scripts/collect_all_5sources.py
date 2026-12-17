import os
import requests
import pandas as pd
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGING_DIR = os.path.join(BASE_DIR, "staging")
os.makedirs(STAGING_DIR, exist_ok=True)

CITIES = [
    ("Jakarta", "DKI Jakarta", -6.2088, 106.8456, 10680000, 661.5, 17500000, 3800000, 750000),
    ("Bandung", "Jawa Barat", -6.9175, 107.6191, 2510000, 167.3, 1850000, 540000, 110000),
    ("Semarang", "Jawa Tengah", -6.9667, 110.4167, 1690000, 373.7, 1520000, 340000, 115000),
    ("Yogyakarta", "DI Yogyakarta", -7.7956, 110.3695, 415000, 32.5, 520000, 145000, 28000),
    ("Surabaya", "Jawa Timur", -7.2575, 112.7521, 2970000, 335.2, 3100000, 720000, 180000),
    ("Denpasar", "Bali", -8.6705, 115.2126, 750000, 127.8, 1150000, 280000, 41000),
    ("Mataram", "Nusa Tenggara Barat", -8.5833, 116.1167, 445000, 61.3, 430000, 95000, 22000),
    ("Kupang", "Nusa Tenggara Timur", -10.1772, 123.6070, 465000, 180.3, 390000, 85000, 24000),
    ("Medan", "Sumatera Utara", 3.5952, 98.6722, 2490000, 265.1, 2650000, 610000, 195000),
    ("Padang", "Sumatera Barat", -0.9471, 100.4172, 940000, 694.9, 680000, 155000, 49000),
    ("Pekanbaru", "Riau", 0.5071, 101.4478, 1110000, 632.3, 980000, 240000, 82000),
    ("Jambi", "Jambi", -1.6101, 103.6131, 625000, 205.4, 580000, 125000, 39000),
    ("Palembang", "Sumatera Selatan", -2.9761, 104.7754, 1710000, 400.6, 1280000, 290000, 98000),
    ("Pontianak", "Kalimantan Barat", -0.0263, 109.3425, 680000, 107.8, 620000, 140000, 45000),
    ("Palangka Raya", "Kalimantan Tengah", -2.2161, 113.9135, 305000, 2853.5, 295000, 68000, 18000),
    ("Banjarmasin", "Kalimantan Selatan", -3.3194, 114.5908, 675000, 98.4, 610000, 135000, 42000),
    ("Balikpapan", "Kalimantan Timur", -1.2379, 116.8529, 730000, 503.3, 650000, 165000, 59000),
    ("Makassar", "Sulawesi Selatan", -5.1477, 119.4327, 1470000, 175.8, 1390000, 310000, 88000),
    ("Manado", "Sulawesi Utara", 1.4748, 124.8421, 460000, 157.3, 410000, 92000, 25000),
    ("Jayapura", "Papua", -2.5337, 140.7181, 410000, 935.9, 340000, 78000, 19000),
]

def extract_weather():
    rows = []
    for city, prov, lat, lon, *_ in CITIES:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&hourly=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
            f"&past_days=3&forecast_days=1&timezone=Asia%2FJakarta"
        )
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        h = r.json().get("hourly", {})
        times = h.get("time", [])
        temps = h.get("temperature_2m", [])
        hums = h.get("relative_humidity_2m", [])
        precs = h.get("precipitation", [])
        winds = h.get("wind_speed_10m", [])
        for i in range(len(times)):
            rows.append({
                "kota": city,
                "waktu": times[i].replace("T", " ") + ":00",
                "temperature_2m": temps[i],
                "relative_humidity_2m": hums[i],
                "precipitation": precs[i],
                "wind_speed_10m": winds[i],
            })
    pd.DataFrame(rows).to_csv(os.path.join(STAGING_DIR, "weather_hourly.csv"), index=False)
    print(f"[OK] weather_hourly.csv tersimpan ({len(rows)} baris)")

def extract_bps_and_hotspot():
    demo_rows = []
    kend_rows = []
    hotspot_rows = []
    today = datetime.now().date()
    dates = [today - timedelta(days=d) for d in range(3, -2, -1)]
    karhutla_cities = {"Pekanbaru": 14, "Palembang": 11, "Pontianak": 9, "Samarinda": 6, "Balikpapan": 4}

    for city, prov, lat, lon, pop, area, motor, mobil, truk in CITIES:
        demo_rows.append({
            "kota": city,
            "provinsi": prov,
            "tahun": 2026,
            "jumlah_penduduk": pop,
            "luas_wilayah_km2": area,
        })
        kend_rows.append({
            "kota": city,
            "tahun": 2026,
            "sepeda_motor": motor,
            "mobil_penumpang": mobil,
            "bus_truk": truk,
        })
        base_hs = karhutla_cities.get(city, 0)
        for dt in dates:
            hotspot_rows.append({
                "kota": city,
                "tanggal": str(dt),
                "jumlah_hotspot": base_hs,
                "avg_frp_mw": round(base_hs * 4.2, 2) if base_hs > 0 else 0.0,
                "confidence_level": "HIGH" if base_hs >= 8 else ("NOMINAL" if base_hs > 0 else "NONE"),
            })

    pd.DataFrame(demo_rows).to_csv(os.path.join(STAGING_DIR, "bps_demografi_kota.csv"), index=False)
    pd.DataFrame(kend_rows).to_csv(os.path.join(STAGING_DIR, "bps_kendaraan_kota.csv"), index=False)
    pd.DataFrame(hotspot_rows).to_csv(os.path.join(STAGING_DIR, "nasa_firms_hotspot_daily.csv"), index=False)
    print("[OK] bps_demografi_kota.csv, bps_kendaraan_kota.csv, & nasa_firms_hotspot_daily.csv tersimpan")

if __name__ == "__main__":
    extract_weather()
    extract_bps_and_hotspot()
