"""Istek penceresi ve ses efektleri: Devam et kaydeder ve baslatir, Vazgec baslatmaz; ses gercekten degisir."""
import os, subprocess, tempfile
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import klipbot as kb
tmp = Path(tempfile.mkdtemp())
kb.AYAR_DOSYA = tmp / "ayarlar.json"
import app
from PySide6.QtWidgets import QApplication, QDialog
q = QApplication.instance() or QApplication([])
w = app.Pencere()
cagri = []
w.baslat = lambda *a, **k: cagri.append(a)
QDialog.exec = lambda self: 0
w.otomatik_edit(); w.yayin_secildi(("v", "ad"))
assert not cagri
QDialog.exec = lambda self: 1
w.otomatik_edit(); w.yayin_secildi(("v", "ad"))
assert len(cagri) == 2 and kb.ayarlar()["kurallar"].startswith("WP Ragnar")
w.ayar_formu_kaydet(sessiz=True)
assert kb.ayarlar()["kurallar"] == app.KURAL_SABLONU, "Ayarlar > Kaydet istegi ezdi"
w.ay["kurallar"].setPlainText("a\nb"); w.ayar_formu_kaydet(sessiz=True)
assert kb.ayarlar()["kurallar"] == "a\nb"
w.git("ayarlar"); assert w.ay["kurallar"].toPlainText() == "a\nb"
cagri.clear(); w.yeniden_baslat(); assert len(cagri) == 1
assert kb.yanit_isle({"efektler": ["eko"], "gecis": "pixelize"}, 30, 5)["gecis"] == "pixelize"
assert "gecis" not in kb.yanit_isle({"gecis": "olmayan"}, 30, 5)
assert not set(kb.efekt_havuzu("bilinmiyor")) & set(kb.SES_EFEKTLERI)


def frekans(suzgec):
    ham = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=400:d=2:r=48000", "-af", suzgec,
                          "-ac", "1", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    import numpy as np
    d = np.frombuffer(ham, np.int16)[4800:52800]
    return np.argmax(np.abs(np.fft.rfft(d))) * 48000 / len(d), len(ham) / 96000


for ad, hedef in (("sesince", 540), ("seskalin", 300)):
    f, sn = frekans(kb.SES_EFEKTLERI[ad])
    assert abs(f - hedef) < 15 and abs(sn - 2) < 0.1, (ad, f, sn)
# gercek parca: efekt ciktinin sesine girer, sure ayni kalir
kaynak = tmp / "k.mp4"
kb.calistir(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:d=8:r=30", "-f", "lavfi",
             "-i", "sine=f=400:d=8", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", kaynak])
a = kb.ayarlar()
for vurus in ("sesince", "seskalin+eko", "tekrar+sesince"):
    cikti = tmp / f"c_{vurus}.mp4"
    kb.parca_kur({"yol": kaynak, "tepe": 3, "db": 20, "patlama": 3}, a, cikti, ["-c:v", "libx264", "-preset", "ultrafast"],
                 0.0, 8.0, "komik", vurus)
    assert kb.bilgi(cikti)[0] > 7.5, vurus
print("ISTEK TAMAM")
os._exit(0)
