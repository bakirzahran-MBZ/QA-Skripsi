# Dashboard Klasifikasi Kualitas Penggunaan SIA

Aplikasi Streamlit yang menampilkan hasil penelitian sesuai Bab 3: pelabelan M ± SD, pembagian 80:20 berstrata,
SMOTE pada data latih, Random Forest dengan grid search 5-fold, evaluasi, dan feature importance.

| Berkas | Isi |
|---|---|
| `app.py` | Tampilan web (8 halaman) |
| `analisis.py` | Perhitungan Bab 3 |
| `data/data_penelitian.xlsx` | Data bawaan 326 responden, tanpa nama, waktu, prodi, dan jawaban terbuka |
| `requirements.txt` | Versi pustaka |

## Menjalankan di laptop

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Deploy ke Streamlit Community Cloud

1. Buat repositori kosong di https://github.com/new, misalnya `dashboard-sia`.
2. Dari folder ini, jalankan (ganti `USERNAME`):

   ```powershell
   git init -b main
   git add .
   git commit -m "Dashboard kualitas penggunaan SIA"
   git remote add origin https://github.com/USERNAME/dashboard-sia.git
   git push -u origin main
   ```

3. Buka https://share.streamlit.io, masuk dengan GitHub, lalu pilih **Create app**.
4. Pilih repositori tadi, branch `main`, dan main file `app.py`.
5. Di **Advanced settings**, pilih Python 3.14 (sama dengan penelitian), lalu **Deploy**.

## Memperbarui data

- **Sementara:** unggah berkas di panel kiri. Hasil dihitung ulang untuk sesi browser itu saja.
- **Permanen:** ganti `data/data_penelitian.xlsx`, lalu commit dan push. Hapus dahulu kolom nama dan data pribadi lain.

Berkas harus memuat 31 butir dengan judul kolom yang sama seperti Google Form, atau kode Q1–Q26 dan R1–R5.
Isi R1–R5 dengan skor asli karena aplikasi yang membaliknya. Urutan kolom bebas.
