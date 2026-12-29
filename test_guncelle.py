import io, sys, tempfile, zipfile, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, "/home/claude/klipbot2"); import guncelle as g
h = Path(tempfile.mkdtemp()); (h / "app.py").write_bytes(b"x = 1\n")
assert g.uygula({"app.py": b"x = 2\n", "ui.py": b"y = 1\n"}, h) == ["app.py", "ui.py"] and (h / "app.py").read_bytes() == b"x = 2\n"
assert g.uygula({"app.py": b"x = 2\n"}, h) == []
try: g.uygula({"app.py": b"x = 3\n", "ui.py": b"def ("}, h); raise SystemExit("bozuk kod yazildi")
except SyntaxError: pass
assert (h / "app.py").read_bytes() == b"x = 2\n"
b = io.BytesIO()
with zipfile.ZipFile(b, "w") as z: z.writestr("r-studio/app.py", "a=1"); z.writestr("r-studio/ayarlar.json", "{}"); z.writestr("r-studio/x/app.py", "")
urllib.request.urlopen = lambda *a, **k: io.BytesIO(b.getvalue())
assert list(g.indir()) == ["app.py"]
def yok(*a, **k): raise urllib.error.HTTPError("u", 404, "no", None, None)
urllib.request.urlopen = yok; assert g.indir() == {}
print("GUNCELLEME TAMAM")
