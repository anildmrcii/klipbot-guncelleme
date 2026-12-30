"""Yuz takibi (kutu hesabi + gercek model; model ilk calismada iner), buyuk ses kutuphanesi, meme klasoru, animasyon paketi."""
import sys, tempfile, types, zipfile, io
from pathlib import Path
import klipbot as kb

kutu = (0.755, 0.575, 0.22, 0.29)
ortada = (0.84, 0.66, 0.05, 0.1)  # kutunun ortasindaki yuz: dokunulmaz
assert kb.kutu_oturt([[ortada]] * 8, kutu) == kutu
assert kb.kutu_oturt([[]] * 8, kutu) == kutu
assert kb.kutu_oturt([[(i / 10, 0.3, 0.05, 0.1)] for i in range(8)], kutu) == kutu  # gezen oyun karakteri
yarim = (0.72, 0.52, 0.08, 0.15)  # kutunun kosesinden tasiyor
x, y, w, h = kb.kutu_oturt([[yarim]] * 8, kutu)
assert x <= yarim[0] and y <= yarim[1] and x + w >= yarim[0] + yarim[2] and y + h >= yarim[1] + yarim[3], (x, y, w, h)
assert abs(w * 16 / (h * 9) - 1080 / 640) < 0.01 and 0 <= x <= 1 - w and 0 <= y <= 1 - h

# gercek model: fotograftaki yuz sol alta konur, kutu oraya gider
from skimage import data
from PIL import Image
T = Path(tempfile.mkdtemp())
kare = Image.new("RGB", (1920, 1080), (20, 60, 20))
kare.paste(Image.fromarray(data.astronaut()).resize((420, 420)), (40, 600))
kare.save(T / "k.png")
kb.calistir(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", T / "k.png", "-t", "4", "-r", "30", "-pix_fmt", "yuv420p", T / "k.mp4"])
x, y, w, h = kb.yuz_kutusu(T / "k.mp4", kutu)
assert x < 0.15 and y + h > 0.6 and x < 228 / 1920 < x + w, (x, y, w, h)  # astronotun yuzu x~228, y~680
assert y < 680 / 1080 < y + h, (x, y, w, h)

# kutuphane: alt klasorler cikar, disina yazamaz, gecis sesi ayrilir
kb.KOK = T
def indir(url, hedef, bildir):
    with zipfile.ZipFile(hedef, "w") as z:
        for ad in ("r/sounds/a/b c/pop.wav", "r/sounds/a/whoosh 1.ogg", "r/sounds/../../kotu.wav", "r/sounds/a/.gizli/x.wav",
                   "r/docs/x.wav", "r/sounds/a/k.exe"):
            z.writestr(ad, b"1")
sys.modules["yz"] = types.SimpleNamespace(indir=indir)
assert kb.ses_genis("vurus") == []
kb.genis_indir(None)
assert kb.ses_genis("vurus") == ["efektler/genis/a/b c/pop.wav"] and kb.ses_genis("gecis") == ["efektler/genis/a/whoosh 1.ogg"]
assert not list(T.rglob("kotu*")) and not list(T.rglob("*.exe")) and "efektler/genis/a/b c/pop.wav" in kb.ses_listesi("vurus")
m = T / "meme" / "alt"
m.mkdir(parents=True)
(m / "yok artik.mp3").write_bytes(b"1")
(m / "not.txt").write_bytes(b"1")
assert kb.meme_ekle(T / "meme") == 1 and kb.meme_ekle(T / "meme") == 0

# animasyon paketi: sayfa ve kare dizisi videoya cevrilir
def png(en, boy):
    b = io.BytesIO()
    Image.new("RGBA", (en, boy), (255, 0, 0, 128)).save(b, "png")
    return b.getvalue()
def indir(url, hedef, bildir):
    with zipfile.ZipFile(hedef, "w") as z:
        z.writestr("s.png", png(400, 400))
        for i in (1, 2, 10):
            z.writestr(f"d/f_{i}.png", png(40, 60))
    import hashlib
    paket[0] = ("x.zip", hashlib.sha256(hedef.read_bytes()).hexdigest(), 100, {"Sayfa": "s.png", "Dizi": "d/"})
paket = [("x.zip", "", 100, {})]
sys.modules["yz"] = types.SimpleNamespace(indir=lambda u, h, b: indir(u, h, b))
class Liste(list):
    def __iter__(self):
        yield from [tuple(paket[0])]
dosya = io.BytesIO()
indir("", T / "on.zip", None)  # ozet onceden bilinsin
kb.patlama_indir(None, "paket_animasyon", Liste([0]))
assert sorted(p.name for p in (T / "efektler/paket_animasyon").glob("*.mov")) == ["Dizi.mov", "Sayfa.mov"]
print("YUZ TAMAM")
