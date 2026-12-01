"""Tahap 06: feature engineering, split temporal, baseline, Logistic Regression, Random Forest.

Input : data/processed/ecom_clean.csv
Output: tables/prediksi_validasi_uji.csv, tables/ambang_validasi.csv, tables/ambang_terpilih.csv,
        tables/cv_random_forest.csv, tables/feature_importance.csv, tables/feature_importance_agregat.csv
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score

from modeling_utils import (CAT_FEATURES, EXPECTED, FEATURES, SEED, TABLES, load_data,
                            make_logreg, make_rf, split_temporal)

np.random.seed(SEED)
df = load_data()
train, val, test = split_temporal(df)

# --- pemeriksaan konsistensi dengan laporan Tugas 3 ---
cek = {"n_total": len(df), "n_batal": int(df["is_batal"].sum()),
       "n_train": len(train), "n_val": len(val), "n_test": len(test)}
for k, v in cek.items():
    status = "OK" if v == EXPECTED[k] else f"BEDA (laporan: {EXPECTED[k]})"
    print(f"{k:8s} = {v:6d}  {status}")

Xtr, ytr = train[FEATURES], train["is_batal"].astype(int)
Xva, yva = val[FEATURES], val["is_batal"].astype(int)
Xte, yte = test[FEATURES], test["is_batal"].astype(int)

# --- model ---
lr = make_logreg().fit(Xtr, ytr)
rf = make_rf().fit(Xtr, ytr)

# --- ambang: dipilih pada data VALIDASI (F1 kelas Batal), data uji tidak dipakai ---
p_val = rf.predict_proba(Xva)[:, 1]
grid = np.round(np.arange(0.05, 0.951, 0.01), 2)
f1s = [f1_score(yva, (p_val >= t).astype(int), zero_division=0) for t in grid]
best = float(grid[int(np.argmax(f1s))])
pd.DataFrame({"ambang": grid, "f1_validasi": f1s}).to_csv(TABLES / "ambang_validasi.csv", index=False)
pd.DataFrame({"ambang": [best], "f1_validasi": [max(f1s)]}).to_csv(TABLES / "ambang_terpilih.csv", index=False)
print(f"Ambang terpilih (validasi): {best:.2f}  (laporan Tugas 3: 0,53)")
print(f"PR-AUC validasi RF = {average_precision_score(yva, p_val):.3f} (laporan: 0,298)")
print(f"PR-AUC validasi LR = {average_precision_score(yva, lr.predict_proba(Xva)[:, 1]):.3f} (laporan: 0,254)")

# --- prediksi validasi + uji ---
pred = []
for nama, d, X in [("validasi", val, Xva), ("uji", test, Xte)]:
    pred.append(pd.DataFrame({"order_id": d["order_id"].values, "split": nama, "periode": d["periode"].values,
                              "y_true": d["is_batal"].astype(int).values,
                              "proba_rf": rf.predict_proba(X)[:, 1],
                              "proba_lr": lr.predict_proba(X)[:, 1]}))
pd.concat(pred).to_csv(TABLES / "prediksi_validasi_uji.csv", index=False)

# --- 5-fold stratified CV pada data latih (hanya pemeriksaan kestabilan) ---
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
cv = cross_val_score(make_rf(), Xtr, ytr, cv=skf, scoring="average_precision")
pd.DataFrame({"fold": range(1, 6), "pr_auc": cv}).to_csv(TABLES / "cv_random_forest.csv", index=False)
print(f"CV PR-AUC RF (latih): {cv.mean():.3f} +/- {cv.std():.3f}")

# --- feature importance bawaan Random Forest (pola prediktif, bukan sebab-akibat) ---
names = rf.named_steps["prep"].get_feature_names_out()
imp = pd.DataFrame({"fitur": names, "importance": rf.named_steps["clf"].feature_importances_})


def induk(n):
    if n.startswith("num__"):
        return n[5:]
    for c in CAT_FEATURES:
        if n.startswith(f"cat__{c}_"):
            return c
    return n


imp["fitur_induk"] = imp["fitur"].map(induk)
imp.sort_values("importance", ascending=False).to_csv(TABLES / "feature_importance.csv", index=False)
(imp.groupby("fitur_induk", as_index=False)["importance"].sum()
    .sort_values("importance", ascending=False).to_csv(TABLES / "feature_importance_agregat.csv", index=False))
print("Selesai 06.")
