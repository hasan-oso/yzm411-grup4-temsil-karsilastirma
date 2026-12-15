"""Gelistirme/kontrol bolmesini olusturur ve kimlik listelerini splits/ altina yazar.
seed = 42. Sinif basina: 100 gelistirme (80 egitim + 20 dogrulama, train/ klasoru),
50 kontrol (val/ klasoru)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
import g4  # noqa: E402

s = g4.make_splits()
g4.save_splits(s)
print({k: len(v) for k, v in s.items()})
