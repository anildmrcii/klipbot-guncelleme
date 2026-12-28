"""Yeni ekranlar: kart secimi dogru klipleri isler, doseme tiklamasi parcaya yazilir, oynatma ve gonderme."""
import os, shutil, sys, tempfile, json
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True)
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import app
from pathlib import Path
from PySide6.QtWidgets import QApplication
kb = app.kb
q = QApplication([])

# secilen kartlar -> klipbot yalniz o klipleri indirir (birden cok oyundan)
u = lambda n: f"https://www.twitch.tv/{kb.ayarlar()['twitch']}/clip/Klip{n}"
kb.TARAMA["oyunlar"] = {"A": {"linkler": [u(1), u(2), u(3)], "dosyalar": []}, "B": {"linkler": [u(4)], "dosyalar": [("d1", "x", "y", "z")]}}
istenen = []
kb.indir = lambda linkler, dosyalar, *a: istenen.append((linkler, dosyalar)) or []
kb.calis(secili={"A": {0, 2}, "B": {1}})
assert istenen == [([u(1), u(3)], [("d1", "x", "y", "z")])], istenen

kb.VIDEOLAR.mkdir(parents=True, exist_ok=True); (Path(T) / "editler").mkdir(exist_ok=True)
(kb.VIDEOLAR / "e.mp4").write_bytes(b"0")
(Path(T) / "editler" / "e.json").write_text(json.dumps({"parcalar": [{"klip": "a.mp4", "bas": 0, "son": 3, "vurus": "sade", "yazi": "", "puan": 8}]}))
w = app.Pencere(); w.show()
assert app.edit_bilgisi(app.editler()[0]) == (8.0, 3.0, 1)

w.git("kurgu")
g = w.g_doseme["vurus"]
d = next(g.itemAt(i).widget() for i in range(g.count()) if g.itemAt(i).widget().veri != "sade")
d.click()
assert w.parcalar[w.secili]["vurus"] == d.veri

w.git("editler")
assert len(w.edit_kartlari) == 1
w.edit_sec("e"); q.processEvents(); w.birak()
gonderilen = []
w.ayar_yaz(discord_token="deneme", hedef_kanal="123")
w.sor = lambda *_: False
kb.discorda_gonder = lambda *a: gonderilen.append(a) or True
w.ucunu_gonder()
assert not gonderilen, "onaysiz gonderdi"
w.sor = lambda *_: True
w.isci = lambda f, son: son(f(), None)
w.ucunu_gonder()
assert len(gonderilen) == 1
w.edit_sil(kb.VIDEOLAR / "e.mp4")
assert not w.edit_kartlari and not (kb.VIDEOLAR / "e.mp4").exists()
print("EKRAN TAMAM")
os._exit(0)
