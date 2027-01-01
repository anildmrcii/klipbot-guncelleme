"""Uygulama ici guncelleme: GitHub'daki "studio" dalinda degisen .py dosyalarini alir."""
import io, json, os, shutil, time, urllib.error, urllib.request, zipfile
from pathlib import Path

# Bu dala yazabilen, programin calistirdigi kodu belirler.
DEPO = "https://github.com/anildmrcii/klipbot-guncelleme/archive/refs/heads/studio.zip"
DOSYALAR = ("app.py", "ui.py", "klipbot.py", "yz.py", "marka.py", "guncelle.py")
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


NOTLAR = "https://api.github.com/repos/anildmrcii/klipbot-guncelleme/commits?sha=studio&per_page=30"


def uygula(dosyalar, hedef=HEDEF):
    """Degisenleri yazar; biri bile derlenmiyorsa hicbirini yazmaz. Degisen adlari dondurur."""
    yeni = {a: v for a, v in dosyalar.items() if not (hedef / a).is_file() or (hedef / a).read_bytes() != v}
    for ad, veri in yeni.items():
        compile(veri, ad, "exec")
    if yeni:  # eski surum saklanir: "Onceki surume don" buradan geri yazar
        yedek = hedef / "yedek" / time.strftime("%Y%m%d-%H%M%S")
        yedek.mkdir(parents=True, exist_ok=True)
        for ad in DOSYALAR:
            if (hedef / ad).is_file():
                shutil.copy2(hedef / ad, yedek / ad)
        for eski in yedekler(hedef)[3:]:  # son 3 yedek kalir
            shutil.rmtree(eski, ignore_errors=True)
    for ad, veri in yeni.items():
        gecici = hedef / (ad + ".yeni")
        gecici.write_bytes(veri)
        os.replace(gecici, hedef / ad)
    return sorted(yeni)


def denetle():
    return uygula(indir())


def yedekler(hedef=HEDEF):
    """Yedek klasorleri, en yenisi basta."""
    k = hedef / "yedek"
    return sorted((x for x in k.iterdir() if x.is_dir()), reverse=True) if k.is_dir() else []


def geri_don(hedef=HEDEF):
    """En yeni yedegi geri yazar; yedek yoksa None. Yazilan adlari dondurur."""
    liste = yedekler(hedef)
    if not liste:
        return None
    dosyalar = {ad: (liste[0] / ad).read_bytes() for ad in DOSYALAR if (liste[0] / ad).is_file()}
    for ad, veri in dosyalar.items():
        compile(veri, ad, "exec")
    for ad, veri in dosyalar.items():
        gecici = hedef / (ad + ".yeni")
        gecici.write_bytes(veri)
        os.replace(gecici, hedef / ad)
    shutil.rmtree(liste[0], ignore_errors=True)  # ayni yedege ikinci kez donulmesin
    return sorted(dosyalar)


def notlar(adres=NOTLAR):
    """studio dalinin son degisiklik notlari: 'gg.aa.yyyy  ilk satir'."""
    with urllib.request.urlopen(urllib.request.Request(adres, headers={"User-Agent": "KlipBot"}), timeout=15) as r:
        veri = json.loads(r.read(2_000_000))
    return [f"{c['commit']['author']['date'][8:10]}.{c['commit']['author']['date'][5:7]}.{c['commit']['author']['date'][:4]}  "
            f"{c['commit']['message'].splitlines()[0]}" for c in veri]
