"""Zaman cizgisi: bol, kirp, surukle, sirala, geri al; kaydedilen konumlar videoya islenir."""
import json, os, shutil, subprocess, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True)
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import app
from pathlib import Path
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
kb = app.kb
q = QApplication([]); q.setStyle("Fusion"); q.setStyleSheet(app.STIL)
klipler = Path(T) / "editler" / "klipler"; klipler.mkdir(parents=True, exist_ok=True)
for n in ("a", "b"):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=12", "-f", "lavfi", "-i", "sine=d=12",
                    "-c:v", "libx264", "-preset", "ultrafast", "-shortest", klipler / f"{n}.mp4"], check=True)
havuz = {f"{n}.mp4": {"sure": 12.0, "tepe": 6.0, "baslik": n, "tur": "komik"} for n in "ab"}
p = lambda n, **k: {"klip": n + ".mp4", "bas": 2.0, "son": 8.0, "tur": "komik", "vurus": "sarsinti", "yazi": "OHA", "ses": 100, "tepki": False, "vses": "darbe", **k}
(Path(T) / "editler" / "e.json").write_text(json.dumps({"parcalar": [p("a"), p("b")], "havuz": havuz}))
w = app.Pencere(); w.resize(1360, 860); w.show(); w.git("kurgu"); q.processEvents()
z = w.g_zaman
son = time.time() + 60
while len(z.resimler) < 4 and time.time() < son:
    q.processEvents(); time.sleep(0.05)
assert len(z.resimler) == 4, list(z.resimler)
assert z.toplam() == 12 and z.parca_at(7)[0] == 1

def surukle(x0, y0, x1):
    QTest.mousePress(z, Qt.LeftButton, pos=QPoint(int(x0), int(y0)))
    for x in (x0 + (x1 - x0) / 2, x1):
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtCore import QPointF, QEvent
        q.sendEvent(z, QMouseEvent(QEvent.MouseMove, QPointF(x, y0), z.mapToGlobal(QPointF(x, y0)), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
    QTest.mouseRelease(z, Qt.LeftButton, pos=QPoint(int(x1), int(y0)))
    q.processEvents()

yv = z.y("video")[0] + 30
# sag kenardan kirp: 1 saniye kisalt, geri al
surukle(z.video_kutusu(0).right() - 2, yv, z.video_kutusu(0).right() - 2 - z.px)
assert abs(w.parcalar[0]["son"] - 7.0) < 0.15, w.parcalar[0]
w.geri_al(); assert w.parcalar[0]["son"] == 8.0
w.ileri_al(); assert w.parcalar[0]["son"] < 7.2
w.geri_al()
# klip sinirinin disina uzatilamaz
surukle(z.video_kutusu(1).right() - 2, yv, z.video_kutusu(1).right() + 20 * z.px)
assert w.parcalar[1]["son"] == 12.0
w.geri_al()
# efekt blogunu saga surukle
k = z.blok_kutusu(0, *[b for b in z.bloklar(0) if b[0] == "efekt"][0])
once = z.an(w.parcalar[0])
surukle(k.center().x(), k.center().y(), k.center().x() + z.px)
assert abs(w.parcalar[0]["an"] - once - 1.0) < 0.15, (once, w.parcalar[0].get("an"))
# yaziyi sagdan kisalt
k = z.blok_kutusu(0, *[b for b in z.bloklar(0) if b[0] == "yazi"][0])
surukle(k.right() - 2, k.center().y(), k.left() + 2 * z.px)
assert 1.5 < w.parcalar[0]["yazi_sure"] < 2.5, w.parcalar[0]
# surukleyip sirayi degistir
surukle(z.video_kutusu(0).center().x(), yv, z.video_kutusu(1).center().x())
assert [x["klip"] for x in w.parcalar] == ["b.mp4", "a.mp4"]
w.geri_al()
# bol
z.git(3.0); w.parca_sec(0); w.parca_bol()
assert len(w.parcalar) == 3 and w.parcalar[0]["son"] == w.parcalar[1]["bas"] == 5.0, w.parcalar[:2]
assert sum(x["vurus"] == "sarsinti" for x in w.parcalar[:2]) == 1 and sum(x["yazi"] == "OHA" for x in w.parcalar[:2]) == 1
assert abs(z.toplam() - 12) < 0.05
w.parca_cogalt(); assert len(w.parcalar) == 4
w.parca_sil(); assert len(w.parcalar) == 3
# yaz -> tek geri al adimi
adim = len(w.g_gecmis)
for x in ("H", "HA", "HAY"):
    w.parca_yaz("yazi", x)
assert len(w.g_gecmis) == adim + 1
# oynatma cizgisi
z.git(7.0); assert w.g_saat.text().startswith("00:07.0") and w.g_calan == z.parca_at(7.0)[0]
z.yakinlastir(80); assert z.minimumWidth() > 900
z.yakinlastir(30)
# gecis isareti Gecis sekmesini acar
z.yakinlastir(60)
QTest.mouseClick(z, Qt.LeftButton, pos=QPoint(int(z.x(z.baslangic(1)) - 1), z.y("video")[0] + z.y("video")[1] // 2))
assert w.g_sekme.yigin.currentIndex() == 2 and w.secili == 1, (w.g_sekme.yigin.currentIndex(), w.secili)
w.g_sekme.setCurrentIndex(0)
# klavye: cizgi odaktayken Ctrl+Z
w.activateWindow(); z.setFocus(); q.processEvents(); n = len(w.parcalar)
w.parca_cogalt(); QTest.keyClick(z, Qt.Key_Z, Qt.ControlModifier); q.processEvents()
assert len(w.parcalar) == n, "Ctrl+Z calismadi"
# proje acilinca cizgiye sigar; kaynak klip oynaticiya yuklenir
w.kurgu_ac("e"); q.processEvents()
bos_yer = w.g_kaydirma.viewport().width() - app.Zaman.SOL - 44  # denetci sagda tam boy: cizgi alani daha dar
assert z.minimumWidth() <= w.g_kaydirma.viewport().width() and z.toplam() * z.px > 0.8 * bos_yer > 500, (z.toplam() * z.px, bos_yer)
assert w.g_oynat.oynat.source().toLocalFile().endswith("a.mp4")
w.parcalar[1]["yazi_sure"] = 2.0; w.parcalar[1]["an"] = 3.0
w.parcalar[0].update(olcek=130, kx=10, don=8, opak=90, doygunluk=40, sicaklik=20)
# oynatma: cizgi ilerler ve sonraki parcaya gecer
z.git(5.0); w.cizgi_oynat()
son = time.time() + 20
while z.konum < 6.8 and time.time() < son:
    q.processEvents(); time.sleep(0.02)
assert z.konum >= 6.8 and w.g_calan == 1, (z.konum, w.g_calan, w.g_oynat.oynat.errorString())
w.cizgi_oynat()
# zaman cizgisi ekranda
assert w.g_kaydirma.mapTo(w, QPoint(0, w.g_kaydirma.height())).y() <= w.height(), "cizgi sigmiyor"
w.grab().save("/tmp/build/ekran/cizgi.png")
# kaydet + uret: elle konumlar korunuyor ve ffmpeg kabul ediyor
ad = w.kurgu_kaydet(sessiz=True)
yeni = kb.proje_oku(ad)["parcalar"]
assert any("an" in x for x in yeni) and any("yazi_sure" in x for x in yeni), yeni
assert any(x.get("olcek") == 130 and x.get("doygunluk") == 40 for x in yeni), yeni
(Path(T) / "is").mkdir()
kb.render(ad, {**kb.ayarlar(), "muzik": False}, Path(T) / "is")
assert (kb.VIDEOLAR / f"{ad}.mp4").stat().st_size > 100000
g = Path(T) / "gunluk.txt"
assert not g.exists() or "bu klip atlandi" not in g.read_text(errors="replace")
# kaldirilan emoji efektleri: eski edit acilir, listede ve videoda yoktur
assert not any(n == "emoji" or n.startswith("e_") for n in (*kb.VURUS_ADLARI, *kb.EFEKTLER))
(Path(T) / "editler" / "eski.json").write_text(json.dumps({"parcalar": [p("a", vurus="emoji+e_ates"), p("b", vurus="emoji+sarsinti")], "havuz": havuz}))
assert [x["vurus"] for x in kb.proje_oku("eski")["parcalar"]] == ["sade", "sarsinti"]
kb.render("eski", {**kb.ayarlar(), "muzik": False}, Path(T) / "is")
assert (kb.VIDEOLAR / "eski.mp4").stat().st_size > 100000
# gizlenen/susturulan katmanlarla da video uretilir, yazilar projede durur
w.kurgu_ac(ad)
for k in ("yazi", "yuz", "ses", "muzik", "fx"):
    w.katman_degis(k, "kapali")
ad2 = w.kurgu_kaydet(sessiz=True)
kb.render(ad2, kb.ayarlar(), Path(T) / "is")
assert (kb.VIDEOLAR / f"{ad2}.mp4").stat().st_size > 50000
assert set(kb.proje_oku(ad2)["kapali"]) == {"yazi", "yuz", "ses", "muzik", "fx"} and any(x["yazi"] for x in kb.proje_oku(ad2)["parcalar"])
# cesit dugmeleri
for n in ("1-en-iyiler", "2-komik"):
    shutil.copy(Path(T) / "editler" / "e.json", Path(T) / "editler" / f"g_Oyun_{n}.json")
w.kurgu_ac("g_Oyun_1-en-iyiler")
assert [d.text() for d in w.g_surumler if not d.isHidden()] == ["En iyiler", "Komik"]
w.g_surumler[1].click(); assert w.kurgu_adi == "g_Oyun_2-komik"
z = kb.proje_oku(ad2)["zamanlar"]
assert len(z) == len(kb.proje_oku(ad2)["parcalar"]) and z[0][0] == 0 and all(x and x[1] > 0 for x in z) and z == sorted(z), z
print("CIZGI TAMAM")
os._exit(0)
