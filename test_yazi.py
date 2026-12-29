"""python3 test_yazi.py — her yazi animasyonunun drawtext zincirini ffmpeg kabul eder, yazi ekrana cikar; program ekrani cizilir."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = Path(tempfile.mkdtemp()); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True)
os.environ["HOME"] = str(T / "ev"); sys.path.insert(0, str(T))
import klipbot as kb, ui
from PySide6.QtGui import QImage, QColor
from PySide6.QtWidgets import QApplication

shutil.copy(kb.yazi_tipi({}), T / "font.ttf")
(T / "y.txt").write_text("İYİ VURUŞ", encoding="utf-8")
for anim in kb.YAZI_ANIM:
    z = kb.yazi_suzgeci(anim, "İYİ VURUŞ", Path("y.txt"), "white", "borderw=4:bordercolor=black", 90, "h*0.66", 0.0, 2.0)
    os.chdir(T)
    ham = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=540x960:r=30:d=1.2", "-vf", z,
                          "-ss", "1", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
    assert max(ham) > 200, (anim, "yazi gorunmuyor")

q = QApplication([])
e = ui.Ekran(kaynak=False); e.resize(270, 480)
kare = QImage(1280, 720, QImage.Format_RGB32); kare.fill(QColor("#2040a0"))
e.kutu, e.yazi = (0.75, 0.7, 0.22, 0.28), "SELAM"
for anim in kb.YAZI_ANIM:
    e.anim, e.gecen = anim, 0.1; e.koy(kare); assert not e.grab().isNull()
# anahtar kare: ifade ffmpeg'de calisir ve Python hesabiyla ayni yone gider
for egri in kb.EGRILER:
    assert kb.anahtar_degeri([[0, 100], [1, 200]], egri, 0) == 100 and kb.anahtar_degeri([[0, 100], [1, 200]], egri, 5) == 200
    f = kb.donusum_suzgeci({"egri": egri, "anahtar": {"olcek": [[0.0, 50], [1.0, 100]], "kx": [[0.0, -20], [1.0, 20]], "don": [[0.0, 0], [1.0, 30]]}}, 540, 960, "0:v", "s")
    def parlak(sn):
        h = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=white:s=540x960:r=30:d=1.5", "-filter_complex", ";".join(f),
                            "-map", "[s]", "-ss", str(sn), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
        return sum(x > 128 for x in h[::97])
    assert parlak(0) < parlak(1.2), egri
temiz = kb.parcalari_dogrula([{"klip": "a", "bas": 0, "son": 3, "anahtar": {"olcek": [[1, 999], ["x", 1]], "opak": [[0, 1]]}, "egri": "yok"}], {"a": {"sure": 9}})[0]
assert temiz["anahtar"] == {"olcek": [[1.0, 250]]} and temiz["egri"] == "yumusak", temiz
print("YAZI TAMAM"); os._exit(0)
