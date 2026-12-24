"""
Düzce Üniversitesi — Makine Öğrenmesi — Bulanık Mantık Sistem Tasarımı
Hazırlayan: Mirza Beyaz

Modül: visualizations.py
Amaç : Güncel birim (km/sa, m, Frenleme Talebi %) ve gerçek OpenACC Casale
       verisiyle 4 temel grafiği üretir ve PNG olarak kaydeder.
"""

import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import ListedColormap
from fuzzy_logic import (
    v_univ, d_univ, f_univ,
    hiz_labels, mesafe_labels, fren_labels,
    mu_hiz, mu_mesafe, mu_fren,
    rule_matrix, mamdani_hesapla,
)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False
COLORS = ["#00695C", "#0284C7", "#D97706", "#EA580C", "#B91C1C"]


def plot_membership_functions(out_path="1_giris_cikis_uyelik_fonksiyonlari.png", show=True):
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0), dpi=180, facecolor="white")
    for lbl, c in zip(hiz_labels, COLORS):
        axes[0].plot(v_univ, mu_hiz(v_univ)[lbl], lw=2.0, color=c, label=lbl)
    axes[0].set_title("Giriş 1: Araç Hızı, v (km/sa)", fontweight="bold", color="#002D5C")
    axes[0].set_xlabel("Araç Hızı, v (km/sa)"); axes[0].set_ylabel("Üyelik Derecesi (μ)")
    axes[0].set_xlim(0, 120); axes[0].set_ylim(-0.04, 1.12); axes[0].grid(True, ls="--", alpha=0.35)
    axes[0].legend(fontsize=7.6, loc="lower center", ncol=2, frameon=True, facecolor="white")

    for lbl, c in zip(mesafe_labels, COLORS):
        axes[1].plot(d_univ, mu_mesafe(d_univ)[lbl], lw=2.0, color=c, label=lbl)
    axes[1].set_title("Giriş 2: Takip Mesafesi, d (m)", fontweight="bold", color="#002D5C")
    axes[1].set_xlabel("Takip Mesafesi, d (m)")
    axes[1].set_xlim(0, 100); axes[1].set_ylim(-0.04, 1.12); axes[1].grid(True, ls="--", alpha=0.35)
    axes[1].legend(fontsize=7.6, loc="lower center", ncol=2, frameon=True, facecolor="white")

    for lbl, c in zip(fren_labels, COLORS):
        axes[2].plot(f_univ, mu_fren(f_univ)[lbl], lw=2.0, color=c, label=lbl)
    axes[2].set_title("Çıkış: Frenleme Talebi, F (%)", fontweight="bold", color="#002D5C")
    axes[2].set_xlabel("Frenleme Talebi, F (%)")
    axes[2].set_xlim(0, 100); axes[2].set_ylim(-0.04, 1.12); axes[2].grid(True, ls="--", alpha=0.35)
    axes[2].legend(fontsize=7.6, loc="lower center", ncol=2, frameon=True, facecolor="white")

    plt.tight_layout(pad=1.5)
    if out_path:
        plt.savefig(out_path, dpi=180, facecolor="white")
    if show:
        plt.show()
    else:
        plt.close(fig)


def plot_rule_heatmap_and_surface(out_path="2_kural_tablosu_ve_kontrol_yuzeyi.png", show=True):
    fig = plt.figure(figsize=(12.6, 5.1), dpi=180, facecolor="white")
    ax1 = fig.add_subplot(1, 2, 1)
    val_map = {"Çok Az": 0, "Az": 1, "Orta": 2, "Çok": 3, "Aşırı Çok": 4}
    mat = np.array([[val_map[x] for x in rule_matrix[dl]] for dl in mesafe_labels])
    ax1.imshow(mat, cmap=ListedColormap(["#A7F3D0", "#86EFAC", "#FDE047", "#FB923C", "#EF4444"]),
               aspect="auto", vmin=0, vmax=4)
    for i, dl in enumerate(mesafe_labels):
        for j in range(5):
            txt = rule_matrix[dl][j]
            ax1.text(j, i, txt, ha="center", va="center", fontsize=8.2, fontweight="bold",
                     color=("white" if val_map[txt] >= 3 else "#111827"))
    ax1.set_xticks(range(5)); ax1.set_xticklabels(hiz_labels, rotation=18, ha="right", fontsize=8.2)
    ax1.set_yticks(range(5)); ax1.set_yticklabels(mesafe_labels, fontsize=8.2)
    ax1.set_xlabel("Araç Hızı (Giriş 1, km/sa)", fontweight="bold")
    ax1.set_ylabel("Takip Mesafesi (Giriş 2, m)", fontweight="bold")
    ax1.set_title("Bulanık Kural Tabanı Matrisi (5 × 5 = 25 Kural)", fontweight="bold", color="#002D5C", pad=10)
    for x in np.arange(-0.5, 5, 1): ax1.axvline(x, color="white", lw=1.4)
    for y in np.arange(-0.5, 5, 1): ax1.axhline(y, color="white", lw=1.4)

    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    vg, dg = np.linspace(0, 120, 31), np.linspace(0, 100, 26)
    V, D = np.meshgrid(vg, dg)
    Z = np.array([[mamdani_hesapla(v_i, d_i)["cog"] for v_i in vg] for d_i in dg])
    surf = ax2.plot_surface(V, D, Z, cmap="RdYlGn_r", edgecolor="#334155", linewidth=0.25, alpha=0.92)
    ax2.set_xlabel("Hız, v (km/sa)", fontsize=8.5, labelpad=6)
    ax2.set_ylabel("Mesafe, d (m)", fontsize=8.5, labelpad=6)
    ax2.set_zlabel("Frenleme Talebi (%)", fontsize=8.5, labelpad=6)
    ax2.set_title("3B Bulanık Kontrol Yüzeyi (CoG)", fontweight="bold", color="#002D5C", pad=10)
    ax2.view_init(elev=25, azim=-130)
    cb = fig.colorbar(surf, ax=ax2, shrink=0.62, pad=0.08)
    cb.set_label("Frenleme Talebi (%)", fontsize=8.2)

    plt.subplots_adjust(left=0.08, right=0.94, top=0.88, bottom=0.14, wspace=0.18)
    if out_path:
        plt.savefig(out_path, dpi=180, facecolor="white")
    if show:
        plt.show()
    else:
        plt.close(fig)


def plot_openacc_timeseries(in_dom, traj_id=0, out_path="4_zaman_serisi_openacc.png", show=True):
    t0 = in_dom[in_dom["Trajectory_ID"] == traj_id].sort_values("Time_Index").copy()
    fig = plt.figure(figsize=(11.5, 6.4), dpi=180, facecolor="white")
    gs = gridspec.GridSpec(3, 1, height_ratios=[1.05, 1.05, 0.9], hspace=0.40)

    ax1 = fig.add_subplot(gs[0])
    l1 = ax1.plot(t0["Time_Index"], t0["speed_kmh"], color="#002D5C", lw=1.7, label="Araç Hızı, v (km/sa)")
    ax1.set_ylabel("Hız (km/sa)", color="#002D5C", fontweight="bold")
    ax1.set_ylim(0, 112); ax1.grid(True, ls="--", alpha=0.35)
    ax1.set_xlim(t0["Time_Index"].min(), t0["Time_Index"].max())
    ax1b = ax1.twinx()
    l2 = ax1b.plot(t0["Time_Index"], t0["distance_m"], color="#00A8B0", lw=1.6, label="Takip Mesafesi, d (m)")
    ax1b.set_ylabel("Mesafe (m)", color="#00A8B0", fontweight="bold")
    ax1b.set_ylim(0, 82)
    ax1.legend(l1 + l2, [x.get_label() for x in (l1 + l2)], loc="upper center",
               bbox_to_anchor=(0.5, 1.24), ncol=2, fontsize=8.3, frameon=True, facecolor="white")
    ax1.set_title(f"OpenACC — Casale (Trajectory_ID = {traj_id}, N = {len(t0)} gözlem, 10 Hz) Gerçek Veri",
                  fontweight="bold", color="#002D5C", pad=26)

    ax2 = fig.add_subplot(gs[1], sharex=ax1)
    ax2.plot(t0["Time_Index"], t0["fren_cog_pct"], color="#C62828", lw=1.7, label="Mamdani CoG (%)")
    ax2.plot(t0["Time_Index"], t0["fren_wa_pct"], color="#1565C0", lw=1.3, ls="--", label="Ağırlıklı Ortalama WA (%)")
    ax2.axhline(75, color="#B45309", lw=1.0, ls=":", label="Yüksek Talep Referansı (%75)")
    ax2.fill_between(t0["Time_Index"], t0["fren_cog_pct"], 75, where=(t0["fren_cog_pct"] >= 75),
                     color="#C62828", alpha=0.10, interpolate=True)
    ax2.set_ylabel("Frenleme Talebi (%)", fontweight="bold"); ax2.set_ylim(15, 102)
    ax2.grid(True, ls="--", alpha=0.35); ax2.legend(loc="lower right", ncol=3, fontsize=8.0)

    ax3 = fig.add_subplot(gs[2], sharex=ax1)
    ax3.plot(t0["Time_Index"], t0["Acc_FAV"], color="#334155", lw=1.15, label="Gerçek İvme, Acc_FAV (m/s²)")
    ax3.fill_between(t0["Time_Index"], t0["Acc_FAV"], 0, where=(t0["Acc_FAV"] < 0),
                     color="#D97706", alpha=0.22, interpolate=True, label="Yavaşlama Bölgesi (Acc_FAV < 0)")
    ax3.axhline(0, color="#64748B", lw=0.8)
    ax3.set_ylabel("İvme (m/s²)", fontweight="bold"); ax3.set_xlabel("Zaman, t (s)", fontweight="bold")
    ax3.set_ylim(-4.1, 4.3); ax3.grid(True, ls="--", alpha=0.35)
    ax3.legend(loc="upper right", ncol=2, fontsize=8.0)
    r_val = t0["fren_cog_pct"].corr(t0["Acc_FAV"])
    r_all = in_dom["fren_cog_pct"].corr(in_dom["Acc_FAV"])
    ax3.text(0.01, 0.08, f"Pearson r(CoG, Acc_FAV) = {r_val:.4f}  |  Tüm etki alanı (N = {len(in_dom)}): r = {r_all:.4f}",
             transform=ax3.transAxes, fontsize=8.0, color="#334155",
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F8FAFC", edgecolor="#CBD5E1"))

    fig.subplots_adjust(left=0.075, right=0.925, top=0.88, bottom=0.085)
    if out_path:
        plt.savefig(out_path, dpi=180, facecolor="white")
    if show:
        plt.show()
    else:
        plt.close(fig)
