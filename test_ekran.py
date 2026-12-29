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
for boy in (1010, 660):  # buyuk pencereden kucuge donulebilmeli
    w.resize(1280, boy); q.processEvents()
    assert w.height() == boy, (boy, w.height())
assert w.navlar["kurulum"].mapTo(w, __import__("PySide6").QtCore.QPoint(0, w.navlar["kurulum"].height())).y() <= w.height()
assert app.edit_bilgisi(app.editler()[0]) == (8.0, 3.0, 1)

w.git("kurgu"); w.kurgu_ac("e")
g = w.g_doseme["vurus"]
d = next(g.itemAt(i).widget() for i in range(g.count()) if g.itemAt(i).widget().veri != "sade")
d.click()
assert w.parcalar[w.secili]["vurus"] == d.veri

# ornekler: uzerine gelince buyuk onizleme oynar, ses kutusu secilince parcaya yazilir
import time
from PySide6.QtCore import QEvent
g = w.g_doseme["vurus"]
d = w.g_kutular["vurus", "sarsinti"]
son = time.time() + 120
while d.serit.isNull() and time.time() < son:
    w.ornekci.iste("vurus", "sarsinti", once=True); q.processEvents(); time.sleep(.1)
assert not d.serit.isNull() and d.serit.width() >= 2 * kb.ORNEK_EN
q.sendEvent(d, QEvent(QEvent.Enter))
assert w.g_ekran.currentIndex() == 1
q.sendEvent(d, QEvent(QEvent.Leave))
assert w.g_ekran.currentIndex() == 0
w.g_kutular["vses", "darbe"].click()
assert w.parcalar[w.secili]["vses"] == "darbe"
assert kb.parcalari_dogrula([{"klip": "a", "bas": 0, "son": 3, "vses": "darbe"}], {"a": {"sure": 9}})[0]["vses"] == "darbe"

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
# elle model secimi: kaydedilir, indirme de onu kullanir
w.git("zeka")
w.z_kartlar["hafif"].click()
assert kb.ayarlar()["seviye"] == "hafif" and w.kademe() == app.yz.HAFIF
w.sor = lambda *_: False
w.z_kartlar["guclu"].click()
assert kb.ayarlar()["seviye"] == "hafif" and w.z_kartlar["hafif"].isChecked(), "onaysiz buyuk model secildi"
yz = app.yz
(Path(T) / "yz" / "llama").mkdir(parents=True); (Path(T) / "yz" / "llama" / "llama-server.exe").write_bytes(b"")
yz.indir = lambda *a: None
yz.SEVIYE = "hafif"
assert yz.kur(Path(T) / "yz", lambda *a: None)[3] == yz.HAFIF
print("EKRAN TAMAM")
os._exit(0)
