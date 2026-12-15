# YZM 411 Bilgisayarlı Görü — Grup 4
## Elle Seçilen Özellik mi, Öğrenilen Temsil mi?

**Grup Üyeleri:**
| Öğrenci No | Ad Soyad | Bireysel Deney | Bireysel Not |
|---|---|---|---|
| `230212925` | **Hasan Oso** | D1 — Sözlük boyutu (`K = 50, 200, 800`) | [`uyeler/uye1_D1_sozluk_boyutu.md`](uyeler/uye1_D1_sozluk_boyutu.md) |
| `230212908` | **Hamza Alaatar** | D2 — Eğitim miktarı (`20, 50, 100`) | [`uyeler/uye2_D2_egitim_miktari.md`](uyeler/uye2_D2_egitim_miktari.md) |
| `230212906` | **Abdullah Kennas** | D3 — Giriş çözünürlüğü (`112, 224, 448`) | [`uyeler/uye3_D3_cozunurluk.md`](uyeler/uye3_D3_cozunurluk.md) |
| `230212904` | **Rama Rayes** | D4 — Sınıflandırıcı (`LogReg, k-NN, RF`) | [`uyeler/uye4_D4_siniflandirici.md`](uyeler/uye4_D4_siniflandirici.md) |

Imagenette (160 px, 10 sınıf) üzerinde **aynı görüntüler**, **aynı ortak ön işleme** (kısa kenar 224 px) ve **aynı sınıflandırıcı** (lojistik regresyon) kullanılarak üç temsil karşılaştırılmıştır:
- **Temsil A:** HSV uzayında `8×8×8` renk histogramı (512 boyut, L1 normalize)
- **Temsil B:** SIFT (`cv2.SIFT_create`) + yalnız geliştirme-eğitim verisinden öğrenilen `K = 200` merkezli k-means görsel kelime çantası (200 boyut, kontrolde sabit)
- **Temsil C:** Hazır `ResNet-18 (IMAGENET1K_V1)` ağırlığının kendi dönüşümüyle `avgpool` çıkışı (512 boyut, `eval()` + `torch.inference_mode()`)

---

## Depo Düzeni ve Teslim Dosyaları

| Teslim Öğesi (Ortak Kural 7) | Dosya Yolu | Açıklama |
|---|---|---|
| **Tahmin dosyası (ayrı commit)** | [`tahminler.md`](tahminler.md) | Deneyler çalıştırılmadan önce ayrı commit olarak yüklendi (`git log`) |
| **Çalışan defter** | [`notebooks/grup4_temsil_karsilastirma.ipynb`](notebooks/grup4_temsil_karsilastirma.ipynb) | Tüm çıktılarıyla çalıştırılmış ana deney defteri |
| **Sonuç tablosu** | [`results/sonuc_tablosu.md`](results/sonuc_tablosu.md) / [`results/sonuc_tablosu.csv`](results/sonuc_tablosu.csv) | İstenen 7 sütunlu tam sonuç tablosu |
| **Sunum (12 slayt)** | [`slides/grup4_sunum.pptx`](slides/grup4_sunum.pptx) | `slides/make_gorseller.py` + `slides/make_slides.py` ile `results/*.json` çıktılarından üretilir |
| **Veri indirme ve kimlik listeleri** | [`data_indir.ps1`](data_indir.ps1), [`splits/`](splits/) | Görüntüler depoda yoktur; yalnız indirme adımı ve `seed=42` listeleri vardır |
| **Veri ve lisans notu** | [`VERI_VE_LISANS.md`](VERI_VE_LISANS.md) | Veri seti ve tüm modellerin sürüm, kaynak ve lisansları |
| **Bireysel üye notları (4 üye)** | [`uyeler/`](uyeler/) | Her üyenin yarım sayfalık D1–D4 deney notu |
| **Yapay zekâ beyanı** | [`YAPAY_ZEKA_BEYANI.md`](YAPAY_ZEKA_BEYANI.md) | Kullanılan araç, amaç, etkilenen dosyalar ve doğrulama |

---

## Yeniden Çalıştırma Adımları

```powershell
# 1. Bağımlılıkları kurun
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt

# 2. Imagenette-160 veri setini indirin (görüntüler data/ altına açılır, git'e eklenmez)
pwsh data_indir.ps1

# 3. (İsteğe bağlı) seed=42 bölme listelerini yeniden üretip doğrulayın
.venv\Scripts\python make_splits.py

# 4. Defteri baştan sona çalıştırın
.venv\Scripts\python -m nbconvert --to notebook --execute --inplace notebooks/grup4_temsil_karsilastirma.ipynb

# 5. Sunum görsellerini (slides/assets/) ve slaytları sonuç JSON'larından üretin
.venv\Scripts\python slides/make_gorseller.py
.venv\Scripts\python slides/make_slides.py
```

---

## Ana Bulgular Özeti (Yalnız Kontrol Kümesi, 500 Görüntü)

- **Ana karşılaştırma (aynı Lojistik Regresyon):** Temsil A **0,306** / 0,304 · Temsil B **0,406** / 0,391 · Temsil C **0,956** / 0,956 (Accuracy / macro-F1).
- **Koşul değişimi:** Gri tonlamada A şans düzeyine düşer (**0,110**, `Δ = -0,196`), B değişmez (**0,412**), C az etkilenir (**0,928**, `Δ = -0,028`). Merkez `%50` kırpmada en çok C etkilenir (**0,860**, `Δ = -0,096`).
- **Tek değişkenli deneyler:**
  - **D1 (Hasan Oso — Sözlük boyutu):** `K = 50 → 200 → 800` için doğruluk `0,360 → 0,406 → 0,424` (azalan kazanç, artan süre).
  - **D2 (Hamza Alaatar — Eğitim miktarı):** Sınıf başına 20 görüntüyle bile C **0,938** doğruluk verir.
  - **D3 (Abdullah Kennas — Giriş çözünürlüğü):** Kısa kenar `112 → 224 → 448` için doğruluk `0,904 → 0,956 → 0,938`; GPU süresi `1,28 → 3,34 → 11,94 ms/görüntü`.
  - **D4 (Rama Rayes — Sınıflandırıcı):** Aynı Temsil C üzerinde LogReg **0,956**, Random Forest **0,944**, k-NN **0,936** (fark yalnız 2 puan → fark sınıflandırıcıdan değil temsilden gelir).
