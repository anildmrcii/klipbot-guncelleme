"""python3 test_kapak.py — edit kapagi: videonun yaninda jpg olur, baslik ve kare alinir (ekransiz)."""
import json, subprocess, tempfile
from pathlib import Path
import klipbot as kb

kb.KOK = Path(tempfile.mkdtemp())
K = kb.KOK / "editler" / "klipler"; K.mkdir(parents=True)
kb.VIDEOLAR.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=12", "-c:v", "libx264",
                "-preset", "ultrafast", K / "a.mp4"], check=True)
p = {"klip": "a.mp4", "bas": 1.0, "son": 10.0, "tur": "kanca", "vurus": "sade", "ses": 100, "tepki": False}
havuz = {"a.mp4": {"sure": 12.0, "tepe": 6.0, "baslik": "x", "tur": "komik", "kanca": "son mermi", "patlama": 5.0}}
(kb.KOK / "editler" / "ornek.json").write_text(json.dumps({"parcalar": [p], "havuz": havuz}), encoding="utf-8")
kb.kapak_resmi("ornek", {**kb.VARSAYILAN, "bicim": "dikey"})
jpg = kb.VIDEOLAR / "ornek.jpg"
assert jpg.is_file() and jpg.stat().st_size > 1000, jpg
boy = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", jpg],
                     capture_output=True, text=True).stdout.strip()
assert boy == "1080,1920", boy
print("KAPAK TAMAM")
# gorsel kontrolu icin kapagi /tmp/build/ekran altina kopyalar
import os, shutil as _s
os.makedirs("/tmp/build/ekran", exist_ok=True); _s.copy(jpg, "/tmp/build/ekran/kapak_test.jpg")
