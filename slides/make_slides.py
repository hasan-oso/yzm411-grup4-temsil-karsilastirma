"""Sunum slaytlarını (en fazla 12) results/*.json dosyalarından ve slides/assets/ görsellerinden üretir.
Çalıştırma (sırayla):
    python slides/make_gorseller.py   # görsel malzeme -> slides/assets/   (data/ ve cache/ gerekir)
    python slides/make_slides.py      # -> slides/grup4_sunum.pptx
Sayılar elle yazılmaz; hepsi defterin ürettiği results/*.json dosyalarından okunur.
Grafikler PowerPoint şekilleriyle çizilir (düzenlenebilir); veri görselleri slides/assets/ içindedir."""
import io
import json
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
FIG = R / "figures"
AS = ROOT / "slides" / "assets"
J = lambda n: json.loads((R / n).read_text(encoding="utf-8"))
main, cond, d1, d2, d3, d4, k, log = (J(n) for n in [
    "ana_sonuclar.json", "kosul_degisimi.json", "D1_sozluk_boyutu.json", "D2_egitim_miktari.json",
    "D3_cozunurluk.json", "D4_siniflandirici.json", "hata_kontrolleri.json", "deney_kaydi.json"])
info = json.loads((AS / "parmak_bilgi.json").read_text(encoding="utf-8"))
cnd = {c["temsil"]: c for c in cond}
A, B, C = (main[r] for r in "ABC")
CLASSES = ["tench", "English springer", "cassette player", "chain saw", "church",
           "French horn", "garbage truck", "gas pump", "golf ball", "parachute"]

# ---------- grup bilgisi
STUDENTS = [("Hasan Oso", "230212925", "D1", "Sözlük boyutu"),
            ("Hamza Alaatar", "230212908", "D2", "Eğitim miktarı"),
            ("Abdullah Kennas", "230212906", "D3", "Giriş çözünürlüğü"),
            ("Rama Rayes", "230212904", "D4", "Sınıflandırıcı")]
COURSE = "YZM 411 Bilgisayarlı Görü"
TITLE_FULL = "Elle seçilen özellik mi, öğrenilen temsil mi?"

# ---------- biçim yardımcıları
f3 = lambda x: f"{x:.3f}".replace(".", ",")
f2 = lambda x: f"{x:.2f}".replace(".", ",")
puan = lambda x, d=1: f"{100 * x:+.{d}f}".replace(".", ",").replace("-", "−")
puan_abs = lambda x, d=0: f"{100 * abs(x):.{d}f}".replace(".", ",")
tr_up = lambda s: s.replace("i", "İ").replace("ı", "I").upper()
binlik = lambda n: f"{n:,}".replace(",", " ")

# ---------- tasarım sistemi: baskı atölyesi (riso) — kâğıt, mürekkep, üç spot renk
DISP, MONO, BODY = "Arial Black", "Consolas", "Arial"
PAPER, INK, GREY, LIGHT = "F1EDE2", "151515", "6E6A5F", "B9B3A3"
CA, CB, CC, YEL = "FF5B3A", "00A67E", "2433C9", "FFD23F"      # A: renk, B: SIFT, C: ResNet-18, vurgu
REPCOL = {"A": CA, "B": CB, "C": CC}
REPNAME = {"A": "Renk histogramı", "B": "SIFT + BoVW", "C": "ResNet-18"}
TOTAL = 12


def tint(hexc, f):
    """Rengi kâğıda doğru açar (f = 1 tam renk, 0 kâğıt)."""
    a, b = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in (hexc, PAPER)]
    return "".join(f"{round(b[i] + (a[i] - b[i]) * f):02X}" for i in range(3))


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
rgb = RGBColor.from_string
ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCH = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def rect(s, x, y, w, h, fill=None, line=None, lw=1.5, kind=MSO_SHAPE.RECTANGLE, name=None):
    sh = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fill)
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = rgb(line); sh.line.width = Pt(lw)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    if name:
        sh.name = name
    return sh


def hline(s, x1, y1, x2, y2, color=INK, w=2.0, dash=False):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = rgb(color); ln.line.width = Pt(w)
    if dash:
        ln.line.dash_style = MSO_LINE.DASH
    return ln


def txt(s, x, y, w, h, paras, size=14, color=INK, font=BODY, bold=False, align="l", anchor="t",
        after=0, line=None, rot=None, outline=None, name=None):
    """paras: str | [str | [(metin, {size,bold,color,font,spc,outline})]]"""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    if rot:
        tb.rotation = rot
    tf = tb.text_frame
    tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = ANCH[anchor]
    if isinstance(paras, str):
        paras = [paras]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = ALIGN[align]
        if after:
            para.space_after = Pt(after)
        if line:
            para.line_spacing = line
        for run in (p if isinstance(p, list) else [p]):
            t, o = (run, {}) if isinstance(run, str) else run
            rn = para.add_run(); rn.text = t
            f = rn.font
            f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold); f.name = o.get("font", font)
            oc = o.get("outline", outline)
            if oc:                                           # içi boş, çizgili yazı
                rPr = rn._r.get_or_add_rPr()
                ln = etree.Element(qn("a:ln")); ln.set("w", "19050")
                sf = etree.SubElement(ln, qn("a:solidFill")); etree.SubElement(sf, qn("a:srgbClr")).set("val", oc)
                rPr.insert(0, etree.Element(qn("a:noFill"))); rPr.insert(0, ln)
            else:
                f.color.rgb = rgb(o.get("color", color))
            if "spc" in o:
                rn._r.get_or_add_rPr().set("spc", str(o["spc"]))
    return tb


def reg_mark(s, cx, cy, color=INK, d=0.3):
    """Baskı tescil işareti (daire + artı)."""
    rect(s, cx - d / 2, cy - d / 2, d, d, line=color, lw=1.25, kind=MSO_SHAPE.OVAL)
    hline(s, cx - d * 0.8, cy, cx + d * 0.8, cy, color, 1.25)
    hline(s, cx, cy - d * 0.8, cx, cy + d * 0.8, color, 1.25)


def set_bg(s, color):
    s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(color)


def pic(s, src, x, y, w=None, h=None, border=None, bw=3.0, rot=None):
    p = s.shapes.add_picture(src if isinstance(src, io.BytesIO) else str(src), Inches(x), Inches(y),
                             Inches(w) if w else None, Inches(h) if h else None)
    if border:
        p.line.color.rgb = rgb(border); p.line.width = Pt(bw)
    if rot:
        p.rotation = rot
    return p


def frame(section, title, bg=PAPER, ink=INK):
    """Ortak çerçeve: koşan başlık, içi boş kare numarası, ana başlık, alt bilgi."""
    s = prs.slides.add_slide(BLANK); set_bg(s, bg)
    n = len(prs.slides)
    sub = GREY if bg == PAPER else INK
    txt(s, 0.6, 0.3, 8, 0.22, tr_up(f"G4 — {section}"), size=10, font=MONO, color=sub, bold=True)
    txt(s, 11.0, 0.12, 1.75, 0.95, f"{n:02d}", size=54, font=DISP, align="r", outline=ink)
    runs = title if isinstance(title, list) else [(title, {})]
    runs = [(r_, {}) if isinstance(r_, str) else r_ for r_ in runs]
    txt(s, 0.6, 0.72, 10.3, 1.0, [[(t_, {"color": o.get("color", ink)}) for t_, o in runs]],
        size=30, font=DISP, color=ink, line=0.95, name="Başlık")
    txt(s, 0.6, 7.13, 10, 0.2, f"{COURSE} · Grup 4 · {TITLE_FULL}", size=9, font=MONO, color=sub)
    return s


# ---------- elle çizilen sütun grafiği (değerler JSON'dan)
def bars(s, x, y, w, h, groups, series, fmt=f3, lab=18, lab_font=DISP, ymax=1.0, glab=11, gap=0.30, glines=1):
    """groups: alt etiketler; series: [(değerler, renkler)]. Eksen 0'dan başlar; kesikli çizgi = 1,0."""
    ns, ng = len(series), len(groups)
    pad_b = 0.2 * glines + 0.14
    base = y + h - pad_b
    ph = h - pad_b - 0.5
    top = base - ph
    hline(s, x, top, x + w, top, LIGHT, 0.75, dash=True)
    txt(s, x + w - 0.6, top - 0.2, 0.6, 0.18, f"{ymax:.1f}".replace(".", ","), size=9, font=MONO, color=GREY, align="r")
    gw = w / ng
    bw = gw * (1 - gap) / ns
    for gi in range(ng):
        for si, (vals, cols) in enumerate(series):
            v = vals[gi]; c = cols[gi] if isinstance(cols, list) else cols
            bx = x + gi * gw + gw * gap / 2 + si * bw
            bh = v / ymax * ph
            rect(s, bx, base - bh, bw, bh, fill=c, line=INK, lw=2.0)
            lh = lab / 72 * 1.3
            txt(s, bx - 0.15, base - bh - 0.06 - lh, bw + 0.3, lh, fmt(v), size=lab, font=lab_font,
                bold=lab_font == MONO, align="c", anchor="b")
        txt(s, x + gi * gw, base + 0.08, gw, 0.2 * glines, groups[gi].split("\n"), size=glab, font=MONO, color=INK, align="c", bold=True)
    hline(s, x, base, x + w, base, INK, 3.0)


# ==================================================================================================
# 1 — Kapak
# ==================================================================================================
s = prs.slides.add_slide(BLANK); set_bg(s, PAPER)
reg_mark(s, 0.45, 0.45); reg_mark(s, 12.88, 0.45)
txt(s, 0.85, 0.36, 6.5, 0.2, tr_up(f"{COURSE} · Grup 4"), size=11, font=MONO, bold=True, color=GREY)
txt(s, 6.2, 0.36, 6.3, 0.2, "GRUP SUNUMU · 12. HAFTA · 16.12.2026", size=11, font=MONO, bold=True, color=GREY, align="r")
txt(s, 0.8, 0.95, 7.8, 4.2, [[("Elle seçilen", {})], [("özellik mi,", {"color": CA})],
                              [("öğrenilen", {})], [("temsil mi?", {"color": CC})]],
    size=60, font=DISP, color=INK, line=0.82, name="Başlık")
txt(s, 0.85, 4.95, 6.3, 0.9, "Aynı görüntüler, aynı ön işleme, aynı lojistik regresyon. Üç temsil yan yana: "
    "renk histogramı, SIFT kelime çantası ve ResNet-18 vektörü.", size=15, color=INK)
pic(s, AS / "hero_ustuste.png", 7.65, 0.55, w=5.4, h=5.4)
sc = 5.4 / 1800
for r, (cx, cy, dx, dy, lab) in {"A": (600, 640, -0.55, -0.35, "renk\nhistogramı"), "B": (1200, 640, 0.55, -0.35, "SIFT\n+ BoVW"),
                                  "C": (900, 1150, 0, 0.45, "ResNet-18")}.items():
    px, py = 7.65 + cx * sc + dx, 0.55 + cy * sc + dy
    txt(s, px - 0.9, py - 0.6, 1.8, 1.1, r, size=84, font=DISP, color=PAPER, align="c", anchor="m")
    txt(s, px - 0.9, py + 0.48, 1.8, 0.5, lab.split("\n"), size=11, font=MONO, bold=True, color=PAPER, align="c")
txt(s, 7.65 + 900 * sc - 0.7, 0.55 + 800 * sc - 0.3, 1.4, 0.6, ["aynı", "LogReg"], size=11, font=MONO, bold=True, color=PAPER, align="c", anchor="m")
rect(s, 0, 6.2, 13.333, 1.3, fill=INK)
for i, (name, num, d, topic) in enumerate(STUDENTS):
    cx = 0.85 + i * 3.1
    txt(s, cx, 6.34, 2.9, 0.2, [[(d + " ", {"color": YEL}), (tr_up(topic), {"color": PAPER})]], size=11, font=MONO, bold=True)
    txt(s, cx, 6.62, 2.9, 0.4, name, size=19, font=DISP, color=PAPER)
    txt(s, cx, 7.04, 2.9, 0.2, num, size=12, font=MONO, color=LIGHT)

# ==================================================================================================
# 2 — Aynı fotoğraf, üç göz
# ==================================================================================================
s = frame("Problem", "Aynı fotoğraf. Üç farklı göz.")
pic(s, AS / "foto_temiz.png", 0.6, 1.9, w=3.6, h=2.7, border=INK, bw=4)
txt(s, 0.6, 4.68, 3.6, 0.4, ["val/n01440764/n01440764_7462.JPEG", "girdi · kısa kenar 224 px"], size=9.5, font=MONO, color=GREY)
txt(s, 0.6, 5.2, 3.6, 0.8, "Fark temsilden mi, sınıflandırıcıdan mı?", size=19, font=DISP, line=0.95)
txt(s, 0.6, 6.12, 3.7, 1.0, [[("H1 ", {"color": CA, "bold": True}), "temsil ≠ sınıflandırıcı"], [("H2 ", {"color": CB, "bold": True}), "sözlük yalnız geliştirmeden"],
                              [("H3 ", {"color": CC, "bold": True}), "gri ve kırpmanın etkisi"], [("H4 ", {"color": INK, "bold": True}), "sınıf bazında hata"]],
    size=11.5, font=MONO, after=2)
rows = [("A", "RENK HİSTOGRAMI · 512 BOYUT", f"{info['A_dolu_kutu']} / 512 kutu dolu · solda en baskın 8 renk"),
        ("B", "SIFT + KELİME ÇANTASI · 200 BOYUT", f"{info['sift_toplam']} anahtar nokta → {info['B_dolu_kelime']} / 200 kelime dolu · solda en güçlü 160"),
        ("C", "RESNET-18 VEKTÖRÜ · 512 BOYUT", "512 sayının tamamı dolu · ağın veriden öğrendiği özet")]
for i, (r, head, cap) in enumerate(rows):
    y0 = 1.9 + i * 1.7
    rect(s, 4.75, y0, 0.95, 0.95, fill=REPCOL[r], line=INK, lw=2.5)
    txt(s, 4.75, y0, 0.95, 0.95, r, size=44, font=DISP, color=PAPER, align="c", anchor="m")
    txt(s, 5.95, y0 - 0.02, 6.8, 0.22, head, size=12, font=MONO, bold=True, color=REPCOL[r])
    vy, vh = y0 + 0.3, 0.8
    if r == "A":
        pic(s, AS / "parmak_A_palet.png", 5.95, vy, w=1.55, h=vh, border=INK, bw=2)
    elif r == "B":
        pic(s, AS / "parmak_B_sift.png", 5.95, vy, w=1.55, h=vh, border=INK, bw=2)
    else:
        rect(s, 5.95, vy, 1.55, vh, fill=INK)
        txt(s, 5.95, vy, 1.55, vh, ["avgpool", "çıkışı"], size=11, font=MONO, bold=True, color=PAPER, align="c", anchor="m")
    pic(s, AS / f"parmak_{r}.png", 7.75, vy, w=4.95, h=vh)
    hline(s, 7.75, vy + vh, 12.7, vy + vh, INK, 2.0)
    txt(s, 5.95, vy + vh + 0.1, 6.8, 0.2, cap, size=10, font=MONO, color=GREY)

# ==================================================================================================
# 3 — Veri ve protokol
# ==================================================================================================
s = frame("Veri ve protokol", "Ayar bir kümede, rapor başka kümede")
N_TR, N_VA = 9469, 3925                                           # imagenette2-160 (VERI_VE_LISANS.md)
W = 12.1
unit = W / N_TR
n_tr, n_va, n_ctrl = 800, 200, 500
txt(s, 0.6, 1.88, 8, 0.2, f"train/ · {binlik(N_TR)} görüntü", size=11, font=MONO, bold=True)
rect(s, 0.6, 2.15, N_TR * unit, 0.55, fill=tint(GREY, 0.18), line=INK, lw=2)
rect(s, 0.6, 2.15, n_tr * unit, 0.55, fill=GREY, line=INK, lw=2)
rect(s, 0.6 + n_tr * unit, 2.15, n_va * unit, 0.55, fill=YEL, line=INK, lw=2)
txt(s, 0.6 + (n_tr + n_va) * unit + 0.15, 2.22, 7, 0.4, "← geliştirme: sınıf başına 100 = 800 eğitim + 200 doğrulama", size=11.5, font=MONO, bold=True, anchor="m")
txt(s, 0.6, 3.1, 8, 0.2, f"val/ · {binlik(N_VA)} görüntü", size=11, font=MONO, bold=True)
rect(s, 0.6, 3.37, N_VA * unit, 0.55, fill=tint(GREY, 0.18), line=INK, lw=2)
rect(s, 0.6, 3.37, n_ctrl * unit, 0.55, fill=INK, line=INK, lw=2)
txt(s, 0.6 + n_ctrl * unit + 0.15, 3.44, 5, 0.4, "← kontrol: sınıf başına 50 = 500", size=11.5, font=MONO, bold=True, anchor="m")
txt(s, 6.0, 2.95, 6.7, 1.3, binlik(n_tr + n_va + n_ctrl), size=56, font=DISP, align="r", anchor="b")
txt(s, 6.0, 4.28, 6.7, 0.25, f"görüntü kullanıldı (800 + 200 + 500) · veri kümesinde toplam {binlik(N_TR + N_VA)}", size=11, font=MONO, color=GREY, align="r")
for i, (num, head, body) in enumerate([("1", "seed = 42", "Bölme ve tüm rastgelelik sabit. Kimlik listeleri splits/ klasöründe; görüntüler depoda yok."),
                                       ("2", "Ayar yalnız doğrulamada", "C ve K doğrulamada seçilir, dondurulur; sonra 1000 görüntüyle yeniden eğitilir."),
                                       ("3", "Kontrol yalnız rapor için", "500 görüntüye ayar için bakılmadı. Ortak ön işleme: kısa kenar 224 px.")]):
    cx = 0.6 + i * 4.1
    hline(s, cx, 4.85, cx + 3.85, 4.85, INK, 3)
    txt(s, cx, 4.95, 0.9, 1.0, num, size=54, font=DISP, outline=INK)
    txt(s, cx + 0.85, 5.05, 3.0, 0.7, head, size=15, font=DISP, line=0.95)
    txt(s, cx + 0.85, 5.8, 3.0, 1.0, body, size=12.5)
txt(s, 0.6, 6.88, 12.1, 0.2, f"donanım: {log['donanim']['gpu']} · {log['donanim']['cpu_count']} çekirdek · torch {log['donanim']['torch'].split('+')[0]} "
    f"· defterin toplam süresi {log['toplam_sure_s'] / 60:.1f} dk", size=10, font=MONO, color=GREY)

# ==================================================================================================
# 4 — Hazır model kontrolü
# ==================================================================================================
s = frame("Hazır model kontrolü · ders slaydı 69", "Hazır modeli doğru kullandık mı?")
qa = [("Ön işleme ağırlıkla uyumlu mu?", "Evet. ResNet18_Weights.IMAGENET1K_V1.transforms(): 256 → 224 kırpma, ImageNet ortalama/std. Elle normalizasyon yok."),
      ("Çıktıdaki sınıf kimliği hangi etikete ait?", "fc (1000 sınıf) kullanılmadı; 512 boyutlu avgpool alındı. Etiketlerimiz 0–9 (sıralı WordNet klasörü); ImageNet eşlemesi meta['categories'] ile doğrulandı."),
      ("eval ve inference_mode doğru yerde mi?", "model.eval() bir kez; her çıkarım torch.inference_mode() içinde; assert not model.training."),
      ("Kutu hangi görüntü ölçeğine ait?", "Algılama kutusu yok. Tek \"kutu\" merkez %50 kırpma: orijinal ölçekte hesaplanır, sonra ortak ön işleme."),
      ("Maske sürekli skor mu, sınıf kimliği mi?", "Maske yok. Çıktı sürekli değerli 512 boyutlu vektör; sınıf kimliğini lojistik regresyon verir.")]
for i, (q, a) in enumerate(qa):
    y0 = 1.85 + i * 1.0
    hline(s, 0.6, y0, 12.7, y0, INK, 2.5)
    txt(s, 0.6, y0 + 0.08, 0.9, 0.9, str(i + 1), size=44, font=DISP, outline=INK)
    txt(s, 1.55, y0 + 0.12, 3.7, 0.85, q, size=15, font=DISP, line=0.95)
    txt(s, 5.5, y0 + 0.14, 5.4, 0.85, a, size=12.5)
hline(s, 0.6, 6.85, 12.7, 6.85, INK, 2.5)
stamp = rect(s, 11.1, 2.6, 1.7, 1.0, fill=PAPER, line=CA, lw=4)
stamp.rotation = -8
tf_ = stamp.text_frame; tf_.margin_left = tf_.margin_right = 0
for i_, t__ in enumerate(["5 / 5", "DOĞRULANDI"]):
    pg = tf_.paragraphs[0] if i_ == 0 else tf_.add_paragraph()
    pg.alignment = PP_ALIGN.CENTER
    rn = pg.add_run(); rn.text = t__; rn.font.size = Pt(15 if i_ == 0 else 13); rn.font.name = DISP; rn.font.color.rgb = rgb(CA)

# ==================================================================================================
# 5 — Ana karşılaştırma
# ==================================================================================================
s = frame("Ana karşılaştırma", [("Fark ", {}), ("temsilden", {"color": CC}), (" geliyor", {})])
SC = 12.1
for i, r in enumerate("ABC"):
    y0 = 1.95 + i * 1.5
    m = main[r]
    txt(s, 0.6, y0 - 0.02, 8, 0.22, (tr_up(f"{r} · {REPNAME[r]}") + f" · C = {m['C']:g} · macro-F1 {f3(m['macro_f1'])}").replace("C = 0.", "C = 0,"),
        size=11, font=MONO, bold=True, color=GREY)
    rect(s, 0.6, y0 + 0.28, m["acc"] * SC, 0.95, fill=REPCOL[r], line=INK, lw=3)
    txt(s, 0.6, y0 + 0.28, m["acc"] * SC - 0.2, 0.95, f3(m["acc"]), size=34, font=DISP, color=PAPER, align="r", anchor="m")
hline(s, 0.6, 6.4, 0.6 + SC, 6.4, INK, 2.5)
for t_ in (0, 0.25, 0.5, 0.75, 1.0):
    hline(s, 0.6 + t_ * SC, 6.4, 0.6 + t_ * SC, 6.5, INK, 2.0)
    txt(s, 0.6 + t_ * SC - 0.4, 6.52, 0.8, 0.2, f"{t_:.2f}".replace(".", ","), size=10, font=MONO, color=GREY, align="c")
txt(s, 5.9, 1.45, 6.8, 2.2, f"+{puan_abs(C['acc'] - A['acc'])}", size=120, font=DISP, color=INK, align="r", anchor="b")
txt(s, 5.9, 3.72, 6.8, 0.25, f"puan: C − A, aynı lojistik regresyon (B'ye göre +{puan_abs(C['acc'] - B['acc'])})", size=11.5, font=MONO, bold=True, color=INK, align="r")
okA, okB, okC = 0.25 <= A["acc"] <= 0.40, 0.40 <= B["acc"] <= 0.55, C["acc"] > 0.90
txt(s, 0.6, 6.85, 12.1, 0.2, f"TAHMİN KONTROLÜ   A %25–40 {'✓' if okA else '✗'}    B %40–55 {'✓' if okB else '✗'}    C > %90 {'✓' if okC else '✗'}"
    "    · kontrol kümesi, 500 görüntü", size=10.5, font=MONO, bold=True, color=GREY)

# ==================================================================================================
# 6 — Karışıklık matrisleri
# ==================================================================================================
s = frame("Sınıf bazında hata · H4", [("A ve B dağınık, ", {}), ("C köşegende", {"color": CC})])


def top_conf(cm):
    return max((cm[i][j], i, j) for i in range(10) for j in range(10) if i != j)


nA, iA, jA = top_conf(A["cm"]); nB, iB, jB = top_conf(B["cm"])
wC = min(range(10), key=lambda i: C["per_class_f1"][i])
nC, jC = max((C["cm"][wC][j], j) for j in range(10) if j != wC)
notes = {"A": f"en sık hata: {CLASSES[iA]} → {CLASSES[jA]} ({nA})",
         "B": f"en sık hata: {CLASSES[iB]} → {CLASSES[jB]} ({nB})",
         "C": f"en zayıf sınıf: {CLASSES[wC]} (F1 {f2(C['per_class_f1'][wC])}); {nC} görüntü {CLASSES[jC]}'a"}
for i, r in enumerate("ABC"):
    cx = 0.6 + i * 4.1
    rect(s, cx, 1.9, 0.5, 0.5, fill=REPCOL[r], line=INK, lw=2)
    txt(s, cx, 1.9, 0.5, 0.5, r, size=22, font=DISP, color=PAPER, align="c", anchor="m")
    txt(s, cx + 0.62, 1.9, 3.3, 0.5, [[(f"acc {f3(main[r]['acc'])}", {"font": DISP, "size": 15})], [(f"macro-F1 {f3(main[r]['macro_f1'])}", {"font": MONO, "size": 10.5, "color": GREY})]],
        size=15, anchor="m")
    pic(s, AS / f"cm_{r}.png", cx - 0.05, 2.5, w=3.9, h=3.9 * 4.3 / 4.2)
    txt(s, cx, 6.5, 3.9, 0.5, notes[r], size=11, font=MONO, color=INK)

# ==================================================================================================
# 7 — Koşul değişimi
# ==================================================================================================
s = frame("Koşul değişimi · H3", "Gri ve kırpma: kim neye duyarlı?")
for i, (fn, cap) in enumerate([("foto_temiz", "temiz"), ("foto_gri", "(i) gri"), ("foto_kirpma", "(ii) merkez %50")]):
    pic(s, AS / f"{fn}.png", 0.6 + i * 1.95, 1.9, w=1.8, h=1.35, border=INK, bw=2.5)
    txt(s, 0.6 + i * 1.95, 3.3, 1.8, 0.2, cap, size=10, font=MONO, bold=True, align="c")
txt(s, 6.7, 1.85, 6.0, 1.6, [[("Renk histogramı", {"font": DISP, "color": CA}), " renge bağlı: gri tonlamada şans düzeyine çöktü."],
                             [("ResNet-18", {"font": DISP, "color": CC}), " şekle ve bağlama duyarlı: kırpmada en çok o kaybetti."],
                             [("SIFT", {"font": DISP, "color": CB}), " zaten gri çalışır: gride değişmedi."]], size=14.5, after=5)
sh1 = lambda c: tint(c, 0.55)
sh2 = lambda c: tint(c, 0.28)
series = [([cnd[r]["temiz_acc"] for r in "ABC"], [CA, CB, CC]),
          ([cnd[r]["gri_acc"] for r in "ABC"], [sh1(c) for c in (CA, CB, CC)]),
          ([cnd[r]["kirpma50_acc"] for r in "ABC"], [sh2(c) for c in (CA, CB, CC)])]
bars(s, 0.6, 3.75, 8.2, 3.2, [f"{r} · {REPNAME[r]}" for r in "ABC"], series, fmt=f2, lab=11, lab_font=MONO, glab=11)
for j, (nm, f_) in enumerate([("temiz", 1.0), ("gri", 0.55), ("kırpma", 0.28)]):
    rect(s, 6.5 + j * 0.95, 3.42, 0.2, 0.2, fill=tint(GREY, f_), line=INK, lw=1.25)
    txt(s, 6.77 + j * 0.95, 3.42, 0.7, 0.2, nm, size=9.5, font=MONO, color=GREY, anchor="m")
worst_g = min("ABC", key=lambda r: cnd[r]["Δ gri"]); worst_k = min("ABC", key=lambda r: cnd[r]["Δ kirpma50"])
txt(s, 9.3, 3.55, 3.4, 0.2, "DOĞRULUK DEĞİŞİMİ · PUAN", size=10, font=MONO, bold=True, color=GREY)
for i, r in enumerate("ABC"):
    y0 = 3.95 + i * 1.0
    hline(s, 9.3, y0, 12.7, y0, INK, 2)
    rect(s, 9.3, y0 + 0.14, 0.42, 0.42, fill=REPCOL[r], line=INK, lw=2)
    txt(s, 9.3, y0 + 0.14, 0.42, 0.42, r, size=16, font=DISP, color=PAPER, align="c", anchor="m")
    for j, (key, nm, wr) in enumerate([("Δ gri", "gri", worst_g), ("Δ kirpma50", "kırpma", worst_k)]):
        bx = 9.9 + j * 1.5
        if r == wr:
            rect(s, bx - 0.05, y0 + 0.1, 1.38, 0.78, fill=YEL)
        txt(s, bx, y0 + 0.12, 1.3, 0.2, nm, size=9.5, font=MONO, color=GREY)
        txt(s, bx, y0 + 0.34, 1.3, 0.5, puan(cnd[r][key]), size=22, font=DISP)

# ==================================================================================================
# 8 / 9 — Tek değişkenli deneyler
# ==================================================================================================
def exp_panel(s, x, w, idx, sub, chart_fn, insight):
    name, num, d, topic = STUDENTS[idx]
    txt(s, x, 1.8, 1.7, 1.0, d, size=54, font=DISP, outline=INK)
    txt(s, x + 1.85, 1.9, w - 1.85, 0.8, [[(tr_up(name), {"font": DISP, "size": 15})], [(f"{num} · {sub}", {"font": MONO, "size": 10.5, "color": GREY})]], size=15, line=0.95)
    chart_fn()
    txt(s, x, 6.12, w, 0.9, insight, size=13.5, after=3)


s = frame("Tek değişkenli deneyler", [("Sözlük büyüdükçe, ", {}), ("veri azaldıkça", {"color": CC})])
hline(s, 6.67, 1.85, 6.67, 6.95, INK, 2.5)
exp_panel(s, 0.6, 5.7, 0, "Temsil B · K = 50 / 200 / 800",
          lambda: bars(s, 0.6, 2.75, 5.7, 3.3, [f"K = {r['K']}" for r in d1], [([r["acc"] for r in d1], CB)], lab=20),
          [[(f"K 50 → 200: {puan(d1[1]['acc'] - d1[0]['acc'])} puan. ", {"font": DISP}), f"200 → 800: yalnız {puan(d1[2]['acc'] - d1[1]['acc'])} puan."],
           f"k-means süresi {d1[1]['sure_s']:.1f} s → {d1[2]['sure_s']:.0f} s. Azalan kazanç (tahmin ✓)."])
exp_panel(s, 7.0, 5.7, 1, "A, B, C · sınıf başına 20 / 50 / 100",
          lambda: bars(s, 7.0, 2.75, 5.7, 3.3, [f"{r} · {REPNAME[r]}" for r in "ABC"],
                       [([row[f"{r}_acc"] for r in "ABC"], [tint(c, f_) for c in (CA, CB, CC)]) for row, f_ in zip(d2, (0.3, 0.6, 1.0))],
                       fmt=f2, lab=11, lab_font=MONO),
          [[(f"C 20 görüntüde bile {f3(d2[0]['C_acc'])}. ", {"font": DISP}), "Eğri düz (tahmin ✓)."],
           "A ve B beklenenden az düştü; 20 → 50 arası dalgalı. Açık → koyu: 20, 50, 100."])

s = frame("Tek değişkenli deneyler", [("Çözünürlük ve ", {}), ("sınıflandırıcı", {"color": CC})])
hline(s, 6.67, 1.85, 6.67, 6.95, INK, 2.5)
exp_panel(s, 0.6, 5.7, 2, "Temsil C · 112 / 224 / 448 px",
          lambda: bars(s, 0.6, 2.75, 5.7, 3.3, [f"{r['kisa_kenar']} px\n{f2(r['ms_goruntu'])} ms/görüntü" for r in d3], [([r["acc"] for r in d3], CC)],
                       lab=20, glines=2),
          [[(f"112 px: {puan(d3[0]['acc'] - d3[1]['acc'])} puan, " + str(round(d3[1]["ms_goruntu"] / d3[0]["ms_goruntu"], 1)).replace(".", ",") + "× hızlı. ", {"font": DISP}),
            f"448 px: süre {str(round(d3[2]['ms_goruntu'] / d3[1]['ms_goruntu'], 1)).replace('.', ',')}×, doğruluk {puan(d3[2]['acc'] - d3[1]['acc'])} puan."],
           "Kaynak 160 px; büyütmek yeni bilgi eklemez (tahmin ✓)."])
spread = max(r["acc"] for r in d4) - min(r["acc"] for r in d4)
exp_panel(s, 7.0, 5.7, 3, "Temsil C · 3 sınıflandırıcı",
          lambda: bars(s, 7.0, 2.75, 5.7, 3.3, ["Lojistik reg.", "k-NN (k=5)", "Random Forest"], [([r["acc"] for r in d4], CC)], lab=20),
          [[(f"Üçü arasındaki fark yalnız {puan_abs(spread, 1)} puan. ", {"font": DISP}), f"Temsili değiştirmek {puan_abs(C['acc'] - A['acc'])} puan getirdi (H1)."],
           "Sütunlar 0'dan başlar: fark gözle de görünmez."])

# ==================================================================================================
# 10 — Hata incelemesi
# ==================================================================================================
s = frame("Hata incelemesi", "Üç hata, üç kontrol")
src = Image.open(FIG / "hata_ornekleri.png").convert("RGB")
panels = {"K1": (18, 72, 556, 439), "K2": (572, 77, 1110, 434), "K3": (1150, 60, 1660, 440)}
PANEL = {}
for kk, bx_ in panels.items():
    PANEL[kk] = io.BytesIO(); src.crop(bx_).save(PANEL[kk], format="PNG")
k1, k2, k3 = k["K1"], k["K2"], k["K3"]
cases = [("K1", "gas pump ➜ chain saw", "val/n03425413/n03425413_430.JPEG", "Yakın çekim tabanca ve hortum, testere sapına benziyor.",
          "Geliştirme verisi sınıf başına 300'e", f"{f2(k1['gas_pump_recall_once'])} ➜ {f2(k1['gas_pump_recall'])}", f"gas pump recall · acc {f3(k1['acc'])}", k1["ornek_tahmin"], "gas pump", -2.0),
         ("K2", "golf ball ➜ parachute", "val/n03445777/n03445777_7212.JPEG", "Top çok küçük; gökyüzü ve dağ sahnesi baskın.",
          "Test zamanı: tam + çevirme + 5 kırpma", f"{f2(k2['golf_ball_recall_once'])} ➜ {f2(k2['golf_ball_recall'])}", f"golf ball recall · acc {f3(k2['acc'])}", k2["ornek_tahmin"], "golf ball", 1.5),
         ("K3", "cassette ➜ garbage truck", "val/n02979186/n02979186_19322.JPEG", "Beyaz zeminde gümüş ürün: düşük doygunluk, renkte şekil yok.",
          "A ⊕ B birleştirme (712 boyut)", f"{k3['cp_to_gt_once']} ➜ {k3['cp_to_gt']}", f"cassette → truck hatası · acc {f3(k3['acc'])}", k3["ornek_tahmin"], "cassette player", -1.2)]
for i, (kk, ttl, fn, why, ctl, metric, mlab, after_pred, truth, rot) in enumerate(cases):
    cx = 0.6 + i * 4.1
    pw, ph = 3.7, 2.05
    im = Image.open(PANEL[kk]); ir = im.width / im.height; PANEL[kk].seek(0)
    if kk != "K3":
        p = pic(s, PANEL[kk], cx + 0.05, 1.95, pw, ph, border=INK, bw=3, rot=rot)
        if ir > pw / ph:
            c_ = (1 - (pw / ph) / ir) / 2; p.crop_left = p.crop_right = c_
        else:
            c_ = (1 - ir / (pw / ph)) / 2; p.crop_top = p.crop_bottom = c_
    else:
        rect(s, cx + 0.05, 1.95, pw, ph, fill="FFFFFF", line=INK, lw=3).rotation = rot
        pic(s, PANEL[kk], cx + 0.05 + (pw - ph * ir) / 2, 1.95, ph * ir, ph, rot=rot)
    rect(s, cx - 0.02, 1.82, 0.55, 0.3, fill=INK)
    txt(s, cx - 0.02, 1.82, 0.55, 0.3, kk, size=12, font=DISP, color=PAPER, align="c", anchor="m")
    txt(s, cx, 4.2, 3.85, 0.3, ttl, size=14, font=DISP)
    txt(s, cx, 4.52, 3.85, 0.2, fn, size=9, font=MONO, color=GREY)
    txt(s, cx, 4.78, 3.85, 0.5, why, size=12)
    hline(s, cx, 5.42, cx + 3.85, 5.42, INK, 3)
    txt(s, cx, 5.5, 3.85, 0.2, "SONRAKİ KONTROL", size=9.5, font=MONO, bold=True, color=GREY)
    txt(s, cx, 5.7, 3.85, 0.25, ctl, size=12, bold=True)
    txt(s, cx, 6.0, 3.85, 0.5, metric, size=26, font=DISP)
    txt(s, cx, 6.5, 3.85, 0.2, mlab, size=10, font=MONO, color=GREY)
    fixed = after_pred == truth
    txt(s, cx, 6.75, 3.85, 0.2, "örnek düzeldi" if fixed else f"örnek hâlâ yanlış (→ {after_pred})", size=10, font=MONO, bold=True, color=CB if fixed else CA)

# ==================================================================================================
# 11 — Sınırlar (sarı)
# ==================================================================================================
s = frame("Sınırlar ve kaynaklar", "Sonuçlara ne kadar güvenmeli?", bg=YEL)
lims = [("Veri sızıntısı riski", "ResNet-18 ImageNet-1k'da önceden eğitildi; Imagenette görüntüleri ImageNet'ten geliyor. C'nin sonucu iyimser olabilir."),
        ("160 px kaynak", "224 ve 448 px girişler büyütmedir; D3 gerçek yüksek çözünürlük etkisini ölçmez."),
        ("Küçük kontrol kümesi", "500 görüntü: 1 görüntü = 0,2 puan. ±2 puanlık farklar gürültü sınırında."),
        ("C ızgarası alt uçta", "B ve C için seçilen C = 0,001 ızgaranın alt ucu; ızgara kontrol görüldükten sonra değiştirilmedi.")]
for i, (h, t_) in enumerate(lims):
    cx, cy = 0.6 + (i % 2) * 6.25, 1.85 + (i // 2) * 2.0
    hline(s, cx, cy, cx + 5.85, cy, INK, 4)
    txt(s, cx, cy + 0.1, 0.9, 1.0, str(i + 1), size=48, font=DISP, outline=INK)
    txt(s, cx + 0.95, cy + 0.2, 4.9, 0.35, h, size=18, font=DISP)
    txt(s, cx + 0.95, cy + 0.68, 4.9, 1.1, t_, size=13.5)
hline(s, 0.6, 5.85, 12.7, 5.85, INK, 4)
txt(s, 0.6, 5.98, 5.9, 0.9, [[("KAYNAK VE LİSANS  ", {"bold": True}), "Imagenette: Apache 2.0 (görüntüler ImageNet koşullarına tabi) · torchvision ve ağırlık: BSD-3 · OpenCV: Apache 2.0 · scikit-learn: BSD-3. VERI_VE_LISANS.md"]],
    size=10.5, font=MONO)
txt(s, 6.85, 5.98, 5.85, 0.9, [[("YAPAY ZEKÂ BEYANI  ", {"bold": True}), "Tahminlerin içeriğini üyeler yazdı; yapay zekâ kod, defter, belge taslakları, çeviri/düzen ve slayt tasarımı için kullanıldı. Tüm sayılar defter çıktısından. YAPAY_ZEKA_BEYANI.md"]],
    size=10.5, font=MONO)

# ==================================================================================================
# 12 — Sonuç
# ==================================================================================================
s = prs.slides.add_slide(BLANK); set_bg(s, INK)
n_ = len(prs.slides)
reg_mark(s, 0.45, 0.45, PAPER); reg_mark(s, 12.88, 0.45, PAPER)
txt(s, 0.85, 0.33, 9, 0.22, tr_up("G4 — sonuç"), size=10, font=MONO, color=LIGHT, bold=True)
txt(s, 10.4, 0.55, 2.3, 0.95, f"{n_:02d}", size=54, font=DISP, align="r", outline=PAPER)
txt(s, 0.85, 0.75, 9.3, 0.5, "Fark temsilden geliyor, sınıflandırıcıdan değil.", size=22, font=DISP, color=PAPER)
txt(s, 0.7, 1.5, 7.2, 3.2, f"{puan_abs(C['acc'] - A['acc'])}", size=250, font=DISP, color=YEL, anchor="m", line=0.8)
txt(s, 7.9, 1.5, 4.9, 3.2, f"{puan_abs(spread)}", size=250, font=DISP, color=PAPER, anchor="m", line=0.8)
txt(s, 0.85, 4.75, 6.6, 0.6, [[("puan — temsili değiştirince", {"bold": True, "color": YEL})], f"A {f3(A['acc'])} ➜ B {f3(B['acc'])} ➜ C {f3(C['acc'])}  (aynı lojistik regresyon)"],
    size=12.5, font=MONO, color=PAPER)
txt(s, 7.95, 4.75, 4.9, 0.6, [[("puan — sınıflandırıcıyı değiştirince", {"bold": True, "color": PAPER})],
                              f"{f3(min(r['acc'] for r in d4))} – {f3(max(r['acc'] for r in d4))}  (aynı temsil C)"], size=12.5, font=MONO, color=PAPER)
gain_ab = k3["acc"] - B["acc"]
take = [("A", CA, f"Renk histogramı renge bağlı: gride geçince {puan(cnd['A']['Δ gri'])} puan."),
        ("C", "6D7BFF", f"Öğrenilen temsil şekle ve bağlama duyarlı: kırpmada {puan(cnd['C']['Δ kirpma50'])} puan."),
        ("B", CB, f"El yapımı özellikleri birleştirmek (A ⊕ B), B'ye göre {puan(gain_ab, 0)} puan; yine C'nin çok gerisinde.")]
for i, (r, col, t_) in enumerate(take):
    cx = 0.85 + i * 4.05
    hline(s, cx, 5.65, cx + 3.75, 5.65, col, 4)
    txt(s, cx, 5.75, 3.75, 0.9, t_, size=13, color=PAPER)
txt(s, 0.85, 6.78, 6, 0.4, "Teşekkürler · Sorularınız?", size=20, font=DISP, color=PAPER)
txt(s, 6.4, 6.9, 6.3, 0.2, "notebooks/grup4_temsil_karsilastirma.ipynb · results/sonuc_tablosu.md", size=10, font=MONO, color=LIGHT, align="r")

assert len(prs.slides) <= TOTAL, "en fazla 12 slayt"
out = ROOT / "slides" / "grup4_sunum.pptx"
prs.save(out)
print("kaydedildi:", out.name, "| slayt sayisi:", len(prs.slides))
