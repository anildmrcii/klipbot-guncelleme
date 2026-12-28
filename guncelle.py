"""Uygulama ici guncelleme: GitHub'daki "studio" dalinda degisen .py dosyalarini alir."""
import io, os, urllib.error, urllib.request, zipfile
from pathlib import Path

# Bu dala yazabilen, programin calistirdigi kodu belirler.
DEPO = "https://github.com/anildmrcii/klipbot-guncelleme/archive/refs/heads/studio.zip"
DOSYALAR = ("app.py", "ui.py", "canli.py", "klipbot.py", "yz.py", "marka.py", "guncelle.py")
HEDEF = Path(__file__).resolve().parent


def indir(adres=DEPO):
    try:
        with urllib.request.urlopen(adres, timeout=15) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read(20_000_000)))
    except urllib.error.HTTPError as h:
        if h.code == 404:  # henuz guncelleme yayinlanmadi
            return {}
        raise
    return {n.split("/", 1)[1]: z.read(n) for n in z.namelist() if n.split("/", 1)[-1] in DOSYALAR}


def uygula(dosyalar, hedef=HEDEF):
    """Degisenleri yazar; biri bile derlenmiyorsa hicbirini yazmaz. Degisen adlari dondurur."""
    yeni = {a: v for a, v in dosyalar.items() if not (hedef / a).is_file() or (hedef / a).read_bytes() != v}
    for ad, veri in yeni.items():
        compile(veri, ad, "exec")
    # shortcut: acilista coken ama derlenen surum geri alinmaz; o durumda kurulum dosyasi yeniden calistirilir
    for ad, veri in yeni.items():
        gecici = hedef / (ad + ".yeni")
        gecici.write_bytes(veri)
        os.replace(gecici, hedef / ad)
    return sorted(yeni)


def denetle():
    return uygula(indir())
