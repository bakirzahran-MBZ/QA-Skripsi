"""Pipeline analisis sesuai Bab 3: persiapan data, Random Forest, dan evaluasi."""

import io
import os
import re

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline
from scipy import stats
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split

SEED = 42
KELAS = ["Rendah", "Sedang", "Tinggi"]
KARAKTERISTIK = ["Effectiveness", "Efficiency", "Satisfaction", "Freedom from Risk", "Context Coverage"]
MIN_PER_KELAS = 8  # agar 5-fold dan SMOTE tetap dapat dijalankan

# (kode, modul, karakteristik, indikator, pernyataan); urutannya = urutan kolom kuesioner.
_E, _F, _S, _R, _C = KARAKTERISTIK
BUTIR = pd.DataFrame(
    [
        ("Q1", "KRS", _E, "Task Completed", "KRS saya dapat terselesaikan dengan baik pada SIA, tanpa hambatan berarti."),
        ("R1", "KRS", _E, "Task Completed", "KRS saya sering tidak terselesaikan dengan baik pada SIA, karena berbagai kendala."),
        ("Q2", "KRS", _E, "Objectives Achieved", "Fitur yang tersedia pada KRS membantu saya menyusun kombinasi mata kuliah sesuai rencana studi saya secara keseluruhan."),
        ("Q3", "KRS", _E, "Errors in Task", "KRS saya pada sistem sesuai dengan rencana studi saya, tanpa kesalahan data."),
        ("Q4", "KRS", _F, "Task Time", "Sistem menampilkan informasi KRS saya dengan cepat."),
        ("Q5", "KRS", _F, "Unnecessary Actions", "Proses terkait KRS pada SIA (mengisi maupun memeriksa) hanya memerlukan langkah-langkah yang perlu saja."),
        ("Q6", "KRS", _F, "Fatigue", "Proses terkait KRS melalui sistem terasa ringan dan nyaman."),
        ("Q7", "KRS", _S, "User Trust", "Saya percaya SIA secara umum dapat diandalkan untuk mengelola proses akademik saya."),
        ("Q8", "KRS", _R, "Economic Risk Mitigation", "Saya yakin data KRS saya tidak akan hilang, rusak, atau berubah tanpa sepengetahuan saya akibat kegagalan sistem."),
        ("Q9", "KRS", _C, "Flexible Context & Proficiency Independence", "Saya bisa mengakses dan memeriksa KRS saya dari HP/laptop tanpa bantuan orang lain."),
        ("R5", "KRS", _C, "Flexible Context & Proficiency Independence", "Saya kesulitan mengakses atau memeriksa KRS dari HP/laptop tanpa bantuan orang lain."),
        ("Q10", "Nilai", _E, "Task Completed", "Saya dapat melihat nilai akhir semua mata kuliah tanpa gangguan."),
        ("Q11", "Nilai", _F, "Task Time", "Waktu yang saya perlukan untuk melihat nilai akademik melalui sistem tergolong singkat."),
        ("Q12", "Nilai", _S, "User Trust", "Saya percaya bahwa nilai akademik yang ditampilkan pada fitur ini akurat dan sesuai dengan hasil penilaian dosen."),
        ("R3", "Nilai", _S, "User Trust", "Saya merasa ragu terhadap keakuratan nilai akademik yang ditampilkan pada sistem."),
        ("Q13", "Nilai", _S, "Physical Comfort", "Tampilan transkrip nilai cukup jelas dan mudah dibaca/dipahami pada sistem."),
        ("Q14", "Nilai", _R, "Economic Risk Mitigation", "Saya yakin kesalahan input nilai pada sistem (jika terjadi) dapat dikoreksi tanpa merugikan saya secara akademik (misal terhadap IPK)."),
        ("Q15", "Nilai", _C, "Flexible Context of Use", "Saya bisa mengunduh transkrip nilai kapan saja dari perangkat saya."),
        ("Q16", "Jadwal", _E, "Task Completed", "Saya dapat menyelesaikan pencarian dan pengecekan jadwal perkuliahan dengan mudah melalui sistem."),
        ("Q17", "Jadwal", _F, "Task Time", "Saya tidak perlu waktu lama untuk menemukan jadwal saya pada sistem."),
        ("R2", "Jadwal", _F, "Task Time", "Saya membutuhkan waktu cukup lama untuk menemukan jadwal perkuliahan saya pada sistem."),
        ("Q18", "Jadwal", _F, "Unnecessary Actions", "Semua tindakan yang saya lakukan untuk melihat jadwal perkuliahan pada sistem terasa relevan dan tidak membuang waktu."),
        ("Q19", "Jadwal", _S, "Overall Satisfaction", "Secara keseluruhan, fitur Jadwal Perkuliahan telah memenuhi kebutuhan saya untuk melihat dan memahami jadwal kuliah."),
        ("Q20", "Jadwal", _R, "Economic Risk Mitigation", "Saya yakin jadwal yang ditampilkan sistem akurat, sehingga saya tidak berisiko salah hadir kuliah/ujian akibat kesalahan sistem."),
        ("Q21", "Jadwal", _C, "Context Completeness", "Fitur jadwal perkuliahan menyediakan seluruh detail yang saya butuhkan, seperti waktu, ruang, dan dosen pengampu."),
        ("Q22", "Pembayaran", _E, "Task Completed", "Saya dapat menyelesaikan pembayaran biaya perkuliahan pada sistem (SPP, denda, dll.)."),
        ("Q24", "Pembayaran", _F, "Task Time", "Saya dapat melihat informasi pembayaran atau tagihan dengan cepat melalui fitur ini."),
        ("Q23", "Pembayaran", _S, "Feature Utilization", "Fitur-fitur yang tersedia dalam pembayaran/tagihan membantu saya menyelesaikan proses administrasi keuangan dengan lebih mudah."),
        ("Q25", "Pembayaran", _R, "Economic Risk Mitigation", "Saya yakin tidak akan mengalami kesalahan tagihan (SPP/denda) yang merugikan saya secara finansial akibat kesalahan sistem."),
        ("R4", "Pembayaran", _R, "Economic Risk Mitigation", "Saya khawatir akan mengalami kesalahan tagihan (SPP/denda) yang merugikan saya secara finansial akibat kesalahan sistem."),
        ("Q26", "Pembayaran", _C, "Context Completeness", "Fitur pembayaran/tagihan menyediakan seluruh detail yang saya butuhkan, seperti jumlah tagihan, status pembayaran, batas waktu pembayaran, dll."),
    ],
    columns=["Butir", "Modul", "Karakteristik", "Indikator", "Pernyataan"],
)
KODE = BUTIR["Butir"].tolist()
NEGATIF = [k for k in KODE if k.startswith("R")]

# Awalan judul kolom profil pada Google Form -> nama singkat
PROFIL = {
    "perguruan tinggi": "Perguruan tinggi",
    "jenis kelamin": "Jenis kelamin",
    "semester saat ini": "Semester",
    "seberapa sering anda menggunakan sia": "Frekuensi penggunaan",
    "modul fitur sia yang paling sering": "Modul tersering",
    "perangkat elektronik apa": "Perangkat",
}
LIKERT = {"sangat tidak setuju": 1, "tidak setuju": 2, "netral": 3, "setuju": 4, "sangat setuju": 5}


class DataTidakSesuai(ValueError):
    """Berkas tidak dapat dianalisis; pesannya ditampilkan ke pengguna."""


def _norm(teks):
    """Samakan judul kolom: buang keterangan '(Karakteristik - Indikator)' dan tanda baca."""
    teks = str(teks)
    for k in KARAKTERISTIK:
        teks = re.sub(rf"\({re.escape(k)}\s*-.*\)\s*$", "", teks, flags=re.I)
    return re.sub(r"[^a-z0-9]+", " ", teks.lower()).strip()


def baca_berkas(isi: bytes, nama: str):
    """Kembalikan (skor asli 31 butir, profil, jumlah baris yang dikeluarkan)."""
    try:
        if nama.lower().endswith(".csv"):
            df = pd.read_csv(io.BytesIO(isi), sep=None, engine="python")
        else:
            df = pd.read_excel(io.BytesIO(isi))
    except Exception as e:
        raise DataTidakSesuai("Berkas tidak dapat dibuka. Pastikan formatnya .xlsx atau .csv dan tidak rusak.") from e
    df = df.dropna(how="all")

    kunci = {k.lower(): k for k in KODE} | {_norm(p): k for k, p in zip(BUTIR["Butir"], BUTIR["Pernyataan"])}
    posisi = {}
    for i, kolom in enumerate(df.columns):
        kode = kunci.get(_norm(kolom))
        if kode and kode not in posisi:
            posisi[kode] = i
    hilang = [k for k in KODE if k not in posisi]
    if hilang:
        raise DataTidakSesuai(
            f"{len(hilang)} dari 31 butir kuesioner tidak ditemukan: {', '.join(hilang)}. "
            "Judul kolom harus sama dengan kuesioner Google Form, atau memakai kode Q1–Q26 dan R1–R5."
        )

    def angka(s):
        teks = s.astype(str).str.strip().str.lower()
        return pd.to_numeric(teks.map(LIKERT).fillna(pd.to_numeric(teks, errors="coerce")))

    skor = pd.DataFrame({k: angka(df.iloc[:, posisi[k]]) for k in KODE})
    sah = skor.isin([1, 2, 3, 4, 5]).all(axis=1)
    if not sah.any():
        raise DataTidakSesuai("Tidak ada baris dengan 31 jawaban lengkap berskala 1–5.")

    profil = pd.DataFrame(index=df.index)
    for awalan, singkat in PROFIL.items():
        for i, kolom in enumerate(df.columns):
            if _norm(kolom).startswith(awalan):
                profil[singkat] = df.iloc[:, i].astype(str).str.strip()
                break
    if "Perguruan tinggi" in profil:
        itpln = profil["Perguruan tinggi"].str.contains(r"institut teknologi pln|\bitpln\b|\bit[\s-]?pln\b", case=False)
        profil["Perguruan tinggi"] = np.where(itpln, "Institut Teknologi PLN", "Perguruan tinggi lain")
    if "Modul tersering" in profil:
        jumlah = profil["Modul tersering"].map(profil["Modul tersering"].value_counts())
        profil["Modul tersering"] = profil["Modul tersering"].where(jumlah > 1, "Lainnya (isian)")

    # Nomor responden = urutan baris pada berkas asli
    nomor = pd.RangeIndex(1, len(df) + 1, name="Responden")
    skor.index = profil.index = nomor
    sah.index = nomor
    return skor[sah].astype(int), profil[sah], int((~sah).sum())


def interpretasi(x):
    """Kriteria Tabel 3.14."""
    for batas, label in ((1.80, "Sangat Tidak Baik"), (2.60, "Tidak Baik"), (3.40, "Cukup"), (4.20, "Baik")):
        if round(x, 2) <= batas:
            return label
    return "Sangat Baik"


def _alpha(d):
    k = d.shape[1]
    return k / (k - 1) * (1 - d.var(ddof=1).sum() / d.sum(axis=1).var(ddof=1))


def _instrumen(X):
    n = len(X)
    t = stats.t.ppf(0.975, n - 2)
    r_tabel = t / np.sqrt(n - 2 + t**2)
    valid = BUTIR[["Butir", "Karakteristik", "Pernyataan"]].copy()
    total = X.sum(axis=1)
    valid["r hitung"] = [X[k].corr(total) for k in KODE]
    valid["r tabel"] = r_tabel
    valid["Keterangan"] = np.where(valid["r hitung"] > r_tabel, "Valid", "Tidak valid")
    rel = []
    for c in KARAKTERISTIK:
        kol = BUTIR.loc[BUTIR["Karakteristik"] == c, "Butir"]
        a = _alpha(X[kol])
        rel.append((c, len(kol), a, "Reliabel" if a >= 0.60 else "Tidak reliabel"))
    return valid, pd.DataFrame(rel, columns=["Karakteristik", "Jumlah butir", "Cronbach's Alpha", "Keterangan"])


def _gqm(X):
    metric = BUTIR.assign(Nilai=X.mean().reindex(KODE).values)
    q = metric.groupby(["Karakteristik", "Indikator"], sort=False).agg(
        Butir=("Butir", ", ".join), Nilai=("Nilai", "mean")).reset_index()
    g = q.groupby("Karakteristik", sort=False)["Nilai"].mean().reindex(KARAKTERISTIK).reset_index()
    m = metric.groupby("Modul", sort=False)["Nilai"].mean().reset_index()
    for d in (q, g, m):
        d["Interpretasi"] = d["Nilai"].map(interpretasi)
    return g, q, m


def _evaluasi(aktual, pred):
    """Accuracy serta precision, recall, dan F1-score makro (Persamaan 2.20-2.24)."""
    p, r, f, n = precision_recall_fscore_support(aktual, pred, labels=KELAS, average=None, zero_division=0)
    metrik = {"Accuracy": accuracy_score(aktual, pred), "Precision makro": p.mean(),
              "Recall makro": r.mean(), "F1-score makro": f.mean()}
    per_kelas = pd.DataFrame({"Kelas": KELAS, "Precision": p, "Recall": r, "F1-score": f, "Jumlah data": n})
    return metrik, per_kelas, confusion_matrix(aktual, pred, labels=KELAS)


def analisis(skor: pd.DataFrame):
    """Jalankan seluruh tahap Bab 3 dan kembalikan dict hasil."""
    n = len(skor)
    X = skor.copy()
    X[NEGATIF] = 6 - X[NEGATIF]  # Persamaan 3.8

    # Skor komposit dan pelabelan kelas M ± SD
    S = X.mean(axis=1)
    M, SD = S.mean(), S.std(ddof=1)
    bawah, atas = M - SD, M + SD
    y = pd.Series(np.select([S < bawah, S > atas], ["Rendah", "Tinggi"], "Sedang"), index=X.index, name="Kelas")
    jumlah = y.value_counts().reindex(KELAS, fill_value=0)
    kurang = [f"{k} ({v} responden)" for k, v in jumlah.items() if v < MIN_PER_KELAS]
    if kurang:
        raise DataTidakSesuai(
            f"Data belum cukup untuk melatih model: kelas {', '.join(kurang)}. "
            f"Setiap kelas membutuhkan sedikitnya {MIN_PER_KELAS} responden."
        )

    # Pembagian 80:20 berstrata. Float agar interpolasi SMOTE tidak dibulatkan.
    X_tr, X_te, y_tr, y_te = train_test_split(X.astype(float), y, test_size=0.2, stratify=y, random_state=SEED)
    n_min = y_tr.value_counts().min()
    k = min(5, int(n_min - np.ceil(n_min / 5)) - 1)
    pipa = Pipeline([("smote", SMOTE(random_state=SEED, k_neighbors=k)), ("rf", RandomForestClassifier(random_state=SEED))])
    grid = GridSearchCV(
        pipa,
        {
            "rf__n_estimators": [100, 200, 500],
            "rf__max_depth": [None, 10, 20],
            "rf__min_samples_split": [2, 5],
            "rf__max_features": ["sqrt"],
        },
        scoring={"f1": "f1_macro", "acc": "accuracy"},
        refit="f1",
        cv=StratifiedKFold(5, shuffle=True, random_state=SEED),
        n_jobs=min(4, os.cpu_count() or 1),
    ).fit(X_tr, y_tr)
    model, i = grid.best_estimator_, grid.best_index_
    sesudah = model.named_steps["smote"].fit_resample(X_tr, y_tr)[1].value_counts().reindex(KELAS)

    # Evaluasi pada data uji
    pred = pd.Series(model.predict(X_te), index=X_te.index)
    peluang = model.predict_proba(X_te).max(axis=1)
    metrik, per_kelas, cm = _evaluasi(y_te, pred)
    # Data latih dievaluasi pada 260 jawaban asli, tanpa data sintetis SMOTE
    metrik_latih, per_kelas_latih, cm_latih = _evaluasi(y_tr, model.predict(X_tr))

    # Hasil setiap kombinasi. Pemilihan model hanya memakai skor validasi; data uji sekadar pembanding.
    kombinasi = []
    for j, par in enumerate(grid.cv_results_["params"]):
        lain = clone(model).set_params(**par, rf__n_jobs=min(4, os.cpu_count() or 1)).fit(X_tr, y_tr)
        mt, _, cm_j = _evaluasi(y_te, lain.predict(X_te))
        cvr = grid.cv_results_
        kombinasi.append({**{a.removeprefix("rf__"): b for a, b in par.items()},
                          "F1 validasi": cvr["mean_test_f1"][j], "SD F1 validasi": cvr["std_test_f1"][j],
                          "Accuracy validasi": cvr["mean_test_acc"][j], "Accuracy uji": mt["Accuracy"],
                          "Precision uji": mt["Precision makro"], "Recall uji": mt["Recall makro"],
                          "F1 uji": mt["F1-score makro"], "confusion": cm_j, "terpilih": j == i})
    kombinasi = pd.DataFrame(kombinasi)
    kombinasi["max_depth"] = [str(b["rf__max_depth"]) for b in grid.cv_results_["params"]]

    # Feature importance: per butir lalu dirata-ratakan per karakteristik (Persamaan 2.25-2.27)
    perm = permutation_importance(model, X_te, y_te, scoring="f1_macro", n_repeats=30, random_state=SEED)
    imp = BUTIR.assign(Gini=model.named_steps["rf"].feature_importances_, Permutation=perm.importances_mean)
    imp_c = imp.groupby("Karakteristik")[["Gini", "Permutation"]].mean().sort_values("Gini", ascending=False).reset_index()

    data = X.assign(**{"Skor komposit": S, "Kelas": y, "Subset": np.where(X.index.isin(X_te.index), "Uji", "Latih")})
    prediksi = pd.DataFrame({"Skor komposit": S[X_te.index], "Kelas aktual": y_te, "Kelas prediksi": pred, "Proporsi suara": peluang})
    prediksi["Hasil"] = np.where(prediksi["Kelas aktual"] == prediksi["Kelas prediksi"], "Benar", "Salah")

    pembagian = pd.DataFrame({
        "Kelas": KELAS,
        "Data latih": y_tr.value_counts().reindex(KELAS).values,
        "Data uji": y_te.value_counts().reindex(KELAS, fill_value=0).values,
        "Jumlah": jumlah.values,
        "Data latih setelah SMOTE": sesudah.values,
    })
    validitas, reliabilitas = _instrumen(X)
    goal, question, modul = _gqm(X)
    cv = grid.cv_results_
    return {
        "n": n, "M": M, "SD": SD, "bawah": bawah, "atas": atas,
        "pembagian": pembagian, "data": data, "prediksi": prediksi.sort_index(), "rf": model.named_steps["rf"],
        "parameter": {a.removeprefix("rf__"): b for a, b in grid.best_params_.items()},
        "cv": {"F1-score makro": (cv["mean_test_f1"][i], cv["std_test_f1"][i]),
               "Accuracy": (cv["mean_test_acc"][i], cv["std_test_acc"][i])},
        "kombinasi": kombinasi,
        "metrik": metrik, "per_kelas": per_kelas, "confusion": cm,
        "metrik_latih": metrik_latih, "per_kelas_latih": per_kelas_latih, "confusion_latih": cm_latih,
        "importance_butir": imp.sort_values("Gini", ascending=False).reset_index(drop=True),
        "importance_karakteristik": imp_c,
        "validitas": validitas, "reliabilitas": reliabilitas,
        "goal": goal, "question": question, "modul": modul,
    }


def ke_excel(h) -> bytes:
    """Rangkum hasil ke satu berkas Excel."""
    buf = io.BytesIO()
    def tabel_cm(z):
        return pd.DataFrame(z, index=[f"Aktual {k}" for k in KELAS], columns=[f"Prediksi {k}" for k in KELAS])

    banding = pd.DataFrame({"Data latih": h["metrik_latih"], "Data uji": h["metrik"]}).rename_axis("Metrik")
    ringkas = pd.DataFrame(
        [("Jumlah responden", h["n"]), ("Rata-rata skor (M)", h["M"]), ("Simpangan baku (SD)", h["SD"]),
         ("Batas bawah", h["bawah"]), ("Batas atas", h["atas"]), *h["metrik"].items(),
         *((k, str(v)) for k, v in h["parameter"].items())], columns=["Keterangan", "Nilai"])
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        ringkas.to_excel(w, sheet_name="Ringkasan", index=False)
        h["pembagian"].to_excel(w, sheet_name="Pembagian Data", index=False)
        h["data"][h["data"]["Subset"] == "Latih"].to_excel(w, sheet_name="Data Latih")
        h["data"][h["data"]["Subset"] == "Uji"].to_excel(w, sheet_name="Data Uji")
        h["prediksi"].to_excel(w, sheet_name="Prediksi Data Uji")
        h["kombinasi"].drop(columns="confusion").to_excel(w, sheet_name="Grid Search", index=False)
        banding.to_excel(w, sheet_name="Evaluasi Latih vs Uji")
        tabel_cm(h["confusion_latih"]).to_excel(w, sheet_name="Confusion Matrix Latih")
        tabel_cm(h["confusion"]).to_excel(w, sheet_name="Confusion Matrix Uji")
        h["per_kelas_latih"].to_excel(w, sheet_name="Metrik Kelas Latih", index=False)
        h["per_kelas"].to_excel(w, sheet_name="Metrik Kelas Uji", index=False)
        h["importance_karakteristik"].to_excel(w, sheet_name="Importance Karakteristik", index=False)
        h["importance_butir"].to_excel(w, sheet_name="Importance Butir", index=False)
        h["question"].to_excel(w, sheet_name="GQM", index=False)
        h["validitas"].to_excel(w, sheet_name="Validitas", index=False)
        h["reliabilitas"].to_excel(w, sheet_name="Reliabilitas", index=False)
    return buf.getvalue()
