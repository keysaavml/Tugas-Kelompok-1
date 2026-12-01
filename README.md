# Prediksi Pembatalan Pesanan E-Commerce Indonesia 2023–2025

Final Project (Tugas Kelompok 4) – Pengantar Big Data, Kelompok 5, Kelas 5C
Program Studi Sistem Informasi, Fakultas Ilmu Komputer, Universitas Singaperbangsa Karawang
Dosen pengampu: Nono Heryana, S.Kom., M.Kom.

Repositori ini memuat satu penelitian utuh yang menggabungkan Tugas 1 sampai Tugas 4: akuisisi data publik, pembersihan dan eksplorasi, pemodelan prediksi pembatalan pesanan, serta artikel jurnal dan uji reproduksibilitas.

## Anggota dan kontribusi
| Nama | NIM | Kontribusi |
|---|---|---|
| Keysa Avmalia | 2410631250013 | Pemodelan (feature engineering, baseline, Random Forest, random seed), pengelolaan GitHub release, `run_all.py` dan dokumentasi repositori |
| Zahwa Lamini Arsyi Anjuni | 2410631250114 | Evaluasi temporal, error analysis per segmen, penilaian risiko, revisi Tugas 1 dan 2, draf artikel |

Rincian kontribusi dan refleksi Tugas 4 ada pada `docs/milestones/tugas-4/Refleksi_KeysaZahwa.pdf`.

## Ringkasan
Model klasifikasi untuk memprediksi apakah pesanan berakhir Batal (1) atau Selesai (0) pada 20.598 pesanan berstatus akhir pasti (2.830 batal, 13,74%).
Data dibagi menurut waktu: latih (Des 2023–Mar 2025), validasi (Apr–Jul 2025), uji (Agu–Nov 2025).

Hasil pada data uji (n = 4.159), sesuai laporan Tugas 3:

| Model | PR-AUC | ROC-AUC |
|---|---|---|
| Baseline (tebak Selesai) | 0,100 | 0,500 |
| Logistic Regression | 0,174 | 0,639 |
| Random Forest (ambang 0,53) | 0,213 | 0,679 |

Random Forest pada ambang 0,53: precision 19,8%, recall 47,8%, F1 0,280.
Nilai dari lari ulang kode ini tersimpan di `tables/metrik_model.csv`; perbandingannya dengan angka di atas dibahas pada laporan reproduksibilitas (`docs/milestones/tugas-4/`).

## Keterbatasan
- Kemampuan prediksi tergolong sedang; precision rendah (sekitar 1 dari 5 pesanan yang ditandai benar-benar batal).
- Proporsi batal berubah antarperiode (14,26% latih, 16,57% validasi, 10,00% uji), sehingga precision pada data uji ikut turun.
- Feature importance dan hasil per segmen adalah pola prediktif, bukan sebab-akibat. Permutation importance belum dihitung.
- Data berasal dari satu sumber publik (Kaggle) dan tidak mencakup alasan pembatalan oleh pembeli setelah pesanan dibuat.

## Persyaratan
- Python 3.13 (diuji dengan Python 3.13.7 pada Windows 11)
- Dependensi pada `requirements.txt` (pandas, numpy, scikit-learn, matplotlib, openpyxl; versi dikunci)
- Perkiraan waktu menjalankan seluruh alur: sekitar 1,5 menit (96,7 detik pada lari awal)

## Instalasi dan cara menjalankan
```bash
git clone https://github.com/keysaavml/Tugas-Kelompok-1.git
cd Tugas-Kelompok-1

python -m venv .venv
# Windows (PowerShell): .venv\Scripts\Activate.ps1
# Windows (CMD)       : .venv\Scripts\activate.bat
# Linux / macOS       : source .venv/bin/activate

pip install -r requirements.txt
python src/run_all.py
```
Bila di Windows aktivasi venv gagal dengan pesan *running scripts is disabled on this system*, jalankan dulu `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` pada jendela PowerShell yang sama (hanya berlaku untuk jendela itu).

`run_all.py` menjalankan tahap 01 sampai 08 berurutan dan berhenti bila ada tahap yang gagal. Semua skrip dijalankan dari folder utama repositori dan memakai path relatif. Random seed: 42.

| Tahap | Skrip | Keterangan | Keluaran utama |
|---|---|---|---|
| 01 | `src/01_akuisisi.py` | Mencatat akuisisi data (sumber, lisensi, SHA-256, ukuran, rentang tanggal); data mentah dikunci read-only | `tables/akuisisi_log.csv` |
| 02 | `src/02_integrasi.py` | Membandingkan 24 berkas bulanan dengan CSV gabungan dan memeriksa perubahan skema | `tables/integrasi_cek_baris.csv`, `tables/integrasi_skema.csv` |
| 03 | `src/03_profiling.py` | Profil data (null, duplikat, label, logika, outlier, kebocoran) | `tables/profil_*.csv` |
| 04 | `src/04_cleaning.py` | Pembersihan dan fitur turunan | `data/processed/ecom_clean.csv`, `tables/catatan_cleaning.csv` |
| 05 | `src/05_eda.py` | Analisis eksploratif | `tables/eda_*.csv`, `figures/01`–`08` |
| 06 | `src/06_modeling.py` | Pemodelan, pemilihan ambang | `tables/prediksi_validasi_uji.csv`, `tables/feature_importance*.csv` |
| 07 | `src/07_evaluasi_risiko.py` | Evaluasi data uji, error analysis | `tables/metrik_model.csv`, `figures/09`–`13` |
| 08 | `src/08_stabilitas_segmen.py` | Stabilitas bulanan dan FPR per segmen | `tables/stabilitas_bulanan.csv`, `figures/14`–`16` |

Data mentah `data/raw/all_months_clean.csv` diunduh manual dari Kaggle (bukan dihasilkan skrip) dan sudah disertakan di repositori; berkas bulanan ada di `data/raw/Clean_Dataset/CLEAN/`.

## Struktur repositori
```
.
├── README.md
├── LICENSE
├── requirements.txt
├── article/                     sumber dan PDF artikel jurnal
├── data/
│   ├── raw/                     data mentah (CSV gabungan, berkas bulanan)
│   └── processed/               data bersih (ecom_clean.csv)
├── src/                         kode (01–08, run_all.py, modeling_utils.py, config.py)
├── tables/                      tabel hasil
├── figures/                     gambar hasil
├── docs/
│   ├── akuisisi_log.md, catatan_cleaning.md, kamus_data.md
│   └── milestones/              tugas-1, tugas-2, tugas-3, tugas-4 (laporan, catatan, reproduksibilitas, refleksi)
└── presentation/                Presentasi_Kelompok5.pdf
```

## Ketersediaan data dan kode
**Data.** Data mentah bersumber dari dataset publik BakiTacos (2025), *Indonesia E-Commerce Sales & Shipping 2023–2025*, Kaggle: https://www.kaggle.com/datasets/bakitacos/indonesia-e-commerce-sales-and-shipping-20232025. Dataset berlisensi CC BY-SA 4.0, sehingga salinan data dan turunannya di repositori ini juga dibagikan dengan lisensi CC BY-SA 4.0 dan wajib mencantumkan atribusi kepada BakiTacos (2025). Kamus data tersedia pada `docs/kamus_data.md`; tanggal akses (6 September 2026), cara akuisisi, dan SHA-256 berkas tercatat pada `docs/akuisisi_log.md`.

**Kode.** Seluruh kode, tabel, dan gambar tersedia di https://github.com/keysaavml/Tugas-Kelompok-1. Kode berlisensi sesuai berkas `LICENSE`; data dan turunannya mengikuti CC BY-SA 4.0 sebagaimana dijelaskan di atas. Versi yang dirujuk artikel adalah release `final`.

## Release
- Tugas 1: https://github.com/keysaavml/Tugas-Kelompok-1/releases/tag/tugas-1
- Tugas 2: https://github.com/keysaavml/Tugas-Kelompok-1/releases/tag/tugas-2
- Tugas 3: https://github.com/keysaavml/Tugas-Kelompok-1/releases/tag/tugas-3
- Final: https://github.com/keysaavml/Tugas-Kelompok-1/releases/tag/final

## Cara mengutip
Avmalia, K., & Anjuni, Z. L. A. (2026). *Prediksi Pembatalan Pesanan E-Commerce Indonesia 2023–2025* [Repositori GitHub, release final]. https://github.com/keysaavml/Tugas-Kelompok-1

## Sumber data
BakiTacos. (2025). Indonesia E-Commerce Sales & Shipping 2023–2025. Kaggle.
https://www.kaggle.com/datasets/bakitacos/indonesia-e-commerce-sales-and-shipping-20232025