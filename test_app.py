import os, sys, time, shutil, subprocess, json
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = Path("/tmp/build/sinama"); shutil.rmtree(T, ignore_errors=True); shutil.copytree("/home/claude/klipbot2", T)
os.environ["HOME"] = "/tmp/build/sinama/ev"; sys.path.insert(0, str(T))
import app, klipbot as kb
from PySide6.QtWidgets import QApplication
q = QApplication([]); q.setStyle("Fusion"); q.setStyleSheet(app.STIL)
# 1) duraklat / iptal
import threading
kb.DURUM.update(duraklat=True, iptal=False); t = threading.Thread(target=lambda: kb.ilerle(1), daemon=True); t.start()
time.sleep(0.5); assert t.is_alive(); kb.DURUM["duraklat"] = False; t.join(2); assert not t.is_alive()
kb.DURUM.update(duraklat=True, iptal=True)
try: kb.ilerle(1); raise SystemExit("iptal calismadi")
except kb.Iptal: pass
kb.DURUM.update(duraklat=False, iptal=False)
# 2) ornek video
out = T / "ornek.mp4"
subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc=s=640x360:r=30:d=10","-f","lavfi","-i","sine=d=10","-c:v","libx264","-preset","ultrafast","-c:a","aac","-shortest",str(out)],check=True)
# 3) bir edit projesiyle kurgu sayfasi ve her ekranin goruntusu
app.kb.VIDEOLAR.mkdir(parents=True, exist_ok=True); (T / "editler" / "klipler").mkdir(parents=True)
shutil.copy(out, T / "editler" / "klipler" / "a.mp4"); shutil.copy(out, app.kb.VIDEOLAR / "2026-12-28_Valorant_1-komik.mp4")
(T / "editler" / "2026-12-28_Valorant_1-komik.json").write_text(json.dumps({"oyun":"Valorant","havuz":{"a.mp4":{"sure":10,"tur":"komik","baslik":"x","sohbet":[]}},
  "parcalar":[{"klip":"a.mp4","bas":0,"son":4,"tur":"komik","vurus":"sarsinti","ses":100,"tepki":False},{"klip":"a.mp4","bas":4,"son":9,"tur":"aksiyon","vurus":"sade","ses":100,"tepki":False,"yazi":"EFSANE"}]}))
w = app.Pencere(); w.resize(1360, 860); w.show(); w.uyar = lambda m: print("uyari:", m); w.sor = lambda m: True
S = Path("/tmp/build/ekran"); S.mkdir(exist_ok=True)
for ad, _ in app.SAYFALAR:
    w.git(ad); [ (q.processEvents(), time.sleep(0.05)) for _ in range(8) ]; w.grab().save(str(S / f"{ad}.png"))
# 4) kurgu duzenle -> yeni surum
w.git("kurgu"); w.kurgu_ac(next(x["ad"] for x in app.editler() if x["proje"])); w.parca_sec(1); w.parca_yaz("yazi", "YENI"); w.parca_tasi(-1); ad = w.kurgu_kaydet()
p = kb.proje_oku(ad)["parcalar"]; assert p[0]["yazi"] == "YENI" and ad.endswith("_v2"), p
w.asistan(); q.processEvents(); w._asistan.grab().save(str(S / "asistan.png"))
# 5) ayar formu: bozuk anahtar kaydedilmez
w.ay["discord_token"].setText("bozuk"); w.ayar_formu_kaydet(); assert kb.ayarlar()["discord_token"] == ""
assert str(app.kb.VIDEOLAR).startswith(os.environ["HOME"]) and [x for x in app.editler() if x["video"]]
w.ay["discord_token"].setText("a.b.c"); w.ayar_formu_kaydet(); assert "Kayıtlı" in w.ay["discord_token"].placeholderText()
o = w.a_oynat; assert not o.ses.isMuted(); o.ses_tusu.click(); assert o.ses.isMuted(); o.ses_tusu.click(); assert not o.ses.isMuted()
# 6) efekt cipleri: tikla, kaydet, grubu kapat
c = w.ay["fx_sarsinti"]; assert c.text() == "✓  Sarsıntı"; c.click(); w.ayar_formu_kaydet(); assert kb.ayarlar()["fx_sarsinti"] is False and c.text() == "Sarsıntı"
assert all(k in w.ay for k in kb.VARSAYILAN if k.startswith("fx_"))
w.git("ayarlar"); w.sekmeler.setCurrentIndex(4); [(q.processEvents(), time.sleep(0.05)) for _ in range(8)]; w.grab().save(str(S / "efektler.png"))
assert not hasattr(w, "kayitci") and "canli" not in w.navlar
print("TAMAM"); os._exit(0)
