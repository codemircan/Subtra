"""Ayarlar sekmesi duzeni — sadeleştirme sonrası beklenen yapı.

Kural: varsayılan ekranda yalnızca çıktıyı etkileyen kararlar durur;
teknik ayarlar "Gelişmiş" altında katlanmış olur; salt bilgi olan
donanım/motor durumu Ayarlar'dan çıkıp Durum kutusuna taşınır.
"""

import io
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication  # noqa: E402
import PySide6.QtWidgets as QtWidgets  # noqa: E402

QtWidgets.QMessageBox.information = staticmethod(lambda *a, **k: None)
QtWidgets.QMessageBox.warning = staticmethod(lambda *a, **k: None)

app = QApplication(sys.argv[:1])

import gui  # noqa: E402

CHECKS: list[tuple[str, bool, str]] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((label, ok, detail))
    print(f"  {'OK  ' if ok else 'FAIL'} {label}" + (f"  ({detail})" if detail else ""))


print("=" * 66)
print("AYARLAR DUZENI")
print("=" * 66)

window = gui.MainWindow()
page = window.tabs.widget(3)

advanced = getattr(window, "advanced_box", None)


def inside_advanced(widget) -> bool:
    """Widget Gelismis kutusunun icinde mi?"""
    if advanced is None:
        return False
    parent = widget.parent() if widget else None
    while parent is not None:
        if parent is advanced:
            return True
        parent = parent.parent()
    return False


all_groups = page.findChildren(QtWidgets.QGroupBox)
visible_groups = [box.title() for box in all_groups if not inside_advanced(box)]

print(f"\n1) Varsayilan (Gelismis disi) gruplar ({len(visible_groups)}): {visible_groups}")
print(f"   Gelismis icindeki gruplar: "
      f"{[box.title() for box in all_groups if inside_advanced(box)]}")

check("Donanım grubu tamamen kaldirildi",
      "Donanım" not in [box.title() for box in all_groups])
check("varsayilan en fazla 3 grup", len(visible_groups) <= 3, str(visible_groups))
check("Altyazı kalitesi varsayilan", "Altyazı kalitesi" in visible_groups)
check("Terim sözlüğü varsayilan", "Terim sözlüğü (glossary)" in visible_groups)
check("Performans Gelismis icinde",
      any(box.title() == "Performans" and inside_advanced(box) for box in all_groups))
check("FFmpeg Gelismis icinde",
      any(box.title() == "FFmpeg" and inside_advanced(box) for box in all_groups))
check("Model onbellegi Gelismis icinde",
      any(box.title() == "Model önbelleği" and inside_advanced(box) for box in all_groups))

print("\n2) Gelişmiş katmani")
window.show()
window.tabs.setCurrentIndex(3)
app.processEvents()

check("advanced_box var", advanced is not None)
check("gelişmiş kutusu kapali", advanced is not None and not advanced.isVisible())

toggle = getattr(window, "advanced_toggle", None)
check("aç/kapa düğmesi var", toggle is not None)
if toggle is not None:
    check("düğme 'Gelişmiş' diyor", "Gelişmiş" in toggle.text(), toggle.text())

    toggle.setChecked(True)
    app.processEvents()
    check("açılınca görünür", advanced.isVisible())
    check(
        "performans ayarları görünür",
        window.threads_spin.isVisible() and window.workers_spin.isVisible(),
    )
    check("önbellek tablosu görünür", window.cache_table.isVisible())
    toggle.setChecked(False)
    app.processEvents()
    check("kapanınca gizli", not advanced.isVisible())

print("\n3) Durum bilgisi Durum kutusunda")
status_box = getattr(window, "status_box", None)
check("status_box var", status_box is not None)
if status_box is not None:
    def inside(widget) -> bool:
        parent = widget.parent() if widget else None
        while parent is not None:
            if parent is status_box:
                return True
            parent = parent.parent()
        return False

    check("hardware_label Durum kutusunda", inside(window.hardware_label))
    check("engine_label Durum kutusunda", inside(window.engine_label))

print("\n4) Kritik ayarlar hala erisilebilir")
for name in (
    "cps_spin",
    "words_check",
    "preview_check",
    "overwrite_check",
    "cache_check",
    "threads_spin",
    "workers_spin",
    "pipeline_combo",
    "batch_spin",
    "crf_spin",
):
    check(f"{name} var", getattr(window, name, None) is not None)

print("\n5) Sekme sayisi degismedi")
check("4 sekme", window.tabs.count() == 4, str(window.tabs.count()))

window.close()

failed = [label for label, ok, _ in CHECKS if not ok]
print()
if failed:
    print(f"AYARLAR DUZENI TESTI BASARISIZ: {failed}")
    sys.exit(1)
print(f"{len(CHECKS)} kontrol gecti")
print("AYARLAR DUZENI TESTI: GECTI")
