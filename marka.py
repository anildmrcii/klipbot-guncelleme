"""Kanal markasi: yayincinin yukledigi logo ve yazi tasarimindan kose rozeti ve kapanis karti."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ad: (etiket, onerilen olcu)
PARCALAR = {"logo": ("Logo", (1000, 1000)), "yazi": ("Yazı tasarımı", (1200, 300))}


def yukle(klasor, ad, en, boy):
    """Yuklenen tasarim, orani bozulmadan en x boy icine sigdirilmis; yoksa None."""
    yol = Path(klasor) / f"{ad}.png"
    if not yol.exists():
        return None
    g = Image.open(yol).convert("RGBA")
    o = min(en / g.width, boy / g.height)
    return g.resize((max(1, round(g.width * o)), max(1, round(g.height * o))), Image.LANCZOS)


def rozet(klasor):
    """Videonun kosesi: logo ve yazi yan yana, seffaf zemin. Ikisi de yoksa None."""
    p = [g for g in (yukle(klasor, "logo", 110, 110), yukle(klasor, "yazi", 390, 100)) if g]
    if not p:
        return None
    s = Image.new("RGBA", (sum(g.width for g in p) + 12 * (len(p) - 1), max(g.height for g in p)))
    x = 0
    for g in p:
        s.alpha_composite(g, (x, (s.height - g.height) // 2))
        x += g.width + 12
    return s


def kapanis(a, klasor, adresler=True):
    """1080x1920 kapanis karti: logo, yazi tasarimi, yayin adresleri.

    adresler=False: bannerli kapanis icin yalniz logo (yoksa kanal adi), seffaf zemin, icerige kirpili;
    arka plani ve hareketi ffmpeg ekler."""
    s = Image.new("RGBA", (1080, 1920), (11, 13, 18, 255 if adresler else 0))
    d = ImageDraw.Draw(s)

    def ortala(g, y):
        s.alpha_composite(g, (540 - g.width // 2, y - g.height // 2))

    def yazi(boy):
        for f in ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if Path(f).exists():
                return ImageFont.truetype(f, boy)
        return ImageFont.load_default(boy)

    logo, isim = yukle(klasor, "logo", 600, 600), yukle(klasor, "yazi", 900, 280) if adresler else None
    if logo:
        ortala(logo, 700 if isim or not adresler else 850)
    if isim:
        ortala(isim, 1180 if logo else 900)
    elif not logo:  # hicbir sey yuklenmediyse kart bos kalmasin
        d.text((540, 900), a["kanal_adi"][:24], font=yazi(72), fill=(241, 244, 255), anchor="mm")
    for y, metin in ((1450, f"twitch.tv/{a['twitch']}"), (1540, f"kick.com/{a['kick']}")) if adresler else ():
        d.text((540, y), metin, font=yazi(44), fill=(190, 198, 218), anchor="mm")
    return s if adresler else s.crop(s.getbbox())
