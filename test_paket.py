"""python3 test_paket.py — paket acma, listeleme, yazi tipi (agsiz)."""
import io, sys, tempfile, types, zipfile
from pathlib import Path
import klipbot as kb

kb.KOK = Path(tempfile.mkdtemp())
inen = []
def indir(url, hedef, bildir):
    inen.append(url)
    if not url.startswith("https://codeload"):
        return hedef.write_bytes(b"1")
    with zipfile.ZipFile(hedef, "w") as z:
        for ad in ("x/sfx/meme/a-b.mp3", "x/sfx/whooshes/w.mp3", "x/sfx/meme/../../kotu.mp3", "x/sfx/meme/k.exe",
                   "x/sfx/ui/click-tap-medium.mp3", "x/docs/clips/01_A/leak.mp4", "x/index.html"):
            z.writestr(ad, b"1")
sys.modules["yz"] = types.SimpleNamespace(indir=indir)
kb.patlama_indir = lambda *a: None  # gercek arsiv ister; ag testi ayri
kb.genis_indir = lambda bildir: None
kb.paket_indir()
(kb.KOK / "efektler/turkce_meme/yok artik.mp3").write_bytes(b"1")
assert kb.ses_listesi("vurus") == ["efektler/turkce_meme/yok artik.mp3", "efektler/paket/meme/a-b.mp3"], kb.ses_listesi("vurus")
assert kb.ses_listesi("gecis") == ["efektler/paket/whooshes/w.mp3"]
liste = kb.efekt_listesi()
assert liste[0] == "efektler/paket_katman/leak.mp4" and len(liste) == 1 + len(kb.RENKLER), liste
assert not list(kb.KOK.rglob("*.exe")) and not list(kb.KOK.rglob("kotu.mp3")) and not list(kb.KOK.rglob("click-tap*"))
assert kb.yazi_tipi({"yazi_tipi": "Anton"}).name == "Anton.ttf"
assert kb.yazi_tipi({"yazi_tipi": "yok"}).name != "yok.ttf"
assert kb.yazi_metni({"yazi_tipi": "Bangers"}, "iyi ışık") == "İyİ ışık" and kb.yazi_metni({"yazi_tipi": "Anton"}, "iyi") == "iyi"
n = len(inen); kb.paket_indir()
assert len(inen) == n  # ikinci kez indirmez
print("PAKET TAMAM")
