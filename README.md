# Otonom Araçlarda Güvenli Frenleme ve Takip Mesafesi Kontrolü (Mamdani Bulanık Mantık)

- **Üniversite / Ders:** Düzce Üniversitesi — Makine Öğrenmesi
- **Konu:** Bulanık Mantık Sistem Tasarımı
- **Hazırlayan:** Mirza Beyaz
- **Gerçek Veri Seti:** European Commission JRC [OpenACC Database](https://data.europa.eu/doi/10.2905/JRC.KMH3D00) (*Casale* kampanyası, 10 Hz) — `doi:10.2905/JRC.KMH3D00`
- **Referans Makale:** Makridis, M., Mattas, K., Anesiadou, A. ve Ciuffo, B. (2021). *Transportation Research Part C: Emerging Technologies*, 125, 103047. [`10.1016/j.trc.2021.103047`](https://doi.org/10.1016/j.trc.2021.103047)

## Proje Dosya Yapısı

Bu depo, modüler test yapısına (`fuzzy_logic.py` + `Test.ipynb`) uygun olarak düzenlenmiştir:

```text
duzce-bulanik-frenleme-github/
├── fuzzy_logic.py         # Üyelik fonksiyonları, 5×5 kural tabanı, Mamdani (CoG + simetrik WA)
├── data_loader.py         # Gerçek OpenACC Casale CSV indirme, birim dönüşümü ve toplu test
├── visualizations.py      # Tüm güncel grafikler (km/sa, m, Frenleme Talebi %)
├── Test.ipynb             # Google Colab uyumlu test ve doğrulama defteri (Test 0 – Test 8)
└── README.md              # Proje açıklaması ve GitHub / Colab kullanım adımları
```

## Doğrulanan Özet Sonuçlar

| Senaryo | Hız (km/sa) | Mesafe (m) | WA (%) | CoG N=501 (%) |
|---|---:|---:|---:|---:|
| Şehir İçi Takip | 40 | 50 | 26.00 | 26.00 |
| Soru 1 (Tek × Tek) | 28 | 22 | 50.00 | 50.00 |
| Soru 2 (Tek × İki) | 30 | 16 | 62.92 | 60.25 |
| Soru 3 (İki × İki) | 75 | 16 | 82.91 | 81.55 |
| Soru 4 (İki × Tek) | 75 | 50 | 62.80 | 60.12 |
| Otoyol Yakınlaşma | 110 | 15 | 91.50 | 90.25 |

- **Monotonluk (`121×101`):** CoG hız yönünde `%8.92`, mesafe yönünde `%8.33` yerel ihlal.
- **OpenACC Casale (`43.297` satır):** `[0,120] km/sa × [0,100] m` içinde `15.979` gözlem (`%36.91`); ort. `CoG = %84.85`, ort. `WA = %86.47`, `r(CoG, Acc_FAV) = -0.2751` (`Trajectory_ID = 0`: `-0.4266`).

## Google Colab'da Çalıştırma Adımları

1. Bu klasördeki tüm dosyaları GitHub deponuza yükleyin (veya ZIP'i indirip Colab'ın sol panelinden yükleyin).
2. `Test.ipynb` dosyasını **Google Colab**'da açın.
3. Üst menüden **Çalışma Zamanı → Tümünü Çalıştır** seçeneğini tıklayın.
4. Tüm test senaryoları, tablolar, monotonluk doğrulaması, gerçek **OpenACC Casale** analizi ve 4 grafik otomatik olarak çalıştırılacaktır.
