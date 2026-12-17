#!/usr/bin/env python3
import argparse
import csv
import os
import sys
import time
import requests

API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

CITIES = [
    ("Jakarta", "DKI Jakarta", -6.2088, 106.8456),
    ("Bandung", "Jawa Barat", -6.9175, 107.6191),
    ("Semarang", "Jawa Tengah", -6.9667, 110.4167),
    ("Yogyakarta", "DI Yogyakarta", -7.7956, 110.3695),
    ("Surabaya", "Jawa Timur", -7.2575, 112.7521),
    ("Denpasar", "Bali", -8.6500, 115.2167),
    ("Mataram", "Nusa Tenggara Barat", -8.5833, 116.1167),
    ("Kupang", "Nusa Tenggara Timur", -10.1772, 123.6070),
    ("Medan", "Sumatera Utara", 3.5952, 98.6722),
    ("Padang", "Sumatera Barat", -0.9471, 100.4172),
    ("Pekanbaru", "Riau", 0.5071, 101.4478),
    ("Jambi", "Jambi", -1.6101, 103.6131),
    ("Palembang", "Sumatera Selatan", -2.9761, 104.7754),
    ("Pontianak", "Kalimantan Barat", -0.0263, 109.3425),
    ("Palangka Raya", "Kalimantan Tengah", -2.2161, 113.9135),
    ("Banjarmasin", "Kalimantan Selatan", -3.3194, 114.5908),
    ("Balikpapan", "Kalimantan Timur", -1.2379, 116.8529),
    ("Makassar", "Sulawesi Selatan", -5.1477, 119.4327),
    ("Manado", "Sulawesi Utara", 1.4748, 124.8421),
    ("Jayapura", "Papua", -2.5337, 140.7181),
]

FIELDS = ["waktu", "tanggal", "kota", "provinsi", "lat_long",
          "pm2_5", "pm10", "us_aqi", "kategori_aqi"]

def kategori_us_aqi(v):
    if v is None:
        return ""
    if v <= 50:
        return "Baik"
    if v <= 100:
        return "Sedang"
    if v <= 150:
        return "Tidak sehat bagi kelompok sensitif"
    if v <= 200:
        return "Tidak sehat"
    if v <= 300:
        return "Sangat tidak sehat"
    return "Berbahaya"

def fetch_city(lat, lon, past_days, retries=3):
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "pm2_5,pm10,us_aqi",
        "past_days": past_days,
        "forecast_days": 1,
        "timezone": "Asia/Jakarta",
    }
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(API_URL, params=params, timeout=30)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            last_err = e
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"Gagal mengambil data setelah {retries} percobaan: {last_err}")

def rows_from_response(kota, provinsi, lat, lon, data):
    h = data.get("hourly") or {}
    times = h.get("time") or []
    pm25 = h.get("pm2_5") or []
    pm10 = h.get("pm10") or []
    aqi = h.get("us_aqi") or []
    rows = []
    for i, t in enumerate(times):
        v25 = pm25[i] if i < len(pm25) else None
        v10 = pm10[i] if i < len(pm10) else None
        va = aqi[i] if i < len(aqi) else None
        if v25 is None and va is None:
            continue
        rows.append({
            "waktu": t.replace("T", " "),
            "tanggal": t[:10],
            "kota": kota,
            "provinsi": provinsi,
            "lat_long": f"{lat},{lon}",
            "pm2_5": "" if v25 is None else v25,
            "pm10": "" if v10 is None else v10,
            "us_aqi": "" if va is None else va,
            "kategori_aqi": kategori_us_aqi(va),
        })
    return rows

def load_existing(path):
    if not os.path.exists(path):
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {(r["waktu"], r["kota"]): r for r in csv.DictReader(f)}

def write_csv(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

def latest_per_city(rows, now_str):
    best = {}
    for r in rows:
        if r["waktu"] > now_str or r["us_aqi"] == "":
            continue
        cur = best.get(r["kota"])
        if cur is None or r["waktu"] > cur["waktu"]:
            best[r["kota"]] = r
    return sorted(best.values(), key=lambda r: r["kota"])

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--past-days", type=int, default=7)
    ap.add_argument("--out", default="staging/aq_hourly.csv")
    ap.add_argument("--latest-out", default="staging/aq_latest.csv")
    ap.add_argument("--pause", type=float, default=0.3)
    args = ap.parse_args(argv)

    merged = load_existing(args.out)
    gagal = []
    for kota, prov, lat, lon in CITIES:
        try:
            data = fetch_city(lat, lon, args.past_days)
            for r in rows_from_response(kota, prov, lat, lon, data):
                merged[(r["waktu"], r["kota"])] = r
            print(f"[ok]    {kota}")
        except Exception as e:
            gagal.append(kota)
            print(f"[gagal] {kota}: {e}", file=sys.stderr)
        time.sleep(args.pause)

    rows = sorted(merged.values(), key=lambda r: (r["waktu"], r["kota"]))
    write_csv(args.out, rows)

    now_wib = time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + 7 * 3600))
    write_csv(args.latest_out, latest_per_city(rows, now_wib))

    print(f"\nSelesai: {len(rows)} baris di {args.out}; terbaru per kota di {args.latest_out}")
    if gagal:
        sys.exit(1)

if __name__ == "__main__":
    main()
