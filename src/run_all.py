"""Menjalankan seluruh alur analisis, dari data mentah sampai tabel dan gambar.

Cara pakai (dari folder utama repositori):
    python src/run_all.py
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPTS = [
    "01_akuisisi.py",
    "02_integrasi.py",
    "03_profiling.py",
    "04_cleaning.py",
    "05_eda.py",
    "06_modeling.py",
    "07_evaluasi_risiko.py",
    "08_stabilitas_segmen.py",
]

mulai = time.time()
for nama in SCRIPTS:
    print(f"==> Menjalankan src/{nama}", flush=True)
    t0 = time.time()
    try:
        subprocess.run([sys.executable, str(ROOT / "src" / nama)], check=True, cwd=ROOT)
    except subprocess.CalledProcessError:
        sys.exit(f"\nGAGAL pada src/{nama}. Perbaiki error di atas lalu jalankan ulang.")
    print(f"    selesai dalam {time.time() - t0:.1f} detik\n", flush=True)

print(f"Semua tahap selesai dalam {time.time() - mulai:.1f} detik.")