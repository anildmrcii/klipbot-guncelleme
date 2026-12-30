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
gercek_patlama = kb.patlama_indir
kb.patlama_indir = lambda *a: None  # gercek arsiv ister; ag testi ayri
kb.genis_indir = lambda bildir: None
gercek_sonniss, kb.sonniss_indir = kb.sonniss_indir, lambda bildir: None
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
# Sonniss: parca parca acilir, disari yazilmaz, sunucu reddederse ne yapilacagi soylenir
def red(url, hedef, bildir):
    raise OSError("403 Forbidden")
inenler = Path(tempfile.mkdtemp())
sys.modules["yz"] = types.SimpleNamespace(indir=red)
try:
    gercek_sonniss(None, inenler)
    raise AssertionError("hata beklenirdi")
except RuntimeError as h:
    assert "Indirilenler" in str(h), h
for n, url in enumerate(kb.SONNISS):
    with zipfile.ZipFile(inenler / url.rsplit("/", 1)[1], "w") as z:
        for ad in (f"V/Boom {n}.wav", "../kacak.wav", "V/x.exe"):
            z.writestr(ad, b"1")
gercek_sonniss(None, inenler)  # indirilmis parcalar kullanilir, silinmez
kb._genis.cache_clear()
assert len([x for x in kb.ses_listesi("vurus") if x.startswith("efektler/sonniss/")]) == 5, kb.ses_listesi("vurus")
assert not list(kb.KOK.rglob("kacak.wav")) and not list(kb.KOK.rglob("*.exe")) and len(list(inenler.glob("*.zip"))) == 5
# bozuk indirme: dosya ve yarim parca silinir, hata soylenir
def bozuk(url, hedef, bildir):
    hedef.write_bytes(b"bozuk")
    hedef.with_name(hedef.name + ".part").write_bytes(b"x")
sys.modules["yz"] = types.SimpleNamespace(indir=bozuk)
try:
    gercek_patlama(None, "test_patlama", (("x.zip", "0" * 64, {"a": "b.png"}),))
    raise AssertionError("hata beklenirdi")
except RuntimeError as h:
    assert "beklenen dosya degil" in str(h), h
assert not list((kb.KOK / "efektler/test_patlama").iterdir()), list((kb.KOK / "efektler/test_patlama").iterdir())
# sunucu zip yerine sayfa dondururse acik mesaj; ayni anda iki cagri tek seferde calisir
def sayfa(url, hedef, bildir):
    hedef.write_bytes(b"<html>challenge</html>")
sys.modules["yz"] = types.SimpleNamespace(indir=sayfa)
kb.KOK = Path(tempfile.mkdtemp())  # temiz klasor: onceki testin tamam isaretleri yok
kacmis = Path(tempfile.mkdtemp())
try:
    gercek_sonniss(None, kacmis)
    raise AssertionError("hata beklenirdi")
except RuntimeError as h:
    assert "sayfa" in str(h) and "Indirilenler" in str(h), h
print("PAKET TAMAM")
