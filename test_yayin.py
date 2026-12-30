"""Gecmis yayin kartlari: bilgiler dogru, oyuna tiklayip onaylayinca is baslar."""
import os, sys, time, shutil
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["TZ"] = "Europe/Istanbul"; time.tzset()
T = "/tmp/build/sinama4"; shutil.rmtree(T, ignore_errors=True); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T); sys.path.insert(0, T)
import app
from PySide6.QtCore import QPoint
app.QPoint = QPoint
from PySide6.QtWidgets import QApplication
q = QApplication([]); q.setStyle("Fusion"); q.setStyleSheet(app.STIL)
w = app.Pencere(); w.show(); w.resize(1280, 900); w.git("kaynak")
t = time.mktime((2026, 12, 26, 22, 4, 0, 0, 0, -1))
kats = [["Euro Truck Simulator 2", 7320], ["League of Legends", 5520], ["Counter-Strike", 4380], ["Just Chatting", 2340]]
ar = {"Just Chatting": [(0, 1560), (11460, 12240)], "Counter-Strike": [(1560, 5940)], "League of Legends": [(5940, 11460)], "Euro Truck Simulator 2": [(12240, 19560)]}
app.kb.DURUM["yayinlar"] = [{"kaynak": "Twitch", "baslik": "Sohbet + Gaming Plus", "sure": 19560, "gorsel": "", "tarih": t, "izlenme": 8049, "araliklar": ar, "kategoriler": kats},
                            {"kaynak": "Kick", "baslik": "Okunamayan", "sure": 300, "gorsel": "", "tarih": None, "izlenme": None, "araliklar": {}, "kategoriler": []}]
w.kaynak_tik(); [q.processEvents() for _ in range(20)]
k = w.yayin_kartlari[0]
assert k.zaman.text() == "26 Ara Cmt  ·  22:04 – 03:30", k.zaman.text()
assert k.dugmeler["Just Chatting"].text() == "Just Chatting\n39 dk  ·  %12  ·  22:04 – 22:30  +1", k.dugmeler["Just Chatting"].text()
assert not w.yayin_kartlari[1].dugmeler
istenen = []; w.baslat = lambda *a, **kw: istenen.append(a)
w.istek_penceresi = lambda: False; k.dugmeler["Counter-Strike"].click(); assert not istenen
w.istek_penceresi = lambda: True; k.dugmeler["Counter-Strike"].click(); assert istenen == [(None, "", None, None, (0, "Counter-Strike"))], istenen
assert w.yigin.currentWidget().horizontalScrollBar().maximum() == 0
w.yayin_kartlari[0].parentWidget().grab().save("/tmp/build/ekran/yayin.png"); # secilen sure: pencere disindaki yayinda durur, Kick klipleri sayfa sayfa okunur
kb = app.kb
simdi = time.time()
okunan = []
kb.yayinlari_oku = lambda g: [(okunan.append(y["n"]), y.update(bilgi={"zaman": simdi - y["n"] * 86400})) for y in g]
liste = [{"n": n, "sure": 3600} for n in range(40)]
assert [y["n"] for y in kb.pencere(liste, simdi - 30 * 86400)] == list(range(31))  # 30 gun once baslayip pencere icinde biten de girer
okunan.clear(); assert len(kb.pencere(liste, simdi - 86400)) == 2 and len(okunan) == 8
import requests, datetime
def sayfa_(n, gun):
    return {"clips": [{"id": f"clip_{n}", "created_at": datetime.datetime.fromtimestamp(simdi - gun * 86400, datetime.timezone.utc).isoformat()}], "nextCursor": "x" if n < 3 else None}
cevaplar = iter([sayfa_(1, 2), sayfa_(2, 20), sayfa_(3, 40)])
class R:
    def __init__(s): s.v = next(cevaplar)
    raise_for_status = lambda s: None
    json = lambda s: s.v
requests.get = lambda *a, **k: R()
assert [u[-6:] for u in kb.kick_klipleri({"kick": "k"}, simdi - 30 * 86400)] == ["clip_1", "clip_2"]
w.git("kurgu"); q.processEvents()
assert w.g_bos.isVisible() and not w.g_form.isEnabled()
w.resize(1920, 1010); q.processEvents()
assert w.g_zaman.mapTo(w, app.QPoint(0, w.g_zaman.height())).y() <= w.height(), "zaman cizgisi ekrana sigmiyor"
print("YAYIN TAMAM"); os._exit(0)
