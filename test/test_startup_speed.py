"""Acilis hizi testi — agir moduller pencere gorunmeden yuklenmemeli.

Olculen sorun (v2.9.0): `main._check_dependencies()` pencere acilmadan once
faster_whisper (2.79 s) ve requests (0.67 s) modullerini fiilen `import`
ediyordu -> kullanici ~4.5 s bos ekran goruyordu.

Dogru davranis: varlik kontrolu `importlib.util.find_spec()` ile yapilir;
bu modulu CALISTIRMAZ (olculdu: 5 ms, import 1.8 s).

Test model/FFmpeg/ag gerektirmez; yalniz sys.modules'a bakar.
"""

import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

CHECKS: list[tuple[str, bool, str]] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((label, ok, detail))
    print(f"  {'OK  ' if ok else 'FAIL'} {label}" + (f"  ({detail})" if detail else ""))


print("=" * 66)
print("ACILIS HIZI")
print("=" * 66)

# --- 1) Agir moduller baslangicta yuklu olmamali ---------------------------
HEAVY = ("faster_whisper", "ctranslate2", "tokenizers")
already = [name for name in HEAVY if name in sys.modules]
print(f"\n1) Baslangicta yuklu agir moduller: {already or 'yok'}")

import main  # noqa: E402

for name in HEAVY:
    sys.modules.pop(name, None)
sys.modules.pop("requests", None)

print("\n2) _check_dependencies() agir modul import etmemeli")
started = time.perf_counter()
missing = main._check_dependencies()
elapsed = time.perf_counter() - started

loaded = [name for name in HEAVY + ("requests",) if name in sys.modules]
check("agir modul import edilmedi", not loaded, str(loaded))
check("eksik paket yok", missing == [], str(missing))
check("hizli (< 0.5 s)", elapsed < 0.5, f"{elapsed * 1000:.0f} ms")

print("\n3) Eksik paket hala dogru raporlanir")
import importlib.util as _importlib_util  # noqa: E402

original_find = _importlib_util.find_spec


def fake_find(name, *args, **kwargs):
    if name == "faster_whisper":
        return None
    return original_find(name, *args, **kwargs)


_importlib_util.find_spec = fake_find
try:
    missing = main._check_dependencies()
finally:
    _importlib_util.find_spec = original_find

check("eksik paket bulundu", missing == ["faster-whisper"], str(missing))

print("\n4) Bozuk kurulum: find_spec patlarsa da eksik sayilir")


def exploding_find(name, *args, **kwargs):
    if name == "tokenizers":
        raise ImportError("bozuk kurulum")
    return original_find(name, *args, **kwargs)


_importlib_util.find_spec = exploding_find
try:
    missing = main._check_dependencies()
finally:
    _importlib_util.find_spec = original_find

check("bozuk paket eksik sayildi", missing == ["tokenizers"], str(missing))

print("\n5) _verify_imports gercek import yapar (gec import)")
_verify = getattr(main, "_verify_imports", None)
check("_verify_imports tanimli", _verify is not None)
if _verify is not None:
    broken = _verify()
    check("gercek import basarili", broken == [], str(broken))

print("\n6) PySide6 listede kaliyor (pencere icin zorunlu)")
import importlib.util as _u  # noqa: E402

check("PySide6 bulunabiliyor", _u.find_spec("PySide6") is not None)
check("eksik listesinde PySide6 yok", "PySide6" not in main._check_dependencies())

failed = [label for label, ok, _ in CHECKS if not ok]
print()
if failed:
    print(f"ACILIS HIZI TESTI BASARISIZ: {failed}")
    sys.exit(1)
print(f"{len(CHECKS)} kontrol gecti")
print("ACILIS HIZI TESTI: GECTI")
