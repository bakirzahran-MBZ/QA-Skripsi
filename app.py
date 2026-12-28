"""Dashboard hasil klasifikasi kualitas penggunaan SIA (Random Forest)."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analisis import BUTIR, KELAS, KODE, DataTidakSesuai, analisis, baca_berkas, interpretasi, ke_excel

DATA_BAWAAN = Path(__file__).parent / "data" / "data_penelitian.xlsx"
WARNA = {"Rendah": "#eb6834", "Sedang": "#2a78d6", "Tinggi": "#1baf7a"}
BIRU, TINTA, REDUP, GARIS = "#1757ac", "#191919", "#5c6670", "#e7e7e7"
RAMP = [[0, "#f3f8fe"], [0.5, "#84b9f3"], [1, "#338ced"]]
POLOS = {"displayModeBar": False, "showTips": False}

st.set_page_config(page_title="Kualitas Penggunaan SIA", page_icon=":material/school:", layout="wide")
st.html("""<style>
.block-container {max-width: 1180px; padding-top: 5rem; padding-bottom: 4rem;}
[data-testid="stMetric"] {border-top: 3px solid #1757ac; padding: .7rem 0 0;}
[data-testid="stMetricValue"] {font-weight: 600;}
h1 {font-size: 2rem !important; line-height: 1.25 !important; text-wrap: balance;}
h2 {font-size: 1.35rem !important; padding-top: 1.6rem !important;}
.redup {color: #5c6670; font-size: .9rem;}
.legenda {display: flex; flex-wrap: wrap; gap: .6rem 2rem; margin-top: .8rem;}
.legenda .angka {font-size: 1.5rem; font-weight: 600;}
.legenda i {display: inline-block; width: 14px; height: 14px; border-radius: 50%; margin-right: .5rem;}
.poin {background: #e9f1fb; border-radius: 10px; padding: 1.3rem 1.7rem 1.2rem; margin: .3rem 0 .6rem;}
.poin .label {color: #1757ac; font-weight: 600; font-size: .95rem;}
.poin .inti {font-size: 1.6rem; font-weight: 700; line-height: 1.3; margin: .15rem 0 .7rem; text-wrap: balance;}
.poin ul {margin: 0; padding-left: 1.2rem;}
.poin li {margin: .25rem 0; line-height: 1.5;}
.simpul {display: grid; grid-template-columns: 190px 1fr; gap: .4rem 2rem; padding: 1.4rem 0; border-bottom: 1px solid #dfe5ec; align-items: start;}
.simpul .nilai {font-size: 2.3rem; font-weight: 700; color: #1757ac; line-height: 1.1;}
.simpul h3 {font-size: 1.2rem; margin: 0; padding: 0 0 .35rem; line-height: 1.35;}
.simpul p {margin: 0; line-height: 1.6; max-width: 70ch;}
.baris {display: grid; grid-template-columns: 150px 1fr; gap: .5rem 1rem; align-items: center; padding: .7rem 0; border-bottom: 1px solid #e7e7e7;}
.titik {display: flex; flex-wrap: wrap; gap: 5px;}
.ttk {width: 23px; height: 23px; border-radius: 50%; font-size: 13px; line-height: 23px; text-align: center; color: #0b0b0b;}
.ttk.salah {background: #fff; box-shadow: inset 0 0 0 2px #191919; font-weight: 700;}
.alur {display: flex; align-items: center; gap: .8rem; margin: .6rem 0;}
.cabang {flex: 1; display: grid; grid-template-columns: 1fr auto 1.2fr auto 1fr; gap: .8rem; align-items: center;}
.kotak {border: 1px solid #c9d3de; border-radius: 8px; padding: .8rem 1rem; line-height: 1.35;}
.kotak b {display: block; font-size: 1.7rem; line-height: 1.15;}
.kotak.isi {background: #e4effc; border-color: #9dc8f7;}
.kotak.uji {background: #f3f6fa;}
.panah {color: #5c6670; font-size: 1.3rem;}
@media (max-width: 760px) {
  .alur {flex-direction: column; align-items: stretch;}
  .cabang {grid-template-columns: 1fr;}
  .panah {text-align: center; transform: rotate(90deg);}
  .panah + .kotak + .kotak.uji {margin-top: 1.5rem;}
  .baris, .simpul {grid-template-columns: 1fr;}
  .poin {padding: 1.1rem 1.1rem;}
  .poin .inti {font-size: 1.3rem;}
}
</style>""")


# ---------- Pembantu ----------
def ang(x, d=2):
    """Format angka Indonesia: 1.234,56"""
    return f"{x:,.{d}f}".translate(str.maketrans(",.", ".,"))


def pct(x, d=1):
    return ang(x * 100, d) + "%"


def tabel(df, desimal=None, persen=(), tinggi=None, indeks=False):
    """Tabel dengan angka berformat Indonesia."""
    fmt = {k: (lambda v, d=d: ang(v, d)) for k, d in (desimal or {}).items()}
    fmt |= {k: pct for k in persen}
    st.dataframe(df.style.format(fmt), hide_index=not indeks, width="stretch",
                 **({"height": tinggi} if tinggi else {}))


def rapikan(fig, tinggi, legenda=False):
    fig.update_layout(
        height=tinggi, margin=dict(l=0, r=10, t=30 if legenda else 6, b=0), separators=",.",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=legenda,
        font=dict(color=TINTA, size=13), bargap=0.35, barcornerradius=4, dragmode=False,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, traceorder="normal"),
        hoverlabel=dict(bgcolor="white", font_color=TINTA),
    )
    fig.update_xaxes(gridcolor=GARIS, zerolinecolor="#c2c2c2", tickfont_color=REDUP, fixedrange=True)
    fig.update_yaxes(gridcolor=GARIS, zerolinecolor="#c2c2c2", fixedrange=True, automargin=True)
    return fig


def batang(label, nilai, teks, warna=BIRU, tinggi=None, rentang=None, hover=None):
    """Batang horizontal dengan label nilai langsung; urutan pertama berada di atas."""
    fig = go.Figure(go.Bar(
        x=list(nilai), y=list(label), orientation="h", marker_color=warna, text=list(teks),
        textposition="outside", cliponaxis=False, customdata=hover if hover is not None else list(teks),
        hovertemplate="%{y}<br>%{customdata}<extra></extra>"))
    rapikan(fig, tinggi or 44 * len(label) + 20)
    maks = max(max(nilai), 0)
    fig.update_xaxes(visible=False, range=rentang or [min(nilai) - maks * 0.28 if min(nilai) < 0 else 0, maks * 1.38])
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    st.plotly_chart(fig, width="stretch", config=POLOS)


@st.cache_data(show_spinner="Melatih Random Forest dan mengevaluasi data uji…", max_entries=8, ttl="6h")
def proses(isi: bytes, nama: str):
    skor, profil, dibuang = baca_berkas(isi, nama)
    hasil = analisis(skor)
    return hasil, profil, dibuang, ke_excel(hasil)


@st.cache_data
def templat() -> bytes:
    import io
    buf = io.BytesIO()
    pd.DataFrame(columns=BUTIR["Pernyataan"]).to_excel(buf, index=False)
    return buf.getvalue()


# ---------- Visual ----------
def orang(p):
    """Seratus ikon orang; setiap ikon mewakili 1% responden."""
    persen = p["Jumlah"] / p["Jumlah"].sum() * 100
    isi = persen.astype(int)
    for i in (persen - isi).sort_values(ascending=False).index[: 100 - int(isi.sum())]:
        isi[i] += 1
    warna = [WARNA[k] for k, n in zip(p["Kelas"], isi) for _ in range(n)]
    ikon = "".join(
        f'<g transform="translate({(i % 20) * 24 + 3},{(i // 20) * 40 + 2})" fill="{w}">'
        '<circle cx="9" cy="6" r="5.5"/><path d="M0 33V21a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8v12z"/></g>'
        for i, w in enumerate(warna))
    ket = "".join(
        f'<div><div class="angka"><i style="background:{WARNA[k]}"></i>{pct(j / p["Jumlah"].sum())}</div>'
        f'<div class="redup">{k} · {ang(j, 0)} orang</div></div>' for k, j in zip(p["Kelas"], p["Jumlah"]))
    # st.html membuang SVG, jadi gambarnya ditampilkan lewat st.image
    st.image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 482 200" width="964" height="400">{ikon}</svg>',
             width="stretch")
    st.html(f'<div class="legenda">{ket}</div>')


def histogram_skor():
    """Sebaran skor komposit, diwarnai menurut kelas, dengan garis batas."""
    fig = go.Figure()
    for c in KELAS:
        s = H["data"].loc[H["data"]["Kelas"] == c, "Skor komposit"]
        fig.add_histogram(x=s, name=c, marker=dict(color=WARNA[c], line=dict(color="white", width=1)),
                          xbins=dict(start=1, end=5.1, size=0.1),
                          hovertemplate=f"{c}, skor %{{x}}: %{{y}} orang<extra></extra>")
    rapikan(fig, 300, legenda=True).update_layout(barmode="stack", bargap=0, barcornerradius=0, margin_t=60)
    for x, t, a in ((H["bawah"], "Batas bawah", "right"), (H["atas"], "Batas atas", "right")):
        fig.add_vline(x=x, line=dict(color=TINTA, width=1, dash="dot"))
        fig.add_annotation(x=x, y=1.0, yref="paper", yanchor="bottom", xanchor=a, showarrow=False,
                           text=f"{t} {ang(x)}", font=dict(size=12, color=REDUP))
    fig.update_layout(legend_y=1.12)
    fig.update_xaxes(title="Skor komposit", showgrid=False,
                     range=[max(1, H["data"]["Skor komposit"].min() - 0.1), 5.15])
    fig.update_yaxes(title="Jumlah responden")
    st.plotly_chart(fig, width="stretch", config=POLOS)


def skala(g):
    """Posisi nilai pada skala 1-5 dengan pita interpretasi."""
    pita = [(1, 1.8, "Sangat<br>tidak baik"), (1.8, 2.6, "Tidak<br>baik"), (2.6, 3.4, "Cukup"),
            (3.4, 4.2, "Baik"), (4.2, 5, "Sangat<br>baik")]
    fig = go.Figure()
    for (a, b, t), w in zip(pita, ["#f6f8fa", "#edf2f7", "#e1eaf4", "#d0e1f5", "#b9d3f2"]):
        fig.add_vrect(x0=a, x1=b, fillcolor=w, line_width=0, layer="below")
        fig.add_annotation(x=(a + b) / 2, y=1.02, yref="paper", yanchor="bottom", text=t, showarrow=False,
                           font=dict(size=11, color=REDUP))
    fig.add_scatter(x=g["Nilai"], y=g["Karakteristik"], mode="markers+text", text=[f"<b>{ang(v)}</b>" for v in g["Nilai"]],
                    textposition="middle left", marker=dict(size=16, color=BIRU, line=dict(color="white", width=2)),
                    customdata=g["Interpretasi"], hovertemplate="%{y}: %{text} (%{customdata})<extra></extra>")
    rapikan(fig, 300).update_layout(margin_t=44)
    fig.update_xaxes(range=[1, 5], tickvals=[1, 2, 3, 4, 5], showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    st.plotly_chart(fig, width="stretch", config=POLOS)


def donat(label, nilai, warna, tengah, tinggi=250, legenda=False):
    fig = go.Figure(go.Pie(labels=label, values=nilai, hole=0.72, sort=False, direction="clockwise",
                           marker=dict(colors=warna, line=dict(color="white", width=2)),
                           textinfo="none" if not legenda else "percent", textposition="outside",
                           hovertemplate="%{label}: %{value} (%{percent})<extra></extra>"))
    rapikan(fig, tinggi, legenda=legenda)
    fig.add_annotation(text=tengah, showarrow=False, font_size=14, x=0.5, y=0.5)
    st.plotly_chart(fig, width="stretch", config=POLOS)


def titik_uji():
    """Satu lingkaran = satu data uji; terisi bila benar, silang bila salah."""
    baris = ""
    for k in KELAS:
        d = H["prediksi"][H["prediksi"]["Kelas aktual"] == k].sort_values("Hasil")
        benar = int((d["Hasil"] == "Benar").sum())
        ttk = "".join(
            f'<span class="ttk" style="background:{WARNA[k]}" title="Responden {i}: benar">✓</span>' if h == "Benar" else
            f'<span class="ttk salah" title="Responden {i}: diprediksi {q}">✕</span>'
            for i, h, q in zip(d.index, d["Hasil"], d["Kelas prediksi"]))
        baris += (f'<div class="baris"><div><b>{k}</b><div class="redup">{benar} dari {len(d)} dikenali</div></div>'
                  f'<div class="titik">{ttk}</div></div>')
    st.html(baris)


def matriks(cm, tinggi=340, kunci=None):
    """Confusion matrix; warna = persentase dari jumlah data kelas aktual agar latih dan uji sebanding."""
    porsi = cm / cm.sum(axis=1, keepdims=True).clip(min=1)
    fig = go.Figure(go.Heatmap(
        z=porsi, x=KELAS, y=KELAS, zmin=0, zmax=1, colorscale=RAMP, showscale=False, xgap=3, ygap=3,
        text=[[f"<b>{v}</b><br>{pct(q, 0)}" for v, q in zip(a, b)] for a, b in zip(cm, porsi)],
        texttemplate="%{text}", textfont=dict(size=15, color="#0b0b0b"), customdata=cm,
        hovertemplate="Aktual %{y}, diprediksi %{x}: %{customdata} data<extra></extra>"))
    for i in range(len(KELAS)):  # bingkai diagonal = prediksi benar
        fig.add_shape(type="rect", x0=i - .48, x1=i + .48, y0=i - .48, y1=i + .48, line=dict(color=BIRU, width=2))
    rapikan(fig, tinggi)
    fig.update_xaxes(title="Kelas prediksi", showgrid=False)
    fig.update_yaxes(title="Kelas aktual", autorange="reversed", showgrid=False)
    st.plotly_chart(fig, width="stretch", config=POLOS, key=kunci)


def banding_metrik():
    """Empat metrik data latih dan data uji berdampingan."""
    fig = go.Figure()
    for nama, m, w in (("Data latih", H["metrik_latih"], "#9dc8f7"), ("Data uji", H["metrik"], BIRU)):
        fig.add_bar(name=nama, x=list(m), y=list(m.values()), marker_color=w, text=[pct(v) for v in m.values()],
                    textposition="outside", cliponaxis=False, textangle=0,
                    hovertemplate=f"{nama}, %{{x}}: %{{text}}<extra></extra>")
    rapikan(fig, 340, legenda=True).update_layout(barmode="group", bargap=0.3, bargroupgap=0.06)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(range=[0, 1.08], tickvals=[0, .25, .5, .75, 1], tickformat=".0%")
    st.plotly_chart(fig, width="stretch", config=POLOS)


def peta_panas():
    """Rata-rata setiap modul x karakteristik."""
    d = BUTIR.assign(Nilai=H["data"][KODE].mean().values)
    t = d.pivot_table(index="Modul", columns="Karakteristik", values="Nilai").loc[
        list(dict.fromkeys(BUTIR["Modul"])), H["goal"]["Karakteristik"]]
    fig = go.Figure(go.Heatmap(
        z=t, x=[c.replace(" ", "<br>", 1) for c in t.columns], y=t.index, colorscale=RAMP, showscale=False, xgap=3, ygap=3,
        text=[[ang(v) for v in r] for r in t.values], texttemplate="%{text}", textfont=dict(size=16, color="#0b0b0b"),
        hovertemplate="Modul %{y}: %{text}<extra></extra>"))
    rapikan(fig, 300)
    fig.update_xaxes(side="top", showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    st.plotly_chart(fig, width="stretch", config=POLOS)
    return t.stack()


def profil_kelas():
    """Rata-rata setiap karakteristik pada masing-masing kelas."""
    kar = H["goal"]["Karakteristik"].tolist()
    d = pd.DataFrame({c: H["data"][BUTIR.loc[BUTIR["Karakteristik"] == c, "Butir"]].mean(axis=1) for c in kar})
    t = d.groupby(H["data"]["Kelas"]).mean().reindex(KELAS)
    fig = go.Figure()
    for k in KELAS:
        fig.add_bar(name=k, x=[c.replace(" ", "<br>", 1) for c in kar], y=t.loc[k], marker_color=WARNA[k],
                    text=[ang(v) for v in t.loc[k]], textposition="outside", cliponaxis=False, textangle=0,
                    hovertemplate=f"{k}, %{{x}}: %{{text}}<extra></extra>")
    rapikan(fig, 340, legenda=True).update_layout(barmode="group", bargap=0.25, bargroupgap=0.06)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(range=[0, 5.4], tickvals=[0, 1, 2, 3, 4, 5])
    st.plotly_chart(fig, width="stretch", config=POLOS)


def kelas_berurutan():
    """Benar bila Rendah < Sedang < Tinggi pada setiap karakteristik."""
    d = pd.DataFrame({c: H["data"][BUTIR.loc[BUTIR["Karakteristik"] == c, "Butir"]].mean(axis=1) for c in H["goal"]["Karakteristik"]})
    t = d.groupby(H["data"]["Kelas"]).mean().reindex(KELAS)
    return bool((t.diff().iloc[1:] > 0).all(axis=None))


def sebaran_jawaban():
    """Komposisi skor 1-5 setiap karakteristik."""
    nama = ["1 (terburuk)", "2", "3", "4", "5 (terbaik)"]
    warna = ["#d9541f", "#f2a583", "#dfe3e7", "#84b9f3", "#1f66bf"]
    kar = H["goal"]["Karakteristik"].tolist()
    porsi = {c: H["data"][BUTIR.loc[BUTIR["Karakteristik"] == c, "Butir"]].stack().value_counts(normalize=True) for c in kar}
    fig = go.Figure()
    for s, (n, w) in enumerate(zip(nama, warna), 1):
        x = [porsi[c].get(s, 0) for c in kar]
        fig.add_bar(name=n, y=kar, x=x, orientation="h", marker=dict(color=w, line=dict(color="white", width=2)),
                    text=[f"{v:.0%}" if v >= 0.05 else "" for v in x], textposition="inside", insidetextanchor="middle",
                    textangle=0, textfont_color="white" if s == 5 else "#0b0b0b",
                    hovertemplate=f"Skor {s}: %{{x:.1%}}<extra>%{{y}}</extra>")
    rapikan(fig, 310, legenda=True).update_layout(barmode="stack", barcornerradius=0)
    fig.update_xaxes(visible=False, range=[0, 1])
    fig.update_yaxes(autorange="reversed", ticksuffix="  ")
    st.plotly_chart(fig, width="stretch", config=POLOS)
    return sum(p.get(4, 0) + p.get(5, 0) for p in porsi.values()) / len(porsi)


# ---------- Temuan ----------
def poin(inti, *bukti):
    """Kotak pembuka halaman: satu kalimat inti dan bukti pendukungnya."""
    st.html(f'<div class="poin"><div class="label">Poin utama</div><div class="inti">{inti}</div>'
            f'<ul>{"".join(f"<li>{b}</li>" for b in bukti if b)}</ul></div>')


def temuan():
    """Angka dan kalimat inti yang dipakai bersama di beberapa halaman."""
    p, c, g, pk = H["pembagian"], H["importance_karakteristik"], H["goal"], H["per_kelas"]
    top = p.loc[p["Jumlah"].idxmax()]
    kuat, lemah = pk.loc[pk["Recall"].idxmax()], pk.loc[pk["Recall"].idxmin()]
    kenal = lambda k: f"{round(k['Recall'] * k['Jumlah data'])} dari {k['Jumlah data']}"
    perm1 = c.loc[c["Permutation"].idxmax(), "Karakteristik"]
    modul = BUTIR.assign(Nilai=H["data"][KODE].mean().values).groupby(["Modul", "Karakteristik"])["Nilai"].mean()
    return {
        "top": top, "porsi_top": top["Jumlah"] / H["n"],
        "benar": int(H["confusion"].trace()), "uji": int(H["confusion"].sum()),
        "acuan": pk["Jumlah data"].max() / pk["Jumlah data"].sum(),  # menebak semua data sebagai kelas terbanyak
        "kelas_acuan": pk.loc[pk["Jumlah data"].idxmax(), "Kelas"],
        "kuat": kuat, "lemah": lemah, "kenal_kuat": kenal(kuat), "kenal_lemah": kenal(lemah),
        "penting": c["Karakteristik"][0], "sepakat": perm1 == c["Karakteristik"][0], "perm1": perm1,
        "tinggi": g.loc[g["Nilai"].idxmax()], "rendah": g.loc[g["Nilai"].idxmin()],
        "modul_rendah": modul.nsmallest(2),
    }


# ---------- Halaman ----------
def ringkasan():
    st.title("Hasil Klasifikasi Kualitas Penggunaan Sistem Informasi Akademik")
    t, p, m = temuan(), H["pembagian"], H["metrik"]
    top = t["top"]
    poin(f"Mayoritas responden berada di kelas {top['Kelas']}, yaitu {ang(top['Jumlah'], 0)} dari {ang(H['n'], 0)} responden ({pct(t['porsi_top'])})",
         f"Random Forest mengklasifikasikan <b>{t['benar']} dari {t['uji']} data uji</b> dengan benar (accuracy {pct(m['Accuracy'])}).",
         f"<b>{t['penting']}</b> adalah karakteristik yang paling berpengaruh terhadap hasil klasifikasi.",
         f"Rata-rata skor kualitas SIA adalah <b>{ang(H['M'])} dari 5</b>, dengan interpretasi {interpretasi(H['M'])}.")

    kiri, kanan = st.columns(2, gap="large")
    with kiri:
        st.header(f"Sekitar {round(t['porsi_top'] * 100)} dari 100 responden berada di kelas {top['Kelas']}")
        orang(p)
        st.caption("Setiap ikon mewakili 1% responden.")
    with kanan:
        st.header("Kelas ditentukan dari skor responden")
        histogram_skor()
        st.caption(f"Sedang berarti skor {ang(H['bawah'])}–{ang(H['atas'])}, yaitu di sekitar rata-rata seluruh responden (M ± SD). "
                   "Kelas menunjukkan posisi relatif antar responden, sedangkan interpretasi skor memakai skala 1–5.")

    st.header("Ketiga kelas berbeda jelas pada semua karakteristik" if kelas_berurutan() else "Skor setiap kelas pada semua karakteristik")
    profil_kelas()
    st.caption("Rata-rata skor 1–5 setiap karakteristik pada masing-masing kelas.")

    st.header(f"{t['tinggi']['Karakteristik']} bernilai tertinggi, {t['rendah']['Karakteristik']} terendah")
    skala(H["goal"].sort_values("Nilai", ascending=False))
    st.page_link(HAL_KESIMPULAN, label="Lihat kesimpulan lengkap", icon=":material/arrow_forward:")


def kesimpulan():
    st.title("Kesimpulan Hasil Penelitian")
    t, p, m, ml = temuan(), H["pembagian"], H["metrik"], H["metrik_latih"]
    top, c = t["top"], H["importance_karakteristik"]
    (va, sa) = H["cv"]["Accuracy"]
    poin(f"Random Forest dapat mengklasifikasikan kualitas penggunaan SIA dengan accuracy {pct(m['Accuracy'])} pada data uji",
         f"Mayoritas responden berada di kelas <b>{top['Kelas']}</b> ({pct(t['porsi_top'])}).",
         f"Karakteristik paling berpengaruh adalah <b>{t['penting']}</b>.")

    sebar = ", ".join(f"{a} {ang(b, 0)} responden ({pct(b / H['n'])})" for a, b in zip(p["Kelas"], p["Jumlah"]))
    peringkat = ("Peringkat pertama ini sama pada Gini importance dan permutation importance." if t["sepakat"] else
                 f"Peringkat ini berdasarkan Gini importance; pada permutation importance peringkat pertama adalah {t['perm1']}.")
    st.html(f"""
    <div class="simpul"><div class="nilai">{pct(t['porsi_top'])}</div><div><h3>Kualitas penggunaan SIA terbagi menjadi tiga kelas, dengan mayoritas {top['Kelas']}</h3>
    <p>Hasil pelabelan {ang(H['n'], 0)} responden: {sebar}. Rata-rata skor keseluruhan {ang(H['M'])} dari 5 ({interpretasi(H['M'])}).</p></div></div>
    <div class="simpul"><div class="nilai">{pct(m['Accuracy'])}</div><div><h3>Model mengklasifikasikan {t['benar']} dari {t['uji']} data uji dengan benar</h3>
    <p>Precision {pct(m['Precision makro'])}, recall {pct(m['Recall makro'])}, dan F1-score {pct(m['F1-score makro'])} (rata-rata makro). Validasi silang 5-fold menghasilkan accuracy {pct(va)} ± {pct(sa)}.</p></div></div>
    <div class="simpul"><div class="nilai">{ang(c['Gini'][0], 4)}</div><div><h3>{t['penting']} paling berpengaruh terhadap hasil klasifikasi</h3>
    <p>Angka tersebut adalah Gini importance rata-rata per butir. Urutan berikutnya: {', '.join(f"{k} ({ang(v, 4)})" for k, v in zip(c['Karakteristik'][1:], c['Gini'][1:]))}. {peringkat}</p></div></div>""")

    kiri, kanan = st.columns(2, gap="large")
    with kiri:
        st.header("Masukan bagi pengelola SIA")
        st.markdown("Bagian dengan nilai kuesioner terendah:\n" + "\n".join(
            f"- **{k}** pada modul **{md}** ({ang(v)}, {interpretasi(v)})" for (md, k), v in t["modul_rendah"].items()))
        st.markdown(f"Secara keseluruhan, karakteristik dengan nilai terendah adalah **{t['rendah']['Karakteristik']}** "
                    f"({ang(t['rendah']['Nilai'])}, {t['rendah']['Interpretasi']}).")
    with kanan:
        st.header("Batasan hasil")
        selisih = (ml["Accuracy"] - m["Accuracy"]) * 100
        batas = [
            f"Kelas **{t['lemah']['Kelas']}** paling sulit dikenali, yaitu {t['kenal_lemah']} data uji. Jumlah respondennya "
            f"{ang(p.set_index('Kelas').loc[t['lemah']['Kelas'], 'Jumlah'], 0)} dari {ang(H['n'], 0)}.",
            f"Accuracy data latih {pct(ml['Accuracy'])}, lebih tinggi {ang(selisih, 1)} poin daripada data uji, sehingga terdapat "
            "gejala overfitting." if selisih > 5 else "",
            "Kelas dibentuk dari skor 31 butir yang juga menjadi fitur. Hasil model menunjukkan pola jawaban yang membedakan "
            "kelas, bukan penilaian dari sumber di luar kuesioner.",
        ]
        st.markdown("\n".join(f"- {b}" for b in batas if b))


def data_latih_uji():
    st.title("Data Latih dan Data Uji")
    p = H["pembagian"]
    latih, uji, smote = (int(p[x].sum()) for x in ("Data latih", "Data uji", "Data latih setelah SMOTE"))
    poin(f"{ang(latih, 0)} data dipakai untuk melatih model dan {ang(uji, 0)} data untuk mengujinya (80:20)",
         "Data uji tidak pernah dilihat model saat pelatihan, sehingga hasilnya menggambarkan kinerja pada data baru.",
         "Proporsi kelas Rendah, Sedang, dan Tinggi dijaga sama pada kedua bagian.",
         f"SMOTE hanya diterapkan pada data latih, dari {ang(latih, 0)} menjadi {ang(smote, 0)} data, agar ketiga kelas seimbang.")
    st.html(f"""<div class="alur">
    <div class="kotak"><b>{ang(H['n'], 0)}</b>seluruh responden</div><div class="panah">→</div>
    <div class="cabang">
      <div class="kotak isi"><b>{ang(latih, 0)}</b>data latih ({pct(latih / H['n'], 0)})</div><div class="panah">→</div>
      <div class="kotak isi"><b>{ang(smote, 0)}</b>setelah diseimbangkan SMOTE</div><div class="panah">→</div>
      <div class="kotak">Melatih Random Forest</div>
      <div class="kotak uji"><b>{ang(uji, 0)}</b>data uji ({pct(uji / H['n'], 0)})</div><div class="panah">→</div>
      <div class="kotak uji">Tetap jawaban asli, tidak diubah</div><div class="panah">→</div>
      <div class="kotak">Menguji Random Forest</div>
    </div></div>""")

    kiri, kanan = st.columns(2, gap="large")
    with kiri:
        st.header("Proporsi kelas pada kedua bagian sama")
        fig = go.Figure()
        baris = {"Data latih": latih, "Data uji": uji}
        for i, c in enumerate(KELAS):
            nilai = [int(p.loc[i, b]) for b in baris]
            fig.add_bar(name=c, y=list(baris), x=[v / t for v, t in zip(nilai, baris.values())], orientation="h",
                        marker=dict(color=WARNA[c], line=dict(color="white", width=2)),
                        text=nilai, textposition="inside", insidetextanchor="middle", textangle=0,
                        textfont_color="white" if c == "Sedang" else "#0b0b0b", customdata=nilai,
                        hovertemplate=f"{c}: %{{customdata}} data (%{{x:.1%}})<extra>%{{y}}</extra>")
        rapikan(fig, 300, legenda=True).update_layout(barmode="stack", barcornerradius=0, margin_r=30)
        fig.update_xaxes(tickformat=".0%", showgrid=False, range=[0, 1])
        fig.update_yaxes(autorange="reversed", ticksuffix="  ")
        st.plotly_chart(fig, width="stretch", config=POLOS)
    with kanan:
        st.header("SMOTE menyamakan jumlah setiap kelas")
        fig = go.Figure()
        tambah = p["Data latih setelah SMOTE"] - p["Data latih"]
        fig.add_bar(name="Data asli", x=p["Kelas"], y=p["Data latih"], marker=dict(color=BIRU, line=dict(color="white", width=2)),
                    text=p["Data latih"], textposition="inside", textangle=0, textfont_color="white",
                    hovertemplate="%{x}: %{y} data asli<extra></extra>")
        fig.add_bar(name="Data sintetis SMOTE", x=p["Kelas"], y=tambah, marker=dict(color="#9dc8f7", line=dict(color="white", width=2)),
                    text=[f"+{v}" if v else "" for v in tambah], textposition="inside", textangle=0, textfont_color="#0b0b0b",
                    hovertemplate="%{x}: %{y} data sintetis<extra></extra>")
        rapikan(fig, 300, legenda=True).update_layout(barmode="stack")
        fig.update_xaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch", config=POLOS)
    with st.expander("Lihat tabel pembagian data"):
        total = pd.DataFrame([{"Kelas": "Total", **p.drop(columns="Kelas").sum().to_dict()}])
        tabel(pd.concat([p, total]))

    st.header("Isi data")
    a, b = st.columns([2, 3], vertical_alignment="bottom")
    pilih = a.segmented_control("Bagian data", ["Data latih", "Data uji"], default="Data latih", required=True)
    kelas = b.pills("Kelas", KELAS, selection_mode="multi", default=KELAS)
    d = H["data"]
    d = d[(d["Subset"] == pilih.split()[1].capitalize()) & d["Kelas"].isin(kelas)]
    tabel(d[["Skor komposit", "Kelas", *KODE]].reset_index(), {"Skor komposit": 4}, tinggi=420)
    st.caption(f"{ang(len(d), 0)} responden ditampilkan. Skor R1–R5 sudah dikodekan ulang (6 − X).")
    with st.expander("Arti kode butir"):
        tabel(BUTIR)


def hasil_model():
    st.title("Hasil Klasifikasi Random Forest")
    cm, pk = H["confusion"], H["per_kelas"]
    cml, m, ml = H["confusion_latih"], H["metrik"], H["metrik_latih"]
    benar, uji, benar_l, latih = int(cm.trace()), int(cm.sum()), int(cml.trace()), int(cml.sum())
    t = temuan()
    banding = "lebih tinggi daripada" if m["Accuracy"] > t["acuan"] else "tidak lebih tinggi daripada"
    poin(f"Random Forest mengklasifikasikan {benar} dari {uji} data uji dengan benar, accuracy {pct(m['Accuracy'])}",
         f"Accuracy ini {banding} {pct(t['acuan'])}, yaitu hasil bila semua data uji dianggap kelas {t['kelas_acuan']}.",
         f"Kelas <b>{t['kuat']['Kelas']}</b> paling baik dikenali ({t['kenal_kuat']} data), kelas <b>{t['lemah']['Kelas']}</b> paling sulit ({t['kenal_lemah']} data).",
         f"Pada data latih, {benar_l} dari {latih} data diklasifikasikan dengan benar ({pct(ml['Accuracy'])}).")

    st.header("Kinerja data latih lebih tinggi daripada data uji" if ml["Accuracy"] > m["Accuracy"] else "Kinerja data latih dan data uji")
    kiri, kanan = st.columns(2, gap="large", vertical_alignment="center")
    with kiri:
        banding_metrik()
    with kanan:
        tabel(pd.DataFrame({"Metrik": list(m), "Data latih": list(ml.values()), "Data uji": list(m.values()),
                            "Selisih": [(ml[x] - m[x]) * 100 for x in m]}),
              {"Selisih": 1}, ["Data latih", "Data uji"])
        (va, sa), (vf, sf) = H["cv"]["Accuracy"], H["cv"]["F1-score makro"]
        st.caption(f"Selisih dalam poin persentase. Data latih sudah dilihat model saat pelatihan, sehingga kinerja pada data baru dibaca dari data uji. "
                   f"Validasi silang 5-fold: accuracy {pct(va)} ± {pct(sa)}, F1-score makro {pct(vf)} ± {pct(sf)}.")

    st.header("Confusion matrix: sebagian besar prediksi berada di kotak benar" if benar / uji > 0.5 else "Confusion matrix")
    kiri, kanan = st.columns(2, gap="large")
    for kol, nama, z, n, t in ((kiri, "Data latih", cml, latih, benar_l), (kanan, "Data uji", cm, uji, benar)):
        with kol:
            st.markdown(f"**{nama}** · {t} benar, {n - t} salah dari {n} data")
            matriks(z)
    st.caption("Kotak berbingkai biru adalah prediksi yang benar. Persentase dihitung dari jumlah data pada setiap kelas aktual.")

    st.header("Kinerja setiap kelas")
    kiri, kanan = st.columns(2, gap="large")
    for kol, nama, d in ((kiri, "Data latih", H["per_kelas_latih"]), (kanan, "Data uji", pk)):
        with kol:
            st.markdown(f"**{nama}**")
            tabel(d.rename(columns={"Jumlah data": "Data"}), persen=["Precision", "Recall", "F1-score"])
    kecil = pk.loc[pk["Jumlah data"].idxmin()]
    if kecil["Jumlah data"] < 10:
        st.caption(f"Kelas {kecil['Kelas']} hanya memiliki {kecil['Jumlah data']} data uji, sehingga satu kesalahan "
                   f"prediksi mengubah recall kelas ini sebesar {pct(1 / kecil['Jumlah data'])}.")

    st.header(f"{uji - benar} data uji diprediksi keliru")
    titik_uji()
    st.caption("Satu lingkaran mewakili satu data uji: ✓ diprediksi benar, ✕ diprediksi salah. Dikelompokkan menurut kelas sebenarnya.")
    with st.expander("Pengaturan model terpilih"):
        tabel(pd.DataFrame([(a, "None" if b is None else str(b)) for a, b in H["parameter"].items()],
                           columns=["Hyperparameter", "Nilai"]))
        st.caption("Dipilih dengan grid search dan stratified 5-fold cross-validation pada data latih.")

    st.header("Rincian prediksi data uji")
    pr = H["prediksi"].reset_index()
    tampil = st.segmented_control("Tampilkan", ["Semua", "Benar", "Salah"], default="Semua", required=True)
    tabel(pr if tampil == "Semua" else pr[pr["Hasil"] == tampil], {"Skor komposit": 4}, ["Proporsi suara"], tinggi=390)
    st.caption("Proporsi suara adalah rata-rata keyakinan seluruh pohon terhadap kelas yang diprediksi.")


def parameter():
    st.title("Perbandingan Parameter Random Forest")
    k = H["kombinasi"]
    juara = k[k["terpilih"]].iloc[0]
    terbaik = k.groupby("n_estimators")["F1 validasi"].max()
    n0, lain = int(juara["n_estimators"]), terbaik.drop(juara["n_estimators"])
    beda = juara["F1 validasi"] - lain.min()
    poin(f"Model memakai {n0} pohon karena memperoleh F1-score validasi tertinggi, {pct(juara['F1 validasi'], 2)}",
         "Skor terbaik pilihan lainnya: " + ", ".join(f"{a} pohon {pct(v, 2)}" for a, v in lain.items()) + ".",
         f"Selisih terbesarnya {ang(beda * 100)} poin, " + ("lebih kecil daripada" if beda < juara["SD F1 validasi"] else "melebihi")
         + f" variasi antar-lipatan (± {ang(juara['SD F1 validasi'] * 100)} poin).",
         "Pemilihan hanya memakai validasi silang 5-fold pada data latih. Hasil data uji ditampilkan sebagai pembanding.")

    st.header("Hasil setiap jumlah pohon")
    dalam, pecah = juara["max_depth"], int(juara["min_samples_split"])
    st.markdown(f"Ketiganya memakai pengaturan terpilih yang sama: max_depth **{dalam}** dan min_samples_split **{pecah}**.")
    pilih = k[(k["max_depth"] == dalam) & (k["min_samples_split"] == pecah)].sort_values("n_estimators")
    for kol, (_, h) in zip(st.columns(len(pilih), gap="large"), pilih.iterrows()):
        n = int(h["n_estimators"])
        with kol:
            st.subheader(f"{n} pohon" + (" · dipakai" if h["terpilih"] else ""))
            tabel(pd.DataFrame({
                "Ukuran": ["F1 validasi", "Accuracy validasi", "Accuracy uji", "Precision uji", "Recall uji", "F1 uji"],
                "Hasil": [h[x] for x in ("F1 validasi", "Accuracy validasi", "Accuracy uji", "Precision uji", "Recall uji", "F1 uji")],
            }), persen=["Hasil"])
            st.markdown(f"**{int(h['confusion'].trace())} dari {int(h['confusion'].sum())}** data uji benar")
            matriks(h["confusion"], 300, f"matriks_{n}")
    if all((c == pilih["confusion"].iloc[0]).all() for c in pilih["confusion"]):
        st.markdown("Pada pengaturan ini, ketiga jumlah pohon menghasilkan **confusion matrix data uji yang sama**.")

    st.header(f"Seluruh {len(k)} kombinasi yang diuji")
    unggul = k[k["Accuracy uji"] > juara["Accuracy uji"] + 1e-12]
    if len(unggul):
        u = unggul.sort_values("Accuracy uji", ascending=False).iloc[0]
        st.markdown(f"Kombinasi {int(u['n_estimators'])} pohon dengan min_samples_split {int(u['min_samples_split'])} memperoleh accuracy uji "
                    f"{pct(u['Accuracy uji'])}, tetapi F1-score validasinya {pct(u['F1 validasi'], 2)}, lebih rendah daripada model yang dipakai "
                    f"({pct(juara['F1 validasi'], 2)}). Model tidak dipilih dari data uji agar evaluasinya tetap objektif.")
    t = k.sort_values("F1 validasi", ascending=False, kind="stable")
    t = t.assign(Status=["Dipakai" if v else "" for v in t["terpilih"]])
    tabel(t[["n_estimators", "max_depth", "min_samples_split", "F1 validasi", "Accuracy validasi", "Accuracy uji", "F1 uji", "Status"]],
          persen=["F1 validasi", "Accuracy validasi", "Accuracy uji", "F1 uji"], tinggi=35 * (len(t) + 1) + 3)
    seri = int((k["F1 validasi"] - juara["F1 validasi"]).abs().lt(1e-12).sum())
    st.caption("max_depth None berarti kedalaman pohon tidak dibatasi."
               + (f" Terdapat {seri} kombinasi dengan skor tertinggi yang sama; yang dipakai adalah kombinasi pertama dalam daftar uji." if seri > 1 else ""))


def gambar_pohon(pohon, kedalaman):
    """DOT Graphviz satu pohon sampai kedalaman tertentu."""
    kar = BUTIR.set_index("Butir")["Karakteristik"]
    t = pohon.tree_
    muda = {"Rendah": "#fbe0d5", "Sedang": "#d6e6fa", "Tinggi": "#d3f1e4"}
    baris = ['digraph { graph [ranksep=0.45 nodesep=0.12 bgcolor="transparent"]',
             'node [shape=box style="filled,rounded" fontname="Arial" fontsize=12 margin="0.08,0.06" color="#c9d3de"]',
             'edge [fontname="Arial" fontsize=11 color="#8a949e" fontcolor="#5c6670"]']

    def telusur(i, d):
        porsi = t.value[i][0] / t.value[i][0].sum()
        kelas = KELAS[porsi.argmax()]
        n = round(t.weighted_n_node_samples[i])
        daun = t.children_left[i] == -1
        info = f"Gini {ang(t.impurity[i], 3)}\\n{n} data"
        if daun:
            isi = f"{kelas.upper()}\\n{info}"
        elif d >= kedalaman:
            isi = f"{kelas}\\n{info}\\n(berlanjut)"
        else:
            isi = f"{KODE[t.feature[i]]} ≤ {ang(t.threshold[i])}\\n{kar[KODE[t.feature[i]]]}\\n{info}\\n{kelas}"
        warna = WARNA[kelas] if daun else muda[kelas]
        huruf = ' fontcolor="white"' if daun and kelas == "Sedang" else ""
        baris.append(f'n{i} [label="{isi}" fillcolor="{warna}"{huruf}]')
        if daun or d >= kedalaman:
            return
        for anak, label in ((t.children_left[i], "Ya"), (t.children_right[i], "Tidak")):
            telusur(anak, d + 1)
            baris.append(f'n{i} -> n{anak} [label=" {label}"]')

    telusur(0, 0)
    return "\n".join(baris) + "}"


def suara_contoh():
    """Suara seluruh pohon untuk satu data uji yang diprediksi benar dari setiap kelas (proporsi suara tengah)."""
    rf, pr = H["rf"], H["prediksi"]
    contoh = {}
    for k in KELAS:
        u = pr[(pr["Kelas aktual"] == k) & (pr["Hasil"] == "Benar")].sort_values("Proporsi suara", kind="stable")
        if len(u):
            contoh[k] = u.index[(len(u) - 1) // 2]
    if not contoh:
        return False
    x = H["data"].loc[list(contoh.values()), KODE].to_numpy(dtype="float32")
    pilihan = pd.DataFrame([e.predict(x).astype(int) for e in rf.estimators_])
    y = [f"Responden {i}<br>kelas {k}" for k, i in contoh.items()]
    fig = go.Figure()
    for j, k in enumerate(KELAS):
        n = (pilihan == j).sum().tolist()
        fig.add_bar(y=y, x=n, name=k, orientation="h", marker=dict(color=WARNA[k], line=dict(color="white", width=2)),
                    text=[str(v) if v >= 0.07 * len(rf.estimators_) else "" for v in n], textposition="inside", insidetextanchor="middle",
                    textangle=0, textfont=dict(color="white" if k == "Sedang" else "#0b0b0b", size=14),
                    hovertemplate="%{y}<br>" + k + ": %{x} pohon<extra></extra>")
    rapikan(fig, 320).update_layout(barmode="stack", bargap=0.35, showlegend=True, margin_t=40,
                                      legend=dict(orientation="h", x=0, y=1.04, yanchor="bottom", traceorder="normal"))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(title="Jumlah pohon", range=[0, len(rf.estimators_)], showgrid=False)
    st.plotly_chart(fig, width="stretch", config=POLOS)
    return True


def pohon_keputusan():
    rf = H["rf"]
    n = len(rf.estimators_)
    dalam = pd.Series([e.get_depth() for e in rf.estimators_])
    pohon = rf.estimators_[0]
    st.title("Pohon Keputusan Random Forest")
    poin(f"Kelas akhir ditentukan oleh gabungan {n} pohon keputusan",
         "Setiap pohon memeriksa jawaban responden dari atas ke bawah sampai memperoleh kelas.",
         "Peluang kelas dari seluruh pohon dirata-ratakan, lalu kelas dengan peluang tertinggi menjadi prediksi akhir.")

    a, b = st.columns(2, gap="large")
    with a:
        st.header("Susunan model")
        tabel(pd.DataFrame([
            ("Jumlah pohon", str(n)),
            ("Data latih setelah SMOTE", str(round(pohon.tree_.weighted_n_node_samples[0]))),
            ("Butir kuesioner sebagai fitur", str(rf.n_features_in_)),
            ("Fitur yang dicoba di setiap cabang", str(pohon.max_features_)),
            ("Data minimal untuk bercabang", str(rf.min_samples_split)),
            ("Rata-rata kedalaman pohon", f"{ang(dalam.mean(), 1)} tingkat"),
            ("Kedalaman maksimal", f"{dalam.max()} tingkat"),
        ], columns=["Bagian", "Nilai"]))
    with b:
        st.header(f"Hasil gabungan {n} pohon")
        if suara_contoh():
            st.caption("Contoh satu data uji yang diprediksi benar dari setiap kelas. Angka menunjukkan jumlah pohon yang memilih kelas tersebut.")

    st.header(f"Contoh satu dari {n} pohon")
    st.graphviz_chart(gambar_pohon(pohon, 3), width="content")
    st.caption("Cabang “Ya” berarti syarat terpenuhi. Warna kotak menunjukkan kelas mayoritas, dan huruf kapital menandai keputusan akhir. "
               "Gambar menampilkan tiga tingkat pertama; “berlanjut” berarti cabang masih diteruskan. "
               "Batas berbentuk desimal karena data sintetis SMOTE dapat bernilai pecahan.")
    t = pohon.tree_
    kode = [KODE[f] for f in dict.fromkeys(t.feature[t.feature >= 0].tolist())]
    with st.expander("Arti kode butir pada pohon ini"):
        tabel(BUTIR.set_index("Butir").loc[kode, ["Karakteristik", "Modul", "Pernyataan"]].reset_index())


def importance():
    c = H["importance_karakteristik"]
    t = temuan()
    st.title("Karakteristik yang Paling Berpengaruh")
    poin(f"{t['penting']} paling berpengaruh terhadap hasil klasifikasi",
         "Peringkat pertamanya sama pada Gini importance dan permutation importance." if t["sepakat"] else
         f"Peringkat ini berdasarkan Gini importance. Pada permutation importance, peringkat pertama adalah <b>{t['perm1']}</b>.",
         f"Karakteristik dengan pengaruh terkecil menurut Gini adalah <b>{c['Karakteristik'].iloc[-1]}</b>.",
         "Pengaruh berarti seberapa besar jawaban membantu model membedakan kelas, bukan tinggi rendahnya nilai karakteristik.")

    st.header(f"{t['penting']} berada di peringkat pertama")
    for kol, (nama, ket) in zip(st.columns(2, gap="large"), {
        "Gini": "**Gini importance:** rata-rata penurunan indeks Gini pada seluruh pohon.",
        "Permutation": "**Permutation importance:** penurunan F1-score makro pada data uji saat jawaban diacak "
                       "(30 pengulangan). Nilai di sekitar nol berarti hampir tidak berpengaruh.",
    }.items()):
        with kol:
            u = c.sort_values(nama, ascending=False)
            st.markdown(ket)
            batang(u["Karakteristik"], u[nama], [ang(v, 4) for v in u[nama]], [BIRU] + ["#9dc8f7"] * (len(u) - 1))


def kuesioner():
    st.title("Hasil Kuesioner")
    t, v, r = temuan(), H["validitas"], H["reliabilitas"]
    inter = H["goal"]["Interpretasi"].unique()
    valid, reliabel = int((v["Keterangan"] == "Valid").sum()), int((r["Keterangan"] == "Reliabel").sum())
    poin(f"Kelima karakteristik kualitas SIA dinilai {inter[0]}" if len(inter) == 1 else
         f"Nilai karakteristik kualitas SIA berada pada rentang {ang(t['rendah']['Nilai'])}–{ang(t['tinggi']['Nilai'])}",
         f"Nilai tertinggi <b>{t['tinggi']['Karakteristik']}</b> ({ang(t['tinggi']['Nilai'])}) dan terendah <b>{t['rendah']['Karakteristik']}</b> ({ang(t['rendah']['Nilai'])}).",
         f"{valid} dari {len(v)} butir valid dan {reliabel} dari {len(r)} karakteristik reliabel.")
    st.header("Nilai setiap modul SIA")
    wadah = st.container()
    s = peta_panas()
    (m1, k1), (m0, k0) = s.idxmax(), s.idxmin()
    wadah.markdown(f"Tertinggi: **{k1}** pada modul **{m1}** ({ang(s.max())}). Terendah: **{k0}** pada modul **{m0}** ({ang(s.min())}).")
    st.caption("Semakin gelap warnanya, semakin tinggi nilainya (skala 1–5).")

    st.header("Sebaran jawaban responden")
    wadah = st.container()
    wadah.markdown(f"Rata-rata **{pct(sebaran_jawaban(), 0)} jawaban** bernilai 4 atau 5. Skor butir negatif sudah dibalik.")

    urut = H["question"].set_index("Karakteristik").loc[H["goal"]["Karakteristik"]].reset_index()
    with st.expander("Lihat nilai 14 indikator (GQM)"):
        tabel(urut, {"Nilai": 2}, tinggi=35 * (len(urut) + 1) + 3)

    if len(PROFIL.columns):
        st.header("Karakteristik responden")
        pilih = st.pills("Lihat berdasarkan", list(PROFIL.columns), default=PROFIL.columns[0], required=True)
        j = PROFIL[pilih].value_counts()
        if len(j) <= 3:
            donat(list(j.index), list(j.values), ["#2a78d6", "#eb6834", "#1baf7a"][: len(j)],
                  f"<span style='font-size:26px'><b>{ang(len(PROFIL), 0)}</b></span><br>responden", 320, legenda=True)
        else:
            batang(j.index, j.values, [f"{ang(x, 0)} ({pct(x / len(PROFIL))})" for x in j.values],
                   [BIRU] + ["#9dc8f7"] * (len(j) - 1), rentang=[0, j.max() * 1.25])

    st.header("Seluruh instrumen valid dan reliabel" if valid == len(v) and reliabel == len(r) else "Validitas dan reliabilitas instrumen")
    kiri, kanan = st.columns(2, gap="large")
    kiri.metric(":material/fact_check: Butir valid", f"{(v['Keterangan'] == 'Valid').sum()} dari {len(v)}")
    kanan.metric(":material/verified: Karakteristik reliabel", f"{(r['Keterangan'] == 'Reliabel').sum()} dari {len(r)}")
    with kiri.expander(f"Rincian validitas (r tabel {ang(v['r tabel'][0], 3)})"):
        tabel(v[["Butir", "Karakteristik", "r hitung", "Keterangan"]], {"r hitung": 3}, tinggi=300)
    with kanan.expander("Rincian reliabilitas (batas 0,60)"):
        tabel(r, {"Cronbach's Alpha": 3})


# ---------- Kerangka: navigasi, unggah berkas, analisis ----------
HAL_KESIMPULAN = st.Page(kesimpulan, title="Kesimpulan", url_path="kesimpulan")
halaman = st.navigation([
    st.Page(ringkasan, title="Ringkasan", default=True),
    st.Page(data_latih_uji, title="Data", url_path="data"),
    st.Page(hasil_model, title="Evaluasi", url_path="model"),
    st.Page(parameter, title="Parameter", url_path="parameter"),
    st.Page(pohon_keputusan, title="Pohon", url_path="pohon"),
    st.Page(importance, title="Pengaruh", url_path="importance"),
    st.Page(kuesioner, title="Kuesioner", url_path="kuesioner"),
    HAL_KESIMPULAN,
], position="top")

with st.sidebar:
    st.subheader("Data penelitian")
    berkas = st.file_uploader("Unggah data terbaru", type=["xlsx", "csv"],
                              help="Ekspor Google Form dengan 31 butir kuesioner yang sama.")
    st.caption("Semua hasil dihitung ulang dari berkas yang diunggah. Berkas tidak disimpan permanen dan "
               "nama responden tidak ditampilkan.")
    info = st.container()
    st.download_button("Unduh format kolom", templat(), "format_kuesioner.xlsx", icon=":material/description:",
                       width="stretch", on_click="ignore")

isi, nama = (berkas.getvalue(), berkas.name) if berkas else (DATA_BAWAAN.read_bytes(), DATA_BAWAAN.name)
try:
    H, PROFIL, dibuang, excel = proses(isi, nama)
except DataTidakSesuai as e:
    st.error(f"**{nama} belum dapat dianalisis.** {e}", icon=":material/error:")
    st.info("Hapus berkas di panel kiri untuk kembali ke data penelitian, atau unggah berkas lain.")
    st.stop()

with info:
    st.markdown(f"**Sedang ditampilkan:** {'berkas unggahan' if berkas else 'data penelitian'}, {ang(H['n'], 0)} responden")
    if dibuang:
        st.warning(f"{dibuang} baris dikeluarkan karena jawabannya tidak lengkap atau di luar skala 1–5.")
    st.download_button("Unduh hasil (Excel)", excel, "hasil_klasifikasi_sia.xlsx", type="primary",
                       icon=":material/download:", width="stretch", on_click="ignore")

halaman.run()
