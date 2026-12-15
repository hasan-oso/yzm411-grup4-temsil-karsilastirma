"""Sunumun görsel malzemesini üretir -> slides/assets/
  * parmak_*.png   : kontrol kümesindeki ilk görüntünün üç temsildeki "parmak izi" (gerçek özellik vektörleri)
  * foto_*.png     : aynı görüntü: temiz / gri / merkez %50 kırpma
  * cm_*.png       : karışıklık matrisleri (results/ana_sonuclar.json)
  * hero_ustuste.png: kapak görseli (üç renk katmanı, üst üste baskı)
Çalıştırma: python slides/make_gorseller.py   (data/ klasörü ve cache/sift_desc.pkl gerekir)"""
import json
import pickle
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import g4  # noqa: E402

OUT = ROOT / "slides" / "assets"
OUT.mkdir(exist_ok=True)
PAPER, INK = "F1EDE2", "151515"
COL = {"A": "FF5B3A", "B": "00A67E", "C": "2433C9"}
hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

splits = g4.load_splits()
rel = splits["control"][0]                      # val/n01440764/n01440764_7462.JPEG
print("görüntü:", rel)
img = g4.prepare([rel])[0]                      # ortak ön işleme (kısa kenar 224)
img.save(OUT / "foto_temiz.png")
g4.prepare([rel], "gri")[0].save(OUT / "foto_gri.png")
g4.prepare([rel], "kirpma50")[0].save(OUT / "foto_kirpma.png")

# ---------- üç temsilin gerçek özellik vektörleri
fA = g4.feats_A([img])[0]
DESC = pickle.loads((g4.CACHE_DIR / "sift_desc.pkl").read_bytes())
km = g4.learn_vocab(DESC["dev_train"], K=200)   # defterdekiyle aynı sözlük (seed = 42)
fB = g4.bovw(DESC["control"][:1], km)[0]
fC = g4.ResNetFeat()([img])[0]
print("boyutlar:", fA.shape, fB.shape, fC.shape)


def barcode(v, color, name, w=3000, h=260, power=0.6):
    """Her kutu/boyut bir çubuk; çubuk yüksekliği değerle orantılı (güç dönüşümü yalnız görünürlük için)."""
    n = len(v)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    m = float(np.max(v)) or 1.0
    step = w / n
    for i, x in enumerate(v):
        bh = (max(x, 0) / m) ** power * (h - 6)
        if bh < 1.5 and x > 0:
            bh = 1.5
        d.rectangle([i * step + step * 0.12, h - bh, (i + 1) * step - step * 0.12, h], fill=hexrgb(color) + (255,))
    im.save(OUT / f"parmak_{name}.png")


barcode(fA, COL["A"], "A"); barcode(fB, COL["B"], "B"); barcode(fC, COL["C"], "C", power=0.9)

# A: baskın renkler (en yüklü 8 kutunun merkez rengi, genişlik = kütle)
top = np.argsort(fA)[::-1][:8]
pal = Image.new("RGB", (1200, 200), hexrgb(PAPER)); d = ImageDraw.Draw(pal)
x0, tot = 0, fA[top].sum()
for b in top:
    hi, si, vi = b // 64, (b // 8) % 8, b % 8                 # cv2.calcHist düzeni: H, S, V
    hsv = np.uint8([[[int((hi + .5) * 22.5), int((si + .5) * 32), int((vi + .5) * 32)]]])
    rgb = tuple(int(c) for c in cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)[0, 0])
    wdt = fA[b] / tot * 1200
    d.rectangle([x0, 0, x0 + wdt, 200], fill=rgb); x0 += wdt
pal.save(OUT / "parmak_A_palet.png")

# B: en güçlü SIFT anahtar noktaları (kırık çizgi = yön, daire = ölçek)
gray = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2GRAY)
kps = cv2.SIFT_create().detect(gray, None)
kps = sorted(kps, key=lambda k: -k.response)
canvas = (np.asarray(img.convert("L").convert("RGB")).astype(np.float32) * 0.28).astype(np.uint8).copy()
col = hexrgb(COL["B"])[::-1]
for k in kps[:160]:
    c = (int(k.pt[0]), int(k.pt[1])); r = max(2, int(k.size / 2))
    cv2.circle(canvas, c, r, (126, 230, 196), 1, cv2.LINE_AA)
    a = np.deg2rad(k.angle)
    cv2.line(canvas, c, (int(c[0] + r * np.cos(a)), int(c[1] + r * np.sin(a))), (126, 230, 196), 1, cv2.LINE_AA)
Image.fromarray(canvas).save(OUT / "parmak_B_sift.png")
json.dump({"sift_toplam": len(kps), "A_dolu_kutu": int((fA > 0).sum()), "B_dolu_kelime": int((fB > 0).sum())},
          open(OUT / "parmak_bilgi.json", "w"))

# ---------- karışıklık matrisleri
main = json.loads((ROOT / "results" / "ana_sonuclar.json").read_text(encoding="utf-8"))
short = ["tench", "springer", "cassette", "chain saw", "church", "horn", "garbage", "gas pump", "golf ball", "parachute"]
plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]
for r in "ABC":
    cm = np.array(main[r]["cm"])
    cmap = LinearSegmentedColormap.from_list(r, ["#" + PAPER, "#" + COL[r]])
    fig, ax = plt.subplots(figsize=(4.2, 4.3))
    ax.imshow(cm / 50.0, cmap=cmap, vmin=0, vmax=1)
    for i in range(10):
        for j in range(10):
            v = cm[i, j]
            if v:
                ax.text(j, i, v, ha="center", va="center", fontsize=8.5, fontweight="bold" if i == j else "normal",
                        color="white" if v / 50 > 0.55 else "#" + INK)
    ax.set_xticks(range(10)); ax.set_xticklabels(short, rotation=50, ha="right", fontsize=8.5)
    ax.set_yticks(range(10)); ax.set_yticklabels(short, fontsize=8.5)
    ax.set_xticks(np.arange(-.5, 10, 1), minor=True); ax.set_yticks(np.arange(-.5, 10, 1), minor=True)
    ax.grid(which="minor", color="#" + PAPER, linewidth=1.2); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values():
        sp.set_color("#" + INK); sp.set_linewidth(2)
    fig.patch.set_alpha(0); plt.tight_layout(pad=0.3)
    fig.savefig(OUT / f"cm_{r}.png", dpi=300, transparent=True); plt.close(fig)

# ---------- kapak: üç renk katmanı, "üst üste baskı" (çarpma karışımı) + hafif kayık kontur
S = 1800
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
cent = {"A": (600, 640), "B": (1200, 640), "C": (900, 1150)}
R = 560
out = np.ones((S, S, 3), np.float32)
alpha = np.zeros((S, S), np.float32)
for r, (cx, cy) in cent.items():
    m = np.clip(R - np.hypot(xx - cx, yy - cy), 0, 1)
    rgb = np.array(hexrgb(COL[r]), np.float32) / 255
    out *= 1 - m[..., None] * (1 - rgb)
    alpha = np.maximum(alpha, m)
im = Image.fromarray((np.dstack([out, alpha]) * 255).astype(np.uint8), "RGBA")
d = ImageDraw.Draw(im)
for (cx, cy) in cent.values():
    d.ellipse([cx - R + 14, cy - R + 10, cx + R + 14, cy + R + 10], outline=hexrgb(INK) + (255,), width=7)
im.save(OUT / "hero_ustuste.png")
print("tamam:", sorted(p.name for p in OUT.iterdir()))
