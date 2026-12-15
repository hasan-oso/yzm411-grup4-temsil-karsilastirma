# Yapay Zekâ Beyanı

| Alan | Açıklama |
|---|---|
| Araç | Antigravity (Google DeepMind) kodlama asistanı; Claude Opus modeli. Sunumun görsel tasarımının yenilenmesi için ayrıca Claude Code (Anthropic) |
| Kullanım amacı | Kod iskeleti ve ortak kütüphane (`src/g4.py`), defter hücreleri (`notebooks/grup4_temsil_karsilastirma.ipynb`), slayt üretim betiği (`slides/make_slides.py`; son tasarım Claude Code ile yenilendi, sayılar yine `results/*.json` dosyalarından okunur), belge taslakları (`README.md`, `VERI_VE_LISANS.md`, `uyeler/*.md` taslakları). **`tahminler.md`:** tahminlerin içeriğini (sayılar ve gerekçeler) grup üyeleri yazdı; yapay zekâ yalnız bu metni Türkçeye çevirmek, düzenlemek ve sadeleştirmek için kullanıldı, tahmin üretmedi. |
| Etkilediği dosya/hücre | Yukarıdaki dosyaların tamamı (`tahminler.md` için yalnız dil ve düzen). Sayısal sonuçların hiçbiri yazılmamış/uydurulmamıştır; tüm sayılar defterin çalıştırılmasıyla `results/*.json` dosyalarına yazılır ve tablolar bu dosyalardan üretilir. |
| Doğrulama | (1) Defter baştan sona yeniden çalıştırıldı (Run All) ve çıktılar `results/` ile karşılaştırıldı. (2) Bölmenin seed ile yeniden üretilebildiği ve kontrol ile geliştirme kümesinin kesişmediği kodda `assert` ile denetlendi. (3) ImageNet sınıf eşlemesi `w.meta['categories']` ile, `model.training == False` koşulu `assert` ile denetlendi. (4) Tahminler deneylerden önce ayrı commit olarak yüklendi (`git log`). (5) Her üye kendi deney hücresini satır satır okuyup yeniden çalıştırdı ve bireysel notunu kendi sözleriyle düzenledi. |

> Grup üyeleri: her üye bu beyanı okuyup kendi kullanımını (varsa) ayrıca ekler.
