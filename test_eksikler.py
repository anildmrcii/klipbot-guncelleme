"""Kullanim eksikleri: bildirim, bos ekranlar, kisayol listesi, sorunlar, ayar otomatik kaydi, sablonlar, sihirbaz,
kurgu otomatik kaydi ve kurtarma, tam ekran, panel gizleme, Editler suzgeci, Discord kaydi, olusturma sirasi,
yukleme metni, guncelleme yedegi ve geri donus, dar pencere."""
import json, os, shutil, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = tempfile.mkdtemp()
shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git", "ayarlar.json"))
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import app, ui, guncelle
from pathlib import Path
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QInputDialog
kb = app.kb
q = QApplication([]); q.setStyle("Fusion"); q.setStyleSheet(app.STIL)
QMessageBox.question = lambda *a: QMessageBox.Yes
QDialog.exec = lambda *a: 0
(Path(T) / "editler").mkdir(exist_ok=True); kb.VIDEOLAR.mkdir(parents=True, exist_ok=True)
adim = lambda n=6: [q.processEvents() for _ in range(n)]

# --- guncelleme: yedek, geri donus ---
h = Path(tempfile.mkdtemp())
for ad in guncelle.DOSYALAR:
    (h / ad).write_text(f"X = 'eski {ad}'\n")
assert guncelle.uygula({"app.py": b"X = 'yeni'\n"}, h) == ["app.py"]
assert (h / "app.py").read_text() == "X = 'yeni'\n" and len(guncelle.yedekler(h)) == 1
assert guncelle.uygula({"app.py": b"X = 'yeni'\n"}, h) == [] and len(guncelle.yedekler(h)) == 1  # degisiklik yoksa yedek yok
assert guncelle.geri_don(h) and (h / "app.py").read_text() == "X = 'eski app.py'\n" and not guncelle.yedekler(h)
assert guncelle.geri_don(h) is None

# --- motor: yukleme metni, gonderilenler, sira hata verince durmaz ---
proje = {"oyun": "Counter-Strike 2", "parcalar": [{"klip": "a.mp4", "bas": 0, "son": 5}],
         "havuz": {"a.mp4": {"baslik": "1v4 clutch", "kanca": "bu nasıl vuruş"}}}
kb.proje_yaz("e1", proje)
metin = kb.yukleme_metni("e1", {**kb.ayarlar(), "kanal_adi": "WP Ragnar"})
assert "bu nasıl vuruş" in metin and "#counterstrike2" in metin and "#wpragnar" in metin and "Oyun: Counter-Strike 2" in metin, metin
assert kb.gonderilenler() == {}
sira = []
gercek = kb.render
kb.render = lambda ad, a, k: (sira.append(ad), 1 / 0 if ad == "bozuk" else 12.0)[1]
kb.DURUM["iptal"] = False
kb.olustur("e1", {"sira": ["bozuk", "e2"], "metin": True})
assert sira == ["e1", "bozuk", "e2"], sira
assert [x["durum"] for x in kb.DURUM["kuyruk"]] == ["hazir", "hata", "hazir"] and "ZeroDivisionError" in kb.DURUM["kuyruk"][1]["hata"]
assert "HATA: bozuk" in kb.DURUM["sonuc"] and (kb.VIDEOLAR / "e1.txt").exists()
sira.clear()
kb.DURUM["kuyruk"] = None
orj = kb.DURUM.copy()
import threading
def cikar():  # bekleyen "cikarildi" yapilinca atlanir
    while not kb.DURUM.get("kuyruk"):
        time.sleep(0.01)
    kb.DURUM["kuyruk"][2]["durum"] = "cikarildi"
kb.render = lambda ad, a, k: (sira.append(ad), time.sleep(0.2), 12.0)[2]
t = threading.Thread(target=cikar); t.start()
kb.olustur("e1", {"sira": ["e2", "e3"]}); t.join()
assert sira == ["e1", "e2"], sira
kb.render = gercek

# --- arayuz ---
w = app.Pencere(); w.resize(1440, 900); w.show(); adim(10)
uyarilar = []
w.uyar = uyarilar.append
# bildirim: sonuc degisince cikar, kapaninca silinir
w.tik()  # acilistaki eski sonuc bildirim olmaz
assert not [x for x in w.findChildren(ui.Bildirim) if x.isVisible()]
kb.DURUM["sonuc"] = "Video hazır: deneme"
w.tik(); adim()
b = [x for x in w.findChildren(ui.Bildirim) if x.isVisible()]
assert b and b[-1].x() > w.width() - 500, [x.geometry() for x in b]
b[-1].kapat(); adim()
# bos ekranlar
kb.DURUM.update(bulunan=[], aktif=False)
w.git("analiz"); w.tik(); adim()
assert w.a_bos.isVisible() and not w.a_icerik.isVisible()
w.git("gecmis"); adim()
assert w.h_bos.isVisible() and not w.h_icerik.isVisible()
(Path(T) / "son_klipler.json").write_text(json.dumps([{"baslik": "a", "oyun": "CS2", "puan": 8, "secildi": True, "neden": "iyi"},
                                                      {"baslik": "b", "oyun": "LoL", "puan": 4, "secildi": False, "neden": "sakin"}]))
w.y_gecmis()
assert not w.h_bos.isVisible() and w.h_tablo.rowCount() == 2 and w.h_kartlar[2].sayi.text() == "6,0"
w.h_suz.setCurrentIndex(1); w.y_gecmis(); assert w.h_tablo.rowCount() == 1
w.h_suz.setCurrentIndex(0); w.h_ara.setText("sakin"); assert w.h_tablo.rowCount() == 1
# kisayol listesi ve sorunlar
ad_tus = {(y, t) for y, t, _ in w.kisayollar}
assert {("Genel", "F1"), ("Kurgu", "S"), ("Kurgu", "Delete"), ("Kurgu", "F"), ("Genel", "Ctrl+[")} <= ad_tus, ad_tus
w.kisayol_penceresi()
(Path(T) / "klipbot.log").write_text("10:00:00 basladi\n10:00:01 Discord'a gonderilemedi: 413\n10:00:02 klip atlandi: bozuk\n")
assert len(w.sorunlar()) == 2
w.imza["sorun_zaman"] = 0; w.imza["sorun_gorulen"] = 0; w.tik()
assert not w.sorun_tusu.isHidden() and "2" in w.sorun_tusu.text()
w.sorunlar_penceresi(); w.imza["sorun_zaman"] = 0; w.tik(); assert w.sorun_tusu.isHidden()
# ayarlar: kendiliginden kayit, hatali deger pencere acmaz, tema bildirimi
w.git("ayarlar"); adim()
w.ay["saat"].setValue(48); w.ay_zaman.timeout.emit()
assert kb.ayarlar()["saat"] == 48 and "Kaydedildi" in w.ay_durum.text()
n = len(uyarilar)
w.ay["twitch"].setText("bo zuk!"); w.ay_zaman.timeout.emit()
assert len(uyarilar) == n and "⚠" in w.ay_durum.text() and kb.ayarlar()["twitch"] != "bo zuk!"
w.ay["twitch"].setText("yenikanal"); w.ay_zaman.timeout.emit()
assert kb.ayarlar()["twitch"] == "yenikanal"
w.ay_zaman.stop(); w.y_ayarlar(); assert not w.ay_zaman.isActive()  # forma yazmak yeniden kaydetmez
# sablonlar
QInputDialog.getText = lambda *a, **k: ("İkinci kanal", True)
w.sablon_sakla()
assert "İkinci kanal" in kb.ayarlar()["sablonlar"] and "discord_token" not in kb.ayarlar()["sablonlar"]["İkinci kanal"]
w.ay["twitch"].setText("baskasi"); w.ay_zaman.timeout.emit(); assert kb.ayarlar()["twitch"] == "baskasi"
w.ay_sablon.setCurrentText("İkinci kanal"); w.sablon_uygula()
assert kb.ayarlar()["twitch"] == "yenikanal" and w.ay["twitch"].text() == "yenikanal"
w.sablon_sil(); assert not kb.ayarlar()["sablonlar"] and not w.ay_sablon.isEnabled()
# sihirbaz: model ve Discord alanlari kaydedilir
w.asistan(); d = w._asistan
ileri = [b for b in d.findChildren(app.QPushButton) if b.text().startswith("İleri")][0]
kutular = d.findChildren(app.QLineEdit)
anahtar = next(k for k in kutular if k.echoMode() == app.QLineEdit.Password)
tw = next(k for k in kutular if k.text() == "yenikanal"); kk = next(k for k in kutular if k.text() == "wpragnar")
hedef = next(k for k in kutular if k not in (anahtar, tw, kk))
tw.setText("tw_kanal"); kk.setText(""); anahtar.setText("abc.def.ghi"); hedef.setText("12345")
d.findChildren(app.QComboBox)[0].setCurrentIndex(1)
for _ in range(10):
    if d.isVisible():
        ileri.click()
a = kb.ayarlar()
assert a["asistan_goruldu"] and a["discord_token"] == "abc.def.ghi" and a["hedef_kanal"] == "12345" and a["seviye"] == "hafif" and a["twitch"] == "tw_kanal" and a["kick"] == "wpragnar", a
# kurgu: otomatik kayit, kurtarma, kaydedince silinir
kb.proje_yaz("k1", {"parcalar": [{"klip": "a.mp4", "bas": 0, "son": 5}, {"klip": "a.mp4", "bas": 5, "son": 9}],
                    "havuz": {"a.mp4": {"sure": 10.0, "baslik": "a"}}})
w.git("kurgu"); w.kurgu_ac("k1"); adim()
assert w.g_kurtar.isHidden()
w.otokayit_yaz(); assert not w.otokayit_yolu("k1").exists()  # degisiklik yokken yazmaz
w.gecmise_yaz(); w.parcalar.pop(); w.otokayit_yaz()
assert json.loads(w.otokayit_yolu("k1").read_text())["parcalar"] == w.parcalar
w.kurgu_ac("k1"); adim()
assert len(w.parcalar) == 2 and not w.g_kurtar.isHidden()
w.otokayit_yukle(); assert len(w.parcalar) == 1 and w.g_kurtar.isHidden()
ad = w.kurgu_kaydet(sessiz=True)
assert ad and not w.otokayit_yolu("k1").exists()
# panel gizleme, tam ekran ve geri donus
w.panel_degis("sag"); assert w.g_sag.isHidden(); w.panel_degis("sag"); assert not w.g_sag.isHidden()
w.tam_onizleme(); adim()
assert w.g_tam and w.g_sol_kart.isHidden() and w.g_alt_kart.isHidden() and w.findChild(app.QWidget, "yan").isHidden()
w.tam_onizleme(); adim()
assert not w.g_tam and not w.g_alt_kart.isHidden() and not w.findChild(app.QWidget, "yan").isHidden() and w.g_program_kart.width() == 300
# editler: arama, oyun ve Discord suzgeci, yukleme metni
import subprocess
for ad_, oyun in (("CS2-bir", "Counter-Strike 2"), ("LoL-iki", "League of Legends")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=270x480:d=2", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", str(kb.VIDEOLAR / f"{ad_}.mp4")], check=True)
    kb.proje_yaz(ad_, {**proje, "oyun": oyun})
(Path(T) / "gonderilenler.json").write_text(json.dumps({"CS2-bir": time.time()}))
w.imza["editler"] = None; w.git("editler"); adim()
tum = len(w.edit_kartlari)
w.e_ara.setText("lol"); assert [k.yol.stem for k in w.edit_kartlari] == ["LoL-iki"]
w.e_ara.setText(""); w.e_oyun.setCurrentIndex(w.e_oyun.findData("Counter-Strike 2")); w.y_editler()
assert [k.yol.stem for k in w.edit_kartlari] == ["CS2-bir"]
w.e_oyun.setCurrentIndex(0); w.e_gonderim.setCurrentIndex(2); w.y_editler()
assert [k.yol.stem for k in w.edit_kartlari] == ["CS2-bir"]
w.e_gonderim.setCurrentIndex(0); w.y_editler(); assert len(w.edit_kartlari) == tum
w.yukleme_metni_ac(kb.VIDEOLAR / "LoL-iki.mp4"); assert (kb.VIDEOLAR / "LoL-iki.txt").exists()
w.edit_sil(kb.VIDEOLAR / "LoL-iki.mp4", sor=False); assert not (kb.VIDEOLAR / "LoL-iki.txt").exists()
# olusturma sirasi paneli
kb.DURUM["kuyruk"] = [{"ad": "x", "durum": "hazir", "hata": ""}, {"ad": "y", "durum": "bekliyor", "hata": ""}, {"ad": "z", "durum": "hata", "hata": "E"}]
w.kuyruk_tik(); assert not w.e_kuyruk.isHidden() and w.e_kuyruk_liste.count() == 3
w.e_kuyruk_liste.setCurrentRow(1); w.kuyruktan_cikar(); assert kb.DURUM["kuyruk"][1]["durum"] == "cikarildi"
basladi = []
w.baslat = lambda *a, **k: basladi.append((a, k))
w.kuyruk_yeniden(); assert basladi and basladi[0][0][0] == "z"
w.kuyruk_temizle(); assert w.e_kuyruk.isHidden()
# disa aktar: yukleme metni secenegi
from PySide6.QtCore import QTimer
w.git("kurgu"); w.kurgu_ac(ad)
QDialog.exec = lambda d: 1
secim = w.disa_aktar_penceresi()
assert secim and secim[1]["metin"] is True
QDialog.exec = lambda *a: 0
# panel ve zeka
w.git("panel"); adim(); assert w.p_son.count() >= 1
w.git("zeka"); adim()
w.z_kural.setPlainText("Kısa tut."); w.z_kural_zaman.timeout.emit(); assert kb.ayarlar()["kurallar"] == "Kısa tut."
# dar pencere (1920x1080 %150): yan tasma yok, sol panel gizli
w.showNormal(); w.resize(1280, 720); adim(10)
for sayfa in ("panel", "kurgu", "editler", "kurulum"):
    w.git(sayfa); adim()
    k = w.yigin.currentWidget()
    assert k.widget().width() <= k.viewport().width() + 1, (sayfa, k.widget().width(), k.viewport().width())
assert w.g_sol_kart.isHidden()
w.resize(1440, 900); adim(10); assert not w.g_sol_kart.isHidden()
# animasyonlar: kapaliyken aninda biter; kart golgesi fare gidince kalkar; sayac sonda dogru sayi
ui.ANIM = False
e = app.QLabel(); ui.sayi_yaz(e, 42); assert e.text() == "42"
ui.sayi_yaz(e, "5 sn"); assert e.text() == "5 sn"
from PySide6.QtCore import QEvent, QPointF
from PySide6.QtGui import QEnterEvent
kart_ = ui.canli(app.QFrame()); kart_.show()
q.sendEvent(kart_, QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1))); adim()
assert kart_.graphicsEffect() is not None and kart_.property("uzerinde")
q.sendEvent(kart_, QEvent(QEvent.Leave)); adim()
assert kart_.graphicsEffect() is None and not kart_.property("uzerinde")
w.git("editler"); w.git("panel"); adim()
assert w.yigin.currentWidget().graphicsEffect() is None and w.nav_isaret.isVisible()
print("EKSIKLER TAMAM")
os._exit(0)
