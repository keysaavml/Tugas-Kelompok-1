"""Fungsi bersama untuk tahap 06-08 (pemodelan, evaluasi, stabilitas).

Semua path dihitung relatif terhadap akar repositori, jadi skrip dapat
dijalankan dari folder mana pun.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score, average_precision_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "ecom_clean.csv"
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"
TABLES.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)

SEED = 42
THRESHOLD_DEFAULT = 0.53            # nilai pada laporan Tugas 3 (dipakai bila 06 belum dijalankan)
TRAIN_END, VAL_END = "2025-03", "2025-07"   # latih <= 2025-03, validasi <= 2025-07, uji sesudahnya

# Angka acuan dari catatan_eksperimen.md (untuk pemeriksaan konsistensi)
EXPECTED = {"n_total": 20598, "n_batal": 2830, "n_train": 13415, "n_val": 3024, "n_test": 4159}

# Fitur pra-pemenuhan. Total Pembayaran, Ongkos Kirim Dibayar oleh Pembeli,
# Estimasi Potongan Biaya Pengiriman, total_returned_qty, Alasan Pembatalan
# TIDAK dipakai (kebocoran data).
NUM_FEATURES = [
    "log_berat", "log_perkiraan_ongkir", "berat_per_item", "log_ongkir_per_kg",
    "total_qty", "num_product_categories", "ada_diskon", "log_diskon",
    "is_cod", "is_jawa", "bulan",
]
CAT_FEATURES = ["tier_kirim", "metode_pembayaran", "kategori_utama", "provinsi"]
FEATURES = NUM_FEATURES + CAT_FEATURES


def load_data():
    """Baca data bersih, ambil pesanan berstatus akhir pasti, buat fitur."""
    df = pd.read_csv(DATA_PATH, sep=";")
    df = df[df["dipakai_klasifikasi"].astype(str).str.lower() == "true"].copy()
    df["order_dt"] = pd.to_datetime(df["Waktu Pesanan Dibuat"], errors="coerce")
    df["periode"] = df["periode"].astype(str)

    qty = df["total_qty"].clip(lower=1)
    berat = df["total_weight_gr"].clip(lower=0)
    ongkir = df["Perkiraan Ongkos Kirim"].clip(lower=0)
    diskon = df["Total Diskon"].clip(lower=0)

    df["log_berat"] = np.log1p(berat)
    df["log_perkiraan_ongkir"] = np.log1p(ongkir)
    df["berat_per_item"] = berat / qty
    df["log_ongkir_per_kg"] = np.log1p(df["ongkir_per_kg"].replace([np.inf, -np.inf], np.nan).clip(lower=0))
    df["ada_diskon"] = (diskon > 0).astype(int)
    df["log_diskon"] = np.log1p(diskon)

    metode = df["Metode Pembayaran"].astype(str)
    df["metode_pembayaran"] = df["Metode Pembayaran"].astype("object")
    df["is_cod"] = metode.str.contains("COD", case=False, na=False).astype(int)

    prov = df["Provinsi"].astype(str).str.upper()
    df["provinsi"] = df["Provinsi"].astype("object")
    df["is_jawa"] = prov.str.contains("JAWA|JAKARTA|YOGYAKARTA|BANTEN", na=False).astype(int)

    tier = df["Opsi Pengiriman"].astype(str).str.split("-").str[0].str.strip()
    tier = tier.where(~tier.str.contains("belum ditentukan", case=False, na=False) & (tier != "nan"), np.nan)
    df["tier_kirim"] = tier.astype("object")
    df["kategori_utama"] = df["kategori_utama"].astype("object")

    # kolom segmen untuk analisis kesalahan
    df["pulau"] = np.where(df["is_jawa"] == 1, "Pulau Jawa", "Luar Pulau Jawa")
    df["cod"] = np.where(df["is_cod"] == 1, "COD", "Non-COD")
    return df.reset_index(drop=True)


def split_temporal(df):
    p = df["periode"]
    return (df[p <= TRAIN_END].copy(),
            df[(p > TRAIN_END) & (p <= VAL_END)].copy(),
            df[p > VAL_END].copy())


def _preprocessor(scale):
    num = [("imp", SimpleImputer(strategy="median"))]
    if scale:
        num.append(("sc", StandardScaler()))
    cat = [("imp", SimpleImputer(strategy="constant", fill_value="Tidak diketahui")),
           ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=10))]
    return ColumnTransformer([("num", Pipeline(num), NUM_FEATURES),
                              ("cat", Pipeline(cat), CAT_FEATURES)])


def make_logreg():
    return Pipeline([("prep", _preprocessor(True)),
                     ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED))])


def make_rf():
    return Pipeline([("prep", _preprocessor(False)),
                     ("clf", RandomForestClassifier(n_estimators=300, max_depth=12, min_samples_leaf=10,
                                                    class_weight="balanced_subsample",
                                                    random_state=SEED, n_jobs=-1))])


def load_threshold():
    f = TABLES / "ambang_terpilih.csv"
    if f.exists():
        return float(pd.read_csv(f)["ambang"].iloc[0])
    return THRESHOLD_DEFAULT


def ringkas_biner(y, pred):
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    div = lambda a, b: a / b if b else np.nan
    prec, rec = div(tp, tp + fp), div(tp, tp + fn)
    return {"n": int(len(y)), "n_batal": int(tp + fn), "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
            "accuracy": div(tp + tn, len(y)), "precision": prec, "recall": rec,
            "f1": div(2 * prec * rec, prec + rec) if prec == prec and rec == rec else np.nan,
            "fpr": div(fp, fp + tn)}


def metrik_lengkap(y, proba, thr):
    pred = (np.asarray(proba) >= thr).astype(int)
    out = ringkas_biner(np.asarray(y), pred)
    for k in ("precision", "f1"):      # tanpa prediksi positif: dianggap 0 (sama dengan laporan baseline)
        if out[k] != out[k]:
            out[k] = 0.0
    out["roc_auc"] = roc_auc_score(y, proba) if len(set(y)) > 1 else np.nan
    out["pr_auc"] = average_precision_score(y, proba) if len(set(y)) > 1 else np.nan
    return out
