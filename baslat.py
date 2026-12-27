"""KlipBot.exe'nin girisi: degisen kodu GitHub'dan alir, sonra paneli acar."""
import importlib.util, io, sys, urllib.request, zipfile
from pathlib import Path

MODULLER = ("klipbot", "panel", "yz", "marka")


# Yeni surum gondermek = bu deponun main dalina push. Depoya yazabilen, programin calistirdigi kodu belirler.
DEPO = "https://github.com/anildmrcii/klipbot-guncelleme/archive/refs/heads/main.zip"


def indir(adres=DEPO):
    """{dosya adi: icerik}: deponun o anki tamami tek zip olarak gelir, surumler karismaz."""
    with urllib.request.urlopen(adres, timeout=8) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    istenen = {f"{m}.py" for m in MODULLER}
    return {n.split("/", 1)[1]: z.read(n) for n in z.namelist() if n.split("/", 1)[-1] in istenen}


def guncelle(dosyalar, hedef):
    """Degisen .py dosyalarini yazar; biri bile bozuksa hicbirini yazmaz."""
    yeni = [(ad, veri) for ad, veri in dosyalar.items()
            if not ((hedef / ad).is_file() and (hedef / ad).read_bytes() == veri)]
    for ad, veri in yeni:
        compile(veri, ad, "exec")
    if yeni:
        hedef.mkdir(exist_ok=True)
    for ad, veri in yeni:
        (hedef / ad).write_bytes(veri)
    return [ad for ad, _ in yeni]


class DisKod:
    """kod/ klasorundeki dosyayi exe icindeki ayni adli modulun onune gecirir."""

    def __init__(self, klasor):
        self.klasor = klasor

    def find_spec(self, ad, path=None, target=None):
        p = self.klasor / f"{ad}.py"
        if ad in MODULLER and p.is_file():
            return importlib.util.spec_from_file_location(ad, p)


def yukle(klasor):
    """(panel modulu, hata): guncel kod acilmazsa kurulumdaki surume doner."""
    bulucu = DisKod(klasor)
    sys.meta_path.insert(0, bulucu)
    try:
        import panel
        return panel, None
    except Exception as h:
        sys.meta_path.remove(bulucu)
        for m in MODULLER:
            sys.modules.pop(m, None)
        import panel
        return panel, h


def main():
    hedef = Path(sys.executable).resolve().parent / "kod"
    yeni, hata = [], None
    try:
        yeni = guncelle(indir(), hedef)
    except Exception as h:
        hata = h
    panel, yukleme_hatasi = yukle(hedef)
    if yeni:
        panel.kb.log("Guncellendi:", ", ".join(yeni))
    if hata or yukleme_hatasi:
        panel.kb.log("Guncelleme alinamadi, onceki surum aciliyor:", str(hata or yukleme_hatasi)[:200])
    panel.main()


if __name__ == "__main__":
    main()
