"""AMD ses analizi: komutu calistirir, ciktiyi okur; kart kullanilmadiysa ya da program cokerse hata verir."""
import json, os, shutil, subprocess, sys, tempfile
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True)
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import klipbot as kb
from pathlib import Path
klasor = Path(T) / "amd"; klasor.mkdir()
kb.amd_kur = lambda: klasor
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=64x64:d=2", "-f", "lavfi", "-i", "sine=d=2", "-shortest", T + "/k.mp4"], check=True)
asil, gunluk = subprocess.run, [b"whisper_backend_init_gpu: using Vulkan0 backend"]


def sahte(arg, **kw):
    if not str(arg[0]).endswith("whisper-cli.exe"):
        return asil(arg, **kw)
    assert kw["cwd"] == klasor and all(a.isascii() for a in arg[1:])
    (klasor / "sonuc.json").write_text(json.dumps({"transcription": [{"offsets": {"from": 290, "to": 1500}, "text": " selam çocuklar "}]}), encoding="utf-8")
    return subprocess.CompletedProcess(arg, 0, b"", gunluk[0])


kb.subprocess.run = sahte
k = {"yol": Path(T) / "k.mp4", "baslik": "k"}
kb.amd_dinle([k])
assert k["cumleler"] == [(0.29, 1.5, "selam çocuklar")], k
gunluk[0] = b"whisper_backend_init_gpu: no GPU found"
try:
    kb.amd_dinle([k]); raise AssertionError("kartsiz calisma kabul edildi")
except RuntimeError:
    pass
print("AMD TAMAM")
os._exit(0)
