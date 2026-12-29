"""python3 test_tasarim.py — temalar, kamera kutusu, yazi zamanlamasi, rehber."""
import os, shutil, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True)
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import app, ui
from pathlib import Path
from PySide6.QtWidgets import QApplication
q = QApplication([]); q.setStyleSheet(ui.STIL)
assert "@" not in ui.STIL and "#10121c" not in ui.STIL
assert all(len(v.split()) == 12 for v in ui.TEMALAR.values())
assert app.kamera_orani(960, 540, 720, 405, 960, 540) == "0.750,0.750,0.250,0.250"
assert app.kamera_orani(10, 10, 12, 12, 960, 540) is None
assert len(app.KURAL_SABLONU) < 4000
(Path(T) / "editler").mkdir(exist_ok=True); app.kb.VIDEOLAR.mkdir(parents=True, exist_ok=True)
w = app.Pencere(); w.resize(1360, 860); w.show(); w.git("kurgu")
w.parcalar = [{"klip": "a.mp4", "bas": 0, "son": 5, "vurus": "sade", "yazi": "Selam", "puan": 8}]; w.parca_sec(0)
w.g_alan["yazi_bas"].setValue(1.2); w.g_alan["yazi_sure"].setValue(2.0)
assert (w.parcalar[0]["yazi_bas"], w.parcalar[0]["yazi_sure"]) == (1.2, 2.0)
w.yazilari_kaydir(-0.1); assert w.parcalar[0]["yazi_bas"] == 1.1
w.geri_al(); assert w.parcalar[0]["yazi_bas"] == 1.2
for d in w.g_alan.values(): pass
w.ornekci.iste("vurus", "sarsinti", once=True)
import time
k = w.g_kutular["vurus", "sarsinti"]; son = time.time() + 60
while k.serit.isNull() and time.time() < son: q.processEvents(); time.sleep(.1)
hata = []; sys.excepthook = lambda *a: hata.append(a[1])  # cizim hatalari burada gorunur
w.git("kurgu"); w.grab(); k.grab(); w.g_buyuk.grab(); assert not hata, hata
for ad, _ in app.SAYFALAR:
    w.git(ad); w.rehber(); q.processEvents(); w.rehber_penceresi.close()
    if os.path.isdir("/tmp/build/ekran"):
        w.grab().save(f"/tmp/build/ekran/{os.environ.get('EK', '')}{ad}.png")
print("TASARIM TAMAM"); os._exit(0)
