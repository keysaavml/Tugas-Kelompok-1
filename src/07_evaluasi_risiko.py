"""Tahap 07: evaluasi data uji, kurva, confusion matrix, error analysis per segmen, trade-off ambang.

Input : tables/prediksi_validasi_uji.csv, tables/ambang_terpilih.csv, tables/feature_importance_agregat.csv
Output: tables/metrik_model.csv, tables/error_analysis_segmen.csv, tables/ambang_tradeoff_uji.csv,
        figures/09_roc_pr.png, 10_confusion_matrix.png, 11_perbandingan_model.png,
        12_feature_importance.png, 13_error_analysis_segmen.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve

from modeling_utils import FIGURES, TABLES, load_data, load_threshold, metrik_lengkap, ringkas_biner

THR = load_threshold()
pred = pd.read_csv(TABLES / "prediksi_validasi_uji.csv")
df = load_data()

# --- metrik per model dan per split ---
rows = []
for split in ["validasi", "uji"]:
    d = pred[pred["split"] == split]
    y = d["y_true"].values
    for nama, proba, thr in [("Baseline (tebak Selesai)", np.zeros(len(d)), 0.5),
                             ("Logistic Regression", d["proba_lr"].values, 0.5),
                             (f"Random Forest ({THR:.2f})", d["proba_rf"].values, THR)]:
        rows.append({"split": split, "model": nama, "ambang": thr, **metrik_lengkap(y, proba, thr)})
metrik = pd.DataFrame(rows)
metrik.to_csv(TABLES / "metrik_model.csv", index=False)
print(metrik[metrik["split"] == "uji"][["model", "accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]]
      .round(3).to_string(index=False))

uji = pred[pred["split"] == "uji"].reset_index(drop=True)
y = uji["y_true"].values
yhat = (uji["proba_rf"].values >= THR).astype(int)

# --- ROC dan PR ---
fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
for nama, col in [("Logistic Regression", "proba_lr"), ("Random Forest", "proba_rf")]:
    fpr, tpr, _ = roc_curve(y, uji[col]); ax[0].plot(fpr, tpr, label=f"{nama} (AUC {roc_auc_score(y, uji[col]):.3f})")
    p, r, _ = precision_recall_curve(y, uji[col]); ax[1].plot(r, p, label=f"{nama} (AP {average_precision_score(y, uji[col]):.3f})")
ax[0].plot([0, 1], [0, 1], "k--", label="Acak"); ax[0].set(xlabel="False Positive Rate", ylabel="True Positive Rate", title="Kurva ROC (data uji)")
ax[1].axhline(y.mean(), color="k", ls="--", label=f"Baseline ({y.mean():.3f})")
ax[1].set(xlabel="Recall", ylabel="Precision", title="Kurva Precision-Recall (data uji)")
for a in ax: a.legend(); a.grid(alpha=.3)
fig.tight_layout(); fig.savefig(FIGURES / "09_roc_pr.png", dpi=150); plt.close(fig)

# --- confusion matrix ---
r = ringkas_biner(y, yhat)
cm = np.array([[r["tn"], r["fp"]], [r["fn"], r["tp"]]])
fig, ax = plt.subplots(figsize=(4.8, 4.2))
ax.imshow(cm, cmap="Blues")
for i in range(2):
    for j in range(2):
        ax.text(j, i, f"{cm[i, j]:,}".replace(",", "."), ha="center", va="center", fontsize=13,
                color="white" if cm[i, j] > cm.max() / 2 else "black")
ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Selesai", "Batal"], yticklabels=["Selesai", "Batal"],
       xlabel="Prediksi", ylabel="Aktual", title=f"Confusion matrix RF (ambang {THR:.2f})")
fig.tight_layout(); fig.savefig(FIGURES / "10_confusion_matrix.png", dpi=150); plt.close(fig)

# --- perbandingan model ---
u = metrik[metrik["split"] == "uji"].set_index("model")[["pr_auc", "roc_auc", "f1"]]
ax = u.plot.bar(figsize=(7.5, 4.5), rot=15); ax.set(title="Perbandingan model pada data uji", ylabel="Skor"); ax.grid(axis="y", alpha=.3)
plt.tight_layout(); plt.savefig(FIGURES / "11_perbandingan_model.png", dpi=150); plt.close()

# --- feature importance (agregat per fitur asal) ---
imp = pd.read_csv(TABLES / "feature_importance_agregat.csv").head(15).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 5))
ax.barh(imp["fitur_induk"], imp["importance"]); ax.set(xlabel="Importance (bawaan Random Forest)", title="Fitur paling dipakai model")
fig.tight_layout(); fig.savefig(FIGURES / "12_feature_importance.png", dpi=150); plt.close(fig)

# --- error analysis per segmen ---
m = uji.merge(df[["order_id", "pulau", "cod", "tier_kirim", "kategori_utama"]], on="order_id", how="left")
m["pred"] = (m["proba_rf"] >= THR).astype(int)
m["tier_kirim"] = m["tier_kirim"].fillna("Tidak diketahui")
m["kategori_utama"] = m["kategori_utama"].fillna("Tidak diketahui")
top_kat = m["kategori_utama"].value_counts().head(8).index
hasil = [{"jenis": "Seluruh data uji", "segmen": "Semua", **ringkas_biner(m["y_true"], m["pred"])}]
for jenis in ["pulau", "cod", "tier_kirim", "kategori_utama"]:
    for seg, g in m.groupby(jenis):
        if jenis == "kategori_utama" and seg not in top_kat:
            continue
        hasil.append({"jenis": jenis, "segmen": seg, **ringkas_biner(g["y_true"], g["pred"])})
ea = pd.DataFrame(hasil)
ea.to_csv(TABLES / "error_analysis_segmen.csv", index=False)

s = ea[ea["jenis"].isin(["pulau", "cod"])]
fig, ax = plt.subplots(figsize=(7.5, 4.5))
xs = np.arange(len(s)); ax.bar(xs - .2, s["recall"], .4, label="Recall"); ax.bar(xs + .2, s["fpr"], .4, label="FPR")
ax.set_xticks(xs); ax.set_xticklabels(s["segmen"]); ax.set(title="Recall dan FPR per segmen (data uji)"); ax.legend(); ax.grid(axis="y", alpha=.3)
fig.tight_layout(); fig.savefig(FIGURES / "13_error_analysis_segmen.png", dpi=150); plt.close(fig)

# --- trade-off ambang pada data uji (INFORMASI untuk penilaian risiko, bukan untuk memilih ambang) ---
to = []
for t in np.round(np.arange(0.30, 0.751, 0.05), 2):
    p = (uji["proba_rf"].values >= t).astype(int)
    to.append({"ambang": t, "persen_ditandai": p.mean(), **ringkas_biner(y, p)})
pd.DataFrame(to).to_csv(TABLES / "ambang_tradeoff_uji.csv", index=False)
print("Selesai 07.")
