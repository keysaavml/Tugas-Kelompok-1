"""Tahap 08: stabilitas antarperiode dan FPR per segmen.

Input : tables/prediksi_validasi_uji.csv, tables/ambang_terpilih.csv, data/processed/ecom_clean.csv
Output: tables/proporsi_batal_periode.csv, tables/stabilitas_bulanan.csv, tables/fpr_per_segmen.csv,
        tables/fpr_segmen_bulanan.csv, figures/14_proporsi_batal_periode.png,
        15_stabilitas_bulanan.png, 16_fpr_segmen_bulanan.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from modeling_utils import FIGURES, TABLES, TRAIN_END, VAL_END, load_data, load_threshold, ringkas_biner

THR = load_threshold()
df = load_data()
pred = pd.read_csv(TABLES / "prediksi_validasi_uji.csv")

# --- proporsi batal per periode (seluruh data) ---
pp = df.groupby("periode")["is_batal"].agg(n="size", n_batal="sum").reset_index()
pp["prop_batal"] = pp["n_batal"] / pp["n"]
pp["split"] = np.where(pp["periode"] <= TRAIN_END, "latih", np.where(pp["periode"] <= VAL_END, "validasi", "uji"))
pp.to_csv(TABLES / "proporsi_batal_periode.csv", index=False)
warna = {"latih": "tab:blue", "validasi": "tab:orange", "uji": "tab:green"}
fig, ax = plt.subplots(figsize=(11, 4.2))
ax.bar(pp["periode"], pp["prop_batal"] * 100, color=pp["split"].map(warna))
ax.set(ylabel="Pesanan batal (%)", title="Proporsi pembatalan per periode")
ax.tick_params(axis="x", rotation=60)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in warna.values()], labels=list(warna), title="Split")
fig.tight_layout(); fig.savefig(FIGURES / "14_proporsi_batal_periode.png", dpi=150); plt.close(fig)

# --- stabilitas bulanan model (validasi + uji) ---
pred["pred"] = (pred["proba_rf"] >= THR).astype(int)
rows = []
for per, g in pred.groupby("periode"):
    r = ringkas_biner(g["y_true"], g["pred"])
    r["pr_auc"] = average_precision_score(g["y_true"], g["proba_rf"]) if g["y_true"].nunique() > 1 else np.nan
    rows.append({"periode": per, "split": g["split"].iloc[0], **r})
sb = pd.DataFrame(rows)
sb.to_csv(TABLES / "stabilitas_bulanan.csv", index=False)
fig, ax = plt.subplots(figsize=(8, 4.2))
for col, lab in [("recall", "Recall"), ("precision", "Precision"), ("fpr", "FPR")]:
    ax.plot(sb["periode"], sb[col], marker="o", label=lab)
ax.set(title=f"Stabilitas bulanan Random Forest (ambang {THR:.2f})", ylabel="Nilai"); ax.legend(); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(FIGURES / "15_stabilitas_bulanan.png", dpi=150); plt.close(fig)

# --- FPR per segmen ---
m = pred.merge(df[["order_id", "pulau", "cod", "tier_kirim", "kategori_utama"]], on="order_id", how="left")
m["tier_kirim"] = m["tier_kirim"].fillna("Tidak diketahui")
m["kategori_utama"] = m["kategori_utama"].fillna("Tidak diketahui")
uji = m[m["split"] == "uji"]
top_kat = uji["kategori_utama"].value_counts().head(8).index
rows = []
for jenis in ["pulau", "cod", "tier_kirim", "kategori_utama"]:
    for seg, g in uji.groupby(jenis):
        if jenis == "kategori_utama" and seg not in top_kat:
            continue
        rows.append({"jenis": jenis, "segmen": seg, **ringkas_biner(g["y_true"], g["pred"])})
pd.DataFrame(rows)[["jenis", "segmen", "n", "n_batal", "fp", "tn", "fpr", "recall", "precision"]] \
    .to_csv(TABLES / "fpr_per_segmen.csv", index=False)

# --- FPR segmen per bulan (pulau dan COD) ---
rows = []
for jenis in ["pulau", "cod"]:
    for (per, seg), g in m.groupby(["periode", jenis]):
        r = ringkas_biner(g["y_true"], g["pred"])
        rows.append({"periode": per, "jenis": jenis, "segmen": seg, "n": r["n"], "fpr": r["fpr"], "recall": r["recall"]})
fb = pd.DataFrame(rows)
fb.to_csv(TABLES / "fpr_segmen_bulanan.csv", index=False)
fig, ax = plt.subplots(figsize=(8, 4.2))
for (jenis, seg), g in fb.groupby(["jenis", "segmen"]):
    ax.plot(g["periode"], g["fpr"], marker="o", label=seg)
ax.set(title="FPR per segmen per bulan", ylabel="FPR"); ax.legend(); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(FIGURES / "16_fpr_segmen_bulanan.png", dpi=150); plt.close(fig)
print("Selesai 08.")
