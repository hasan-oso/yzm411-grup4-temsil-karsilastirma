"""YZM 411 - Grup 4: Elle secilen ozellik mi, ogrenilen temsil mi?

Ortak kutuphane: veri bolme, ortak on isleme, uc temsil (A: HSV histogram,
B: SIFT + gorsel kelime cantasi, C: ResNet-18 avgpool), siniflandirici ve olcum.
Tum rastgelelik SEED ile sabitlenir.
"""
from __future__ import annotations

import json
import os
import platform
import random
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from sklearn.cluster import MiniBatchKMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 42
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "imagenette2-160"
SPLIT_DIR = ROOT / "splits"
CACHE_DIR = ROOT / "cache"
RESULTS_DIR = ROOT / "results"

# WordNet kimligi -> okunur sinif adi (Imagenette README)
CLASSES = {
    "n01440764": "tench",
    "n02102040": "English springer",
    "n02979186": "cassette player",
    "n03000684": "chain saw",
    "n03028079": "church",
    "n03394916": "French horn",
    "n03417042": "garbage truck",
    "n03425413": "gas pump",
    "n03445777": "golf ball",
    "n03888257": "parachute",
}
WNIDS = sorted(CLASSES)
CLASS_NAMES = [CLASSES[w] for w in WNIDS]
C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0, 100.0]


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch

        torch.manual_seed(seed)
    except ImportError:
        pass


def hardware_info() -> dict:
    info = {"platform": platform.platform(), "cpu": platform.processor(),
            "cpu_count": os.cpu_count(), "cv2": cv2.__version__}
    try:
        import sklearn
        import torch
        import torchvision

        info.update(torch=torch.__version__, torchvision=torchvision.__version__,
                    sklearn=sklearn.__version__,
                    gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else "yok")
    except ImportError:
        pass
    return info


# --------------------------------------------------------------------------
# 1. Veri bolme
# --------------------------------------------------------------------------
def make_splits(n_dev: int = 100, n_train: int = 80, n_ctrl: int = 50, seed: int = SEED) -> dict:
    """train/ klasorunden sinif basina n_dev (ilk n_train egitim, kalan dogrulama),
    val/ klasorunden sinif basina n_ctrl kontrol. Dosya adlari sirali listelenip
    seed'li RNG ile karistirilir; boylece sonuc isletim sisteminden bagimsizdir."""
    rng = np.random.default_rng(seed)
    splits = {"dev_train": [], "dev_val": [], "control": []}
    for w in WNIDS:
        tr = sorted(os.listdir(DATA_DIR / "train" / w))
        va = sorted(os.listdir(DATA_DIR / "val" / w))
        tr_sel = [tr[i] for i in rng.permutation(len(tr))[:n_dev]]
        va_sel = [va[i] for i in rng.permutation(len(va))[:n_ctrl]]
        splits["dev_train"] += [f"train/{w}/{f}" for f in tr_sel[:n_train]]
        splits["dev_val"] += [f"train/{w}/{f}" for f in tr_sel[n_train:]]
        splits["control"] += [f"val/{w}/{f}" for f in va_sel]
    return splits


def save_splits(splits: dict) -> None:
    SPLIT_DIR.mkdir(exist_ok=True)
    for k, v in splits.items():
        (SPLIT_DIR / f"{k}.txt").write_text("\n".join(v) + "\n", encoding="utf-8")


def load_splits() -> dict:
    return {k: (SPLIT_DIR / f"{k}.txt").read_text(encoding="utf-8").split()
            for k in ("dev_train", "dev_val", "control")}


def label_of(rel: str) -> int:
    return WNIDS.index(rel.split("/")[1])


# --------------------------------------------------------------------------
# 2. Ortak on isleme ve kosul degisimleri
# --------------------------------------------------------------------------
def load_rgb(rel: str) -> Image.Image:
    return Image.open(DATA_DIR / rel).convert("RGB")


def resize_short(img: Image.Image, short: int = 224) -> Image.Image:
    """Kisa kenari `short` piksele getirir (en-boy orani korunur, bilineer).
    Not: 160 px surumde bu islem buyutmedir."""
    w, h = img.size
    s = short / min(w, h)
    return img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.BILINEAR)


def to_gray(img: Image.Image) -> Image.Image:
    """Kosul (i): gri tonlama; 3 kanala geri cevrilir (R=G=B)."""
    return img.convert("L").convert("RGB")


def center_crop_half(img: Image.Image) -> Image.Image:
    """Kosul (ii): merkezden %50 kirpma = genislik ve yuksekligin yarisi
    (alanin %25'i) korunur. Kirpma orijinal goruntu olceginde yapilir."""
    w, h = img.size
    cw, ch = w // 2, h // 2
    l, t = (w - cw) // 2, (h - ch) // 2
    return img.crop((l, t, l + cw, t + ch))


CONDITIONS = {"temiz": lambda im: im, "gri": to_gray, "kirpma50": center_crop_half}


def prepare(rels, condition: str = "temiz", short: int = 224):
    """Orijinal -> kosul -> ortak on isleme (kisa kenar `short`)."""
    f = CONDITIONS[condition]
    return [resize_short(f(load_rgb(r)), short) for r in rels]


# --------------------------------------------------------------------------
# 3. Temsil A: HSV renk histogrami
# --------------------------------------------------------------------------
def hsv_hist(img: Image.Image, bins: int = 8) -> np.ndarray:
    hsv = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2HSV)  # H:0-179, S,V:0-255
    h = cv2.calcHist([hsv], [0, 1, 2], None, [bins] * 3, [0, 180, 0, 256, 0, 256]).ravel()
    return (h / max(h.sum(), 1e-12)).astype(np.float32)  # L1 normalize


def feats_A(imgs, bins: int = 8) -> np.ndarray:
    return np.stack([hsv_hist(im, bins) for im in imgs])


# --------------------------------------------------------------------------
# 4. Temsil B: SIFT + gorsel kelime cantasi
# --------------------------------------------------------------------------
_SIFT = None


def sift_descriptors(imgs) -> list:
    global _SIFT
    if _SIFT is None:
        _SIFT = cv2.SIFT_create()
    out = []
    for im in imgs:
        g = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2GRAY)
        _, d = _SIFT.detectAndCompute(g, None)
        out.append(d if d is not None else np.zeros((0, 128), np.float32))
    return out


def learn_vocab(descs_train: list, K: int = 200, seed: int = SEED) -> MiniBatchKMeans:
    """Sozluk YALNIZ gelistirme-egitim betimleyicilerinden ogrenilir."""
    X = np.concatenate(descs_train).astype(np.float32)
    km = MiniBatchKMeans(n_clusters=K, random_state=seed, batch_size=4096,
                         n_init=3, max_iter=100)
    km.fit(X)
    return km


def bovw(descs: list, km: MiniBatchKMeans) -> np.ndarray:
    K = km.n_clusters
    H = np.zeros((len(descs), K), np.float32)
    for i, d in enumerate(descs):
        if len(d):
            H[i] = np.bincount(km.predict(d.astype(np.float32)), minlength=K)
            H[i] /= H[i].sum()  # L1 normalize
    return H


# --------------------------------------------------------------------------
# 5. Temsil C: ResNet-18 avgpool (512)
# --------------------------------------------------------------------------
class ResNetFeat:
    def __init__(self, device: str | None = None):
        import torch
        from torchvision.models import ResNet18_Weights, resnet18

        self.torch = torch
        self.weights = ResNet18_Weights.IMAGENET1K_V1
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = resnet18(weights=self.weights).to(self.device)
        self.model.eval()  # BatchNorm/Dropout cikarim modu
        self.body = torch.nn.Sequential(*list(self.model.children())[:-1])  # fc haric
        self.transform = self.weights.transforms()  # resize 256, center crop 224, ImageNet mean/std

    def make_transform(self, short: int = 224):
        """D3 icin: agirligin donusumu olcekli. short=224 -> resize 256 / crop 224 (varsayilan)."""
        from torchvision.transforms._presets import ImageClassification

        return ImageClassification(crop_size=short, resize_size=round(short * 256 / 224))

    def __call__(self, imgs, transform=None, batch: int = 64, timing: bool = False):
        torch = self.torch
        tf = transform or self.transform
        out, t_total = [], 0.0
        assert not self.model.training
        with torch.inference_mode():
            for i in range(0, len(imgs), batch):
                t0 = time.perf_counter()
                x = torch.stack([tf(im) for im in imgs[i:i + batch]]).to(self.device)
                f = self.body(x).flatten(1)
                if self.device == "cuda":
                    torch.cuda.synchronize()
                t_total += time.perf_counter() - t0
                out.append(f.cpu().numpy())
        F = np.concatenate(out)
        return (F, t_total / len(imgs)) if timing else F


# --------------------------------------------------------------------------
# 6. Siniflandirici ve olcum
# --------------------------------------------------------------------------
def logreg(C: float):
    return make_pipeline(StandardScaler(),
                         LogisticRegression(C=C, max_iter=5000, random_state=SEED))


def make_clf(name: str, C: float = 1.0):
    if name == "logreg":
        return logreg(C)
    if name == "knn5":
        return make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))
    if name == "rf":
        return RandomForestClassifier(n_estimators=500, random_state=SEED, n_jobs=-1)
    raise ValueError(name)


def select_C(Xtr, ytr, Xva, yva, grid=C_GRID):
    """C yalniz gelistirme-dogrulama kumesinde secilir (esitlikte kucuk C)."""
    scores = {}
    for C in grid:
        scores[C] = accuracy_score(yva, logreg(C).fit(Xtr, ytr).predict(Xva))
    best = max(grid, key=lambda c: (scores[c], -c))
    return best, scores


def metrics(y, p) -> dict:
    return {"acc": float(accuracy_score(y, p)),
            "macro_f1": float(f1_score(y, p, average="macro")),
            "per_class_f1": f1_score(y, p, average=None).round(4).tolist(),
            "cm": confusion_matrix(y, p, labels=list(range(10))).tolist()}


def save_json(obj, name: str) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


class Timer:
    def __enter__(self):
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *a):
        self.s = time.perf_counter() - self.t0
