"""
Düzce Üniversitesi — Makine Öğrenmesi — Bulanık Mantık Sistem Tasarımı
Hazırlayan: Mirza Beyaz

Modül: fuzzy_logic.py
Amaç : Otonom araçlarda araç hızı (km/sa) ve takip mesafesi (m) girdilerine göre
       normalize edilmiş frenleme talebi (%) üreten Mamdani tabanlı bulanık
       mantık denetleyicisi. Hem Ağırlık Merkezi (CoG) hem de simetrik kesim
       noktalarına dayalı Ağırlıklı Ortalama (WA) durulaştırma yöntemlerini içerir.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

# ==============================================================================
# 1. ÜYELİK FONKSİYONLARI (ÜÇGEN VE YAMUK)
# ==============================================================================

def trimf(x, a, b, c):
    """Üçgen üyelik fonksiyonu: a (sol taban), b (tepe, μ=1), c (sağ taban)."""
    x = np.asarray(x, dtype=float)
    y = np.zeros_like(x)
    left = (a < x) & (x <= b)
    right = (b < x) & (x < c)
    if b != a:
        y[left] = (x[left] - a) / (b - a)
    if c != b:
        y[right] = (c - x[right]) / (c - b)
    y[x == b] = 1.0
    return y


def trapmf(x, a, b, c, d):
    """Yamuk üyelik fonksiyonu (sıfıra bölme korumalı)."""
    x = np.asarray(x, dtype=float)
    y = np.zeros_like(x)
    rise = (a < x) & (x < b)
    plat = (b <= x) & (x <= c)
    fall = (c < x) & (x < d)
    if b != a:
        y[rise] = (x[rise] - a) / (b - a)
    y[plat] = 1.0
    if d != c:
        y[fall] = (d - x[fall]) / (d - c)
    return y


# Evrensel kümeler (0.2 birim çözünürlük)
v_univ = np.linspace(0, 120, 601)   # Araç Hızı: [0, 120] km/sa
d_univ = np.linspace(0, 100, 501)   # Takip Mesafesi: [0, 100] m
f_univ = np.linspace(0, 100, 501)   # Frenleme Talebi: [0, 100] %

hiz_labels = ["Çok Düşük", "Düşük", "Orta", "Yüksek", "Çok Yüksek"]
mesafe_labels = ["Çok Yakın", "Yakın", "Orta", "Uzak", "Çok Uzak"]
fren_labels = ["Çok Az", "Az", "Orta", "Çok", "Aşırı Çok"]

fren_params = {
    "Çok Az":    ("trap", (0, 0, 8, 20)),
    "Az":        ("tri",  (12, 26, 40)),
    "Orta":      ("tri",  (30, 50, 70)),
    "Çok":       ("tri",  (60, 74, 88)),
    "Aşırı Çok": ("trap", (78, 90, 100, 100)),
}


def mu_hiz(v):
    """Araç hızı (km/sa) için 5 dilsel kümenin üyelik dereceleri."""
    return {
        "Çok Düşük":  trapmf(v, 0, 0, 10, 25),
        "Düşük":      trimf(v, 15, 32.5, 50),
        "Orta":       trimf(v, 40, 60, 80),
        "Yüksek":     trimf(v, 70, 87.5, 105),
        "Çok Yüksek": trapmf(v, 95, 110, 120, 120),
    }


def mu_mesafe(d):
    """Takip mesafesi (m) için 5 dilsel kümenin üyelik dereceleri."""
    return {
        "Çok Yakın": trapmf(d, 0, 0, 8, 20),
        "Yakın":     trimf(d, 12, 26, 40),
        "Orta":      trimf(d, 30, 50, 70),
        "Uzak":      trimf(d, 60, 74, 88),
        "Çok Uzak":  trapmf(d, 78, 90, 100, 100),
    }


def mu_fren(f):
    """Normalize frenleme talebi (%) için 5 dilsel kümenin üyelik dereceleri."""
    return {
        "Çok Az":    trapmf(f, 0, 0, 8, 20),
        "Az":        trimf(f, 12, 26, 40),
        "Orta":      trimf(f, 30, 50, 70),
        "Çok":       trimf(f, 60, 74, 88),
        "Aşırı Çok": trapmf(f, 78, 90, 100, 100),
    }


# ==============================================================================
# 2. BULANIK KURAL TABANI (5 x 5 = 25 KURAL, SEZGİSEL TASARIM)
#    Satırlar: Takip Mesafesi (m) | Sütunlar: Araç Hızı (km/sa)
# ==============================================================================

rule_matrix = {
    "Çok Yakın": ["Orta", "Çok", "Aşırı Çok", "Aşırı Çok", "Aşırı Çok"],
    "Yakın":     ["Az", "Orta", "Çok", "Aşırı Çok", "Aşırı Çok"],
    "Orta":      ["Çok Az", "Az", "Orta", "Çok", "Aşırı Çok"],
    "Uzak":      ["Çok Az", "Çok Az", "Az", "Orta", "Çok"],
    "Çok Uzak":  ["Çok Az", "Çok Az", "Çok Az", "Az", "Az"],
}


def kural_tablosu_df():
    """25 kurallı bulanık karar matrisini Pandas DataFrame olarak döndürür."""
    df = pd.DataFrame.from_dict(rule_matrix, orient="index", columns=hiz_labels)
    df.index.name = "Mesafe \\ Hız (km/sa)"
    return df


# ==============================================================================
# 3. MAMDANİ ÇIKARIM VE DURULAŞTIRMA (CoG + SİMETRİK WA)
# ==============================================================================

def kesim_noktalari(kume_adi, mu_degeri):
    """Çıkış kümesini yatay mu_degeri seviyesinden kesen x noktalarını döndürür.
    Sol omuzlu yamukta (a == b) alt sınır a=0, sağ omuzlu yamukta (c == d) üst sınır d=100 eklenir.
    """
    tip, p = fren_params[kume_adi]
    if tip == "tri":
        a, b, c = p
        return [a + mu_degeri * (b - a), c - mu_degeri * (c - b)]
    a, b, c, d = p
    noktalar = []
    if a != b:
        noktalar.append(a + mu_degeri * (b - a))
    else:
        noktalar.append(a)
    if c != d:
        noktalar.append(d - mu_degeri * (d - c))
    else:
        noktalar.append(d)
    return noktalar


def mamdani_hesapla(v_val, d_val, n_f=501, detay_yaz=False):
    """Verilen hız (km/sa) ve mesafe (m) için CoG ve WA frenleme talebini (%) hesaplar."""
    f_grid = np.linspace(0, 100, n_f)
    mv = mu_hiz(v_val)
    md = mu_mesafe(d_val)
    f_mfs = mu_fren(f_grid)

    aggregated = np.zeros_like(f_grid)
    out_strengths = {}
    aktif_kurallar = []

    for d_lbl in mesafe_labels:
        for j, v_lbl in enumerate(hiz_labels):
            out_lbl = rule_matrix[d_lbl][j]
            strength = float(min(md[d_lbl], mv[v_lbl]))
            if strength > 0:
                aktif_kurallar.append((d_lbl, float(md[d_lbl]), v_lbl, float(mv[v_lbl]), out_lbl, strength))
                out_strengths[out_lbl] = max(out_strengths.get(out_lbl, 0.0), strength)
                aggregated = np.maximum(aggregated, np.minimum(strength, f_mfs[out_lbl]))

    # a) Kesim noktalarıyla Ağırlıklı Ortalama (WA)
    pay, payda = 0.0, 0.0
    kesimler = {}
    for kume, mu in out_strengths.items():
        pts = kesim_noktalari(kume, mu)
        kesimler[kume] = pts
        for x_i in pts:
            pay += x_i * mu
            payda += mu
    wa_kesim = (pay / payda) if payda > 0 else 0.0

    # b) Ağırlık Merkezi (Centroid / CoG)
    payda_cog = float(np.sum(aggregated))
    cog = float(np.sum(aggregated * f_grid) / payda_cog) if payda_cog > 0 else 0.0

    if detay_yaz:
        print(f"=== Test: v = {v_val} km/sa, d = {d_val} m ===")
        print("  Hız üyelikleri   :", {k: round(float(v), 4) for k, v in mv.items() if v > 0})
        print("  Mesafe üyelikleri:", {k: round(float(v), 4) for k, v in md.items() if v > 0})
        for dl, mud, vl, muv, outl, s in aktif_kurallar:
            print(f"  EĞER Mesafe={dl} ({mud:.4f}) VE Hız={vl} ({muv:.4f}) => Frenleme Talebi={outl} ({s:.4f})")
        print("  Birleştirme (Max):", {k: round(v, 4) for k, v in out_strengths.items()})
        print("  Kesim Noktaları  :", {k: [round(x, 2) for x in pts] for k, pts in kesimler.items()})
        print(f"  -> Ağırlıklı Ortalama (WA)         : %{wa_kesim:.2f}")
        print(f"  -> Ağırlık Merkezi (CoG, N={n_f}) : %{cog:.2f}")

    return {
        "cog": cog,
        "wa_kesim": wa_kesim,
        "out_strengths": out_strengths,
        "kesimler": kesimler,
        "aktif_kurallar": aktif_kurallar,
        "agg": aggregated,
        "f_grid": f_grid,
    }


def auto_braking(distance_m, speed_kmh, show_plot=True):
    """Referans Test.ipynb ile uyumlu arayüz:
    Verilen takip mesafesi (m) ve araç hızı (km/sa) için frenleme talebini (%)
    hesaplar, detayları yazdırır ve isteğe bağlı Mamdani grafiğini çizer.
    """
    res = mamdani_hesapla(speed_kmh, distance_m, detay_yaz=True)
    if show_plot:
        colors = ["#00695C", "#0284C7", "#D97706", "#EA580C", "#B91C1C"]
        mv = mu_hiz(speed_kmh)
        md = mu_mesafe(distance_m)
        f_mfs = mu_fren(res["f_grid"])

        fig, axes = plt.subplots(1, 3, figsize=(12.6, 3.6), dpi=130, facecolor="white")
        for lbl, c in zip(hiz_labels, colors):
            axes[0].plot(v_univ, mu_hiz(v_univ)[lbl], lw=1.4, color=c, alpha=0.55)
        axes[0].axvline(speed_kmh, color="#002D5C", lw=1.8, ls="--", label=f"v = {speed_kmh} km/sa")
        for k, val in mv.items():
            if float(val) > 0:
                axes[0].scatter([speed_kmh], [float(val)], color="#C62828", s=34, zorder=5)
        axes[0].set_title("1. Bulanıklaştırma: Hız", fontsize=9.8, fontweight="bold", color="#002D5C")
        axes[0].set_xlabel("Araç Hızı, v (km/sa)"); axes[0].set_ylabel("Üyelik (μ)")
        axes[0].set_ylim(-0.04, 1.12); axes[0].grid(True, ls="--", alpha=0.35); axes[0].legend(fontsize=8)

        for lbl, c in zip(mesafe_labels, colors):
            axes[1].plot(d_univ, mu_mesafe(d_univ)[lbl], lw=1.4, color=c, alpha=0.55)
        axes[1].axvline(distance_m, color="#00A8B0", lw=1.8, ls="--", label=f"d = {distance_m} m")
        for k, val in md.items():
            if float(val) > 0:
                axes[1].scatter([distance_m], [float(val)], color="#C62828", s=34, zorder=5)
        axes[1].set_title("2. Bulanıklaştırma: Mesafe", fontsize=9.8, fontweight="bold", color="#002D5C")
        axes[1].set_xlabel("Takip Mesafesi, d (m)")
        axes[1].set_ylim(-0.04, 1.12); axes[1].grid(True, ls="--", alpha=0.35); axes[1].legend(fontsize=8)

        for lbl, c in zip(fren_labels, colors):
            axes[2].plot(res["f_grid"], f_mfs[lbl], lw=1.2, color=c, alpha=0.35)
        axes[2].fill_between(res["f_grid"], 0, res["agg"], color="#0284C7", alpha=0.35, label="Birleşik Alan")
        axes[2].plot(res["f_grid"], res["agg"], color="#002D5C", lw=1.6)
        axes[2].axvline(res["cog"], color="#C62828", lw=2.0, label=f"CoG: %{res['cog']:.2f}")
        axes[2].axvline(res["wa_kesim"], color="#0D9488", lw=1.6, ls="--", label=f"WA: %{res['wa_kesim']:.2f}")
        axes[2].set_title("3. Çıkarım ve Durulaştırma", fontsize=9.8, fontweight="bold", color="#002D5C")
        axes[2].set_xlabel("Frenleme Talebi, F (%)")
        axes[2].set_ylim(-0.04, 1.12); axes[2].grid(True, ls="--", alpha=0.35); axes[2].legend(fontsize=7.6, loc="upper left")
        plt.tight_layout()
        plt.show()
    return res


def monotonluk_analizi(tol=1e-6):
    """121 x 101 ızgarada hız ve mesafe yönlü yerel monotonluk ihlallerini hesaplar."""
    vs = np.arange(0, 121, 1)
    ds = np.arange(0, 101, 1)
    cog_grid = np.zeros((len(ds), len(vs)))
    wa_grid = np.zeros((len(ds), len(vs)))
    for i, d_v in enumerate(ds):
        for j, v_v in enumerate(vs):
            r = mamdani_hesapla(v_v, d_v)
            cog_grid[i, j] = r["cog"]
            wa_grid[i, j] = r["wa_kesim"]
    dv_cog, dd_cog = np.diff(cog_grid, axis=1), np.diff(cog_grid, axis=0)
    dv_wa, dd_wa = np.diff(wa_grid, axis=1), np.diff(wa_grid, axis=0)
    return pd.DataFrame([
        {"Yöntem": "CoG", "Hız İhlali": int(np.sum(dv_cog < -tol)), "Hız Oranı (%)": round(100*np.sum(dv_cog < -tol)/dv_cog.size, 2),
         "Maks. Düşüş": round(float(dv_cog.min()), 4), "Mesafe İhlali": int(np.sum(dd_cog > tol)),
         "Mesafe Oranı (%)": round(100*np.sum(dd_cog > tol)/dd_cog.size, 2), "Maks. Artış": round(float(dd_cog.max()), 4)},
        {"Yöntem": "WA",  "Hız İhlali": int(np.sum(dv_wa < -tol)),  "Hız Oranı (%)": round(100*np.sum(dv_wa < -tol)/dv_wa.size, 2),
         "Maks. Düşüş": round(float(dv_wa.min()), 4),  "Mesafe İhlali": int(np.sum(dd_wa > tol)),
         "Mesafe Oranı (%)": round(100*np.sum(dd_wa > tol)/dd_wa.size, 2),  "Maks. Artış": round(float(dd_wa.max()), 4)},
    ])


def senaryo_tablosu():
    """Tüm temel ve ek doğrulama senaryolarını özet tablo olarak döndürür."""
    senaryolar = [
        ("Şehir İçi Takip", 40, 50),
        ("Soru 1 (Tek × Tek)", 28, 22),
        ("Soru 2 (Tek × İki)", 30, 16),
        ("Soru 3 (İki × İki)", 75, 16),
        ("Soru 4 (İki × Tek)", 75, 50),
        ("Otoyol Yakınlaşma", 110, 15),
    ]
    rows = []
    for ad, v, d in senaryolar:
        r501 = mamdani_hesapla(v, d, n_f=501)
        r10k = mamdani_hesapla(v, d, n_f=10001)
        rows.append({
            "Senaryo": ad,
            "Hız (km/sa)": v,
            "Mesafe (m)": d,
            "WA (%)": round(r501["wa_kesim"], 2),
            "CoG N=501 (%)": round(r501["cog"], 2),
            "CoG N=10001 (%)": round(r10k["cog"], 2),
        })
    return pd.DataFrame(rows)
