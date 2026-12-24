"""
Düzce Üniversitesi — Makine Öğrenmesi — Bulanık Mantık Sistem Tasarımı
Hazırlayan: Mirza Beyaz

Modül: data_loader.py
Amaç : Avrupa Komisyonu JRC OpenACC Database (Casale kampanyası, 10 Hz)
       gerçek sürüş verisini indirir, birimleri dönüştürür, [0,120] km/sa x
       [0,100] m etki alanı içine filtreler ve Mamdani frenleme çıktısını
       tüm gözlemlere uygular.
Kaynak: Makridis et al. (2021), TRC, doi:10.1016/j.trc.2021.103047
        Ultra-AV derlemesi (Zhou et al., 2024, Scientific Data) step3_Casale.csv
"""

import os
import urllib.request
import pandas as pd
from fuzzy_logic import mamdani_hesapla

CASALE_URL = "https://ndownloader.figshare.com/files/59770070"
DEFAULT_RAW_CSV = "step3_Casale.csv"
DEFAULT_OUT_CSV = "openacc_casale_frenleme_sonuclari.csv"


def load_openacc_casale(csv_path=DEFAULT_RAW_CSV, download_if_missing=True):
    """OpenACC Casale CSV dosyasını yükler (yoksa doğrudan indirir)."""
    if not os.path.exists(csv_path) and download_if_missing:
        print(f"OpenACC Casale indiriliyor -> {csv_path} ...")
        req = urllib.request.Request(
            CASALE_URL,
            headers={"User-Agent": "Mozilla/5.0 (compatible; DuzceUniv-ML-Project)"}
        )
        with urllib.request.urlopen(req, timeout=60) as resp, open(csv_path, "wb") as f:
            f.write(resp.read())
    df = pd.read_csv(csv_path)
    df["speed_kmh"] = df["Speed_FAV"] * 3.6
    df["distance_m"] = df["Spatial_Gap"]
    return df


def run_openacc_evaluation(csv_path=DEFAULT_RAW_CSV, out_csv=DEFAULT_OUT_CSV):
    """Tüm etki alanı içi OpenACC gözlemlerinde CoG ve WA hesaplar."""
    df = load_openacc_casale(csv_path)
    in_dom = df[
        (df["speed_kmh"] >= 0) & (df["speed_kmh"] <= 120) &
        (df["distance_m"] >= 0) & (df["distance_m"] <= 100)
    ].copy()

    sonuclar = [mamdani_hesapla(v, d) for v, d in zip(in_dom["speed_kmh"], in_dom["distance_m"])]
    in_dom["fren_wa_pct"] = [round(s["wa_kesim"], 2) for s in sonuclar]
    in_dom["fren_cog_pct"] = [round(s["cog"], 2) for s in sonuclar]

    if out_csv:
        in_dom.to_csv(out_csv, index=False)

    t0 = in_dom[in_dom["Trajectory_ID"] == 0]
    ozet = {
        "toplam_satir": int(len(df)),
        "yorunge_sayisi": int(df["Trajectory_ID"].nunique()),
        "eksik_deger": int(df.isna().sum().sum()),
        "etki_alani_ici": int(len(in_dom)),
        "etki_alani_yuzde": round(100.0 * len(in_dom) / len(df), 2),
        "cog_ort": round(float(in_dom["fren_cog_pct"].mean()), 2),
        "wa_ort": round(float(in_dom["fren_wa_pct"].mean()), 2),
        "r_cog_acc_all": round(float(in_dom["fren_cog_pct"].corr(in_dom["Acc_FAV"])), 4),
        "r_cog_acc_traj0": round(float(t0["fren_cog_pct"].corr(t0["Acc_FAV"])), 4),
        "traj0_satir": int(len(t0)),
    }
    return df, in_dom, ozet
