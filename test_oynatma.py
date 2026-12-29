"""Sayfa degisince video durur, bitmis edit acilista gelmez, bitmis video varsa o oynar, tema yeniden acar, sarma yutulursa yeniden sarar."""
import os, json, shutil, subprocess, sys, tempfile
from pathlib import Path
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
os.environ["HOME"] = T; sys.path.insert(0, T)
import klipbot as kb
kb.KOK = Path(T); kb.CIKTI = Path(T) / "c"; kb.VIDEOLAR = kb.CIKTI / "Editler"; kb.KLIPLER = kb.CIKTI / "Klipler"
kb.AYAR_DOSYA = Path(T) / "ayarlar.json"
kb.VIDEOLAR.mkdir(parents=True); (Path(T) / "editler" / "klipler").mkdir(parents=True, exist_ok=True)
from PySide6.QtWidgets import QApplication
from PySide6.QtMultimedia import QMediaPlayer
import app
(Path(T) / "editler" / "klipler" / "a.mp4").write_bytes(b"x")
p = {"klip": "a.mp4", "bas": 2, "son": 6, "vurus": "sade", "yazi": "", "puan": 8}
(Path(T) / "editler" / "f.json").write_text(json.dumps({"parcalar": [p], "zamanlar": [[0, 4]], "havuz": {"a.mp4": {"sure": 10}}}))
(kb.VIDEOLAR / "f.mp4").write_bytes(b"x")
q = QApplication([]); w = app.Pencere(); w.uyar = lambda *_: None
w.git("kurgu"); assert w.kurgu_adi != "f" and not w.parcalar, "bitmis edit kendiliginden acilmaz"
w.kurgu_ac("f"); assert w.g_bitmis_yer == [[0, 4]] and w.g_program_yigin.currentIndex() == 1
w.gecmise_yaz(); q.processEvents(); assert w.g_bitmis_yer is None and w.g_program_yigin.currentIndex() == 0, "degisince taslak"
durdu = []
w.g_oynat.oynat.pause = lambda: durdu.append("kurgu"); w.a_oynat.oynat.pause = lambda: durdu.append("analiz")
w.git("panel"); assert {"kurgu", "analiz"} <= set(durdu), durdu
w.git("analiz"); durdu.clear(); w.analiz_tik(); assert not durdu, "analiz sayfasi kendi videosunu durdurmaz"
sarildi = []
w.git("kurgu"); w.g_gecmis.clear(); w.g_calan, w.g_bekleyen = 0, None
w.g_oynat.oynat.playbackState = lambda: QMediaPlayer.PlayingState; w.g_oynat.oynat.setPosition = sarildi.append
w.kaynak_konumu(100); assert sarildi == [2000], sarildi
w.sor = lambda *_: True; w.close = lambda: None
w.tema_sec("Kehribar"); assert w.yeniden is True and kb.ayarlar()["tema"] == "Kehribar"
print("OYNATMA TAMAM")
os._exit(0)
