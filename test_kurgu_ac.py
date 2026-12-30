"""python3 test_kurgu_ac.py — Kurgu, islenen yeni edidi bitmis eski edit yerine acar (ekransiz)."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = Path(tempfile.mkdtemp()); shutil.copytree(str(Path(__file__).resolve().parent), T, dirs_exist_ok=True); os.environ["HOME"] = str(T / "ev")
sys.path.insert(0, str(T))
(T / "ayarlar.json").write_text(json.dumps({"tema": "Kehribar"}))
import app
from PySide6.QtWidgets import QApplication
kb = app.kb
q = QApplication([]); q.setStyle("Fusion"); q.setStyleSheet(app.STIL)
K = T / "editler" / "klipler"; K.mkdir(parents=True, exist_ok=True); kb.VIDEOLAR.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=12", "-f", "lavfi", "-i", "sine=d=12",
                "-c:v", "libx264", "-preset", "ultrafast", "-shortest", K / "a.mp4"], check=True)
havuz = {"a.mp4": {"sure": 12.0, "tepe": 6.0, "baslik": "x", "tur": "komik"}}
p = {"klip": "a.mp4", "bas": 1.0, "son": 10.0, "tur": "komik", "vurus": "sade", "ses": 100, "tepki": False}
(T / "editler" / "eski.json").write_text(json.dumps({"parcalar": [p], "havuz": havuz, "zamanlar": [[0, 9]]}))
shutil.copy(K / "a.mp4", kb.VIDEOLAR / "eski.mp4")  # bitmis
(T / "editler" / "yeni.json").write_text(json.dumps({"parcalar": [p], "havuz": havuz, "kalip": 0}))  # taslak
w = app.Pencere(); w.show()
w.kurgu_ac("eski")
kb.DURUM.update(aktif=True, kurgulanan="yeni", parca=None)
w.y_kurgu()
assert w.kurgu_adi == "yeni", w.kurgu_adi
kb.DURUM.update(aktif=True, kurgulanan=None)  # is kurguya gelmedi: eski edit acik kalmaz
w.y_kurgu()
assert w.kurgu_adi is None and not w.parcalar, w.kurgu_adi
kb.DURUM.update(aktif=False, kurgulanan=None)
w.y_kurgu()
assert w.kurgu_adi == "yeni" or w.kurgu_adi == "eski", w.kurgu_adi  # bosta: serbest
print("YENI TAMAM")
os._exit(0)
