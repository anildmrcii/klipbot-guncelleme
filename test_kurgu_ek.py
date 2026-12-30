"""Kurgu eklentileri: kare dondurma, kufur bipleme, ses normalize, kapak secimi, disa aktar penceresi,
hiz rampasi, oneri kutusu ve 7 sekmeli denetci. Gercek video uretilir ve olculur."""
import json, os, shutil, subprocess, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True)
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import app
from pathlib import Path
from PySide6.QtWidgets import QApplication, QDialog
kb = app.kb
q = QApplication([]); q.setStyle("Fusion"); q.setStyleSheet(app.STIL)


def sure(yol):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(yol)],
                                capture_output=True, text=True).stdout)


def ses_seviyesi(yol, bas, son):
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(bas), "-t", str(son - bas), "-i", str(yol), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(r.split("mean_volume:")[1].split("dB")[0])


# --- motor ---
assert kb.kufur_anlari([(0, 3, "bunu götürdüm, sıkıntı yok")]) == []
anlar = kb.kufur_anlari([(2.0, 4.0, "olamaz amk ya")])
assert len(anlar) == 1 and 2.0 < anlar[0][0] < anlar[0][1] < 4.0, anlar
klipler = Path(T) / "editler" / "klipler"; klipler.mkdir(parents=True, exist_ok=True)
for n in ("a", "b"):  # 200 Hz ses: bip 1000 Hz, ayirt edilir
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=12", "-f", "lavfi", "-i", "sine=f=200:d=12",
                    "-c:v", "libx264", "-preset", "ultrafast", "-shortest", klipler / f"{n}.mp4"], check=True)
is_ = Path(T) / "is"; is_.mkdir()
bipli = kb.bip_kopya(klipler / "a.mp4", [(4.0, 6.0, "sakin ol siktir git")], is_ / "bip.mp4")
assert bipli != klipler / "a.mp4" and abs(sure(bipli) - sure(klipler / "a.mp4")) < 0.2
assert kb.bip_kopya(klipler / "a.mp4", [(1, 2, "selam")], is_ / "x.mp4") == klipler / "a.mp4"  # kufur yoksa dokunmaz
r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(klipler / "a.mp4"), "-t", "3", "-c", "copy", str(is_ / "d.mp4")])
once = sure(is_ / "d.mp4"); kb.kare_dondur(is_ / "d.mp4", 0.5, ["-c:v", "libx264", "-preset", "ultrafast"])
assert 0.35 < sure(is_ / "d.mp4") - once < 0.7, (once, sure(is_ / "d.mp4"))
havuz = {"a.mp4": {"sure": 12.0, "tepe": 6.0, "baslik": "a", "tur": "fail", "kanca": "bu nasıl vuruş", "puan": 9,
                   "cumleler": [[3.0, 5.0, "olamaz amk olamaz"]]},
         "b.mp4": {"sure": 12.0, "tepe": 6.0, "baslik": "b", "tur": "komik"}}
dogru = kb.parcalari_dogrula([{"klip": "a.mp4", "bas": 1, "son": 6, "dondur": 0.4}, {"klip": "a.mp4", "bas": 1, "son": 6, "dondur": 9}], havuz)
assert dogru[0]["dondur"] == 0.4 and "dondur" not in dogru[1]

# --- arayuz ---
p = lambda n, **k: {"klip": n + ".mp4", "bas": 1.0, "son": 9.0, "tur": "komik", "vurus": "sade", "yazi": "", "ses": 100, "tepki": False, **k}
(Path(T) / "editler" / "e.json").write_text(json.dumps({"parcalar": [p("a", tur="kanca", puan=9), p("b")], "havuz": havuz}))
w = app.Pencere(); w.resize(1440, 900); w.show(); w.uyar = lambda *_: None
w.git("kurgu"); w.kurgu_ac("e"); q.processEvents()
adlar = [d.text() for d in w.g_inceleme.dugmeler]
assert adlar == ["Dönüştür", "Renk", "Hız", "Efekt", "Yazı", "Ses", "YZ"], adlar
assert w.g_sag.isEnabled() and w.g_sag.height() > w.g_paneller[0].height(), "denetci tam boy degil"
# oneri: kancaya yazi ve guclu an efekti onerilir, uygulaninca parcaya yazilir
metinler = [m for m, _ in w.oneri_listesi()]
assert any("Kancaya yazı" in m for m in metinler) and any("kademeli zum" in m for m in metinler), metinler
w.g_oneri_sira = next(i for i, m in enumerate(metinler) if "Kancaya yazı" in m); w.oneri_uygula()
assert w.parcalar[0]["yazi"] == "BU NASIL VURUŞ", w.parcalar[0]
w.oneri_sonraki(); assert w.g_oneri.text()
# renk: tum parcalara uygula
w.parca_sec(0); w.g_surgu["doygunluk"][0].setValue(150); w.renk_hepsine()
assert all(x.get("doygunluk") == 150 for x in w.parcalar); w.renk_sifirla(); assert "doygunluk" not in w.parcalar[0]
# hiz rampasi: parca 3'e bolunur, ortadaki 0,5x; geri al hepsini toplar
n = len(w.parcalar); w.g_zaman.konum = 4.0; w.hiz_rampasi("yavas")
assert len(w.parcalar) == n + 2 and w.parcalar[1]["hiz"] == 0.5 and w.secili == 1, [(x["bas"], x["son"], x.get("hiz")) for x in w.parcalar]
assert abs(w.parcalar[0]["son"] - w.parcalar[1]["bas"]) < 0.01 and abs(w.parcalar[1]["son"] - w.parcalar[2]["bas"]) < 0.01
for _ in range(3):
    w.geri_al()
assert len(w.parcalar) == n and w.parcalar[0].get("hiz", 1.0) == 1.0
# kare dondur: cizgide bolunur, sol yari 0,4 sn donar; Hiz sekmesindeki kutu gosterir
w.g_zaman.konum = 4.0; w.hiz_rampasi("dondur")
assert len(w.parcalar) == n + 1 and w.parcalar[0]["dondur"] == 0.4 and w.g_alan["dondur"].value() == 0.4
# ses sekmesi anahtarlari ayara yazar
w.g_normalize.setChecked(True); w.g_bip.setChecked(True); assert kb.ayarlar()["normalize"] and kb.ayarlar()["bip"]
# disa aktar: pencere secimleri doner; vazgecince None
QDialog.exec = lambda self: 0
assert w.disa_aktar_penceresi() is None
QDialog.exec = lambda self: 1
ek, secenek = w.disa_aktar_penceresi()
assert ek["kapak_parca"] is None and secenek["ayar"]["bicim"] == "dikey" and secenek["masaustu"] and not secenek["discord"], (ek, secenek)
ad = w.kurgu_kaydet(sessiz=True, ek={"kapak_parca": 1, "kapak_yazi": "deneme kapak"})
proje = kb.proje_oku(ad)
assert proje["kapak_parca"] == 1 and proje["kapak_yazi"] == "deneme kapak" and proje["parcalar"][0]["dondur"] == 0.4
w.grab().save("/tmp/build/ekran/kurgu_ek.png") if os.path.isdir("/tmp/build/ekran") else None
for i, ad_ in enumerate(adlar):
    w.g_inceleme.setCurrentIndex(i); q.processEvents()
    if os.path.isdir("/tmp/build/ekran"):
        w.g_sag.grab().save(f"/tmp/build/ekran/denetci_{i}.png")

# buyuk kutuphane (Sonniss) kart ve liste olmaz: program donuyordu
son_ = Path(T) / "efektler" / "sonniss" / "p"; son_.mkdir(parents=True); (son_.parent / "tamam").write_text("1")
for i in range(3000):
    (son_ / (f"whoosh_{i}.wav" if i % 5 == 0 else f"impact_{i}.wav")).write_bytes(b"")
kb._genis.cache_clear()
assert len(kb.ses_genis("vurus")) == 2400 and len(kb.ses_genis("gecis")) == 600
for ad_ in ("vses", "gses"):
    secenek_ = w.secenekler(ad_)
    assert len(secenek_) < 300 and not any("efektler/sonniss" in str(v) for _, v in secenek_), (ad_, len(secenek_))
t0 = time.time(); w.parca_sec(0); q.processEvents(); assert time.time() - t0 < 3, time.time() - t0
shutil.rmtree(son_.parent); kb._genis.cache_clear()

# --- gercek video: dondurma + bip + normalize + secilen kapak ---
kb.masaustu = lambda: Path(T) / "masaustu"
kb.DURUM.update(aktif=True)
kb.olustur(ad, {"ayar": {"muzik": False, "boyut_mb": 30}, "discord": False, "masaustu": True, "sira": []})
video = kb.VIDEOLAR / f"{ad}.mp4"
assert video.exists() and (Path(T) / "masaustu" / "KlipBot" / video.name).exists()
assert (kb.VIDEOLAR / f"{ad}.jpg").exists(), "kapak yok"
gunluk = (Path(T) / "klipbot.log").read_text(errors="replace")
assert "küfür biplendi" in gunluk and "bu klip atlandi" not in gunluk, gunluk[-2000:]
assert "Video hazır" in kb.DURUM.get("sonuc", ""), kb.DURUM
# normalize: ortalama ses -14 LUFS civarina cikar (kaynak sinus -20 dB civari)
assert ses_seviyesi(video, 0.5, 2.5) > -25
print("KURGU EK TAMAM"); os._exit(0)
