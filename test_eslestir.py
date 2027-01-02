"""Ses parmak izi eslestirme: derlemedeki parca, ham yayinda dogru saniyede bulunur (uzerine muzik binse de)."""
import os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "egitim"))
import eslestir as es
T = Path(tempfile.mkdtemp())
# "ham yayin": 90 sn konusma benzeri degisken ses; "derleme": 30-50 ve 70-80. saniyeleri, uzerine muzik ve ses farki
ham, der = T / "ham.wav", T / "der.wav"
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anoisesrc=d=90:c=pink:r=8000:a=0.3:seed=5,"
                "volume='0.2+0.8*abs(sin(t*3.1)*sin(t*0.7))':eval=frame", str(ham)], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-i", str(ham), "-f", "lavfi", "-i", "sine=f=440:d=30:r=8000", "-filter_complex",
                "[0]atrim=30:50,asetpts=PTS-STARTPTS[a];[0]atrim=70:80,asetpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=0:a=1,volume=0.6[c];"
                "[1]volume=0.05[m];[c][m]amix=inputs=2:duration=first", str(der)], check=True)
p = es.eslestir(der, [es.Ham(ham)])
assert sum(x["guvenilir"] for x in p) >= len(p) - 3, p
assert es.ham_zamani(p, 5.0) and abs(es.ham_zamani(p, 5.0)[1] - 35.0) < 0.3, es.ham_zamani(p, 5.0)
assert abs(es.ham_zamani(p, 22.0)[1] - 72.0) < 0.3, es.ham_zamani(p, 22.0)
print("ESLESTIR TAMAM")
