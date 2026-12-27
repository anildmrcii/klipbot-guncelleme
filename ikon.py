"""Program ikonu (klipbot.ico): oynat ucgeni, ortasindan kurgu kesigi."""
from pathlib import Path
from PIL import Image, ImageDraw

N = 1024
renk = Image.linear_gradient("L").resize((2 * N, 2 * N)).rotate(35).crop((N // 2, N // 2, N // 2 + N, N // 2 + N))
zemin = Image.composite(Image.new("RGB", (N, N), "#c4245e"), Image.new("RGB", (N, N), "#ff7a59"), renk)
maske = Image.new("L", (N, N), 0)
ImageDraw.Draw(maske).rounded_rectangle((32, 32, N - 32, N - 32), 220, fill=255)
ikon = Image.new("RGBA", (N, N))
ikon.paste(zemin, (0, 0), maske)

ucgen = Image.new("L", (N, N), 0)
d = ImageDraw.Draw(ucgen)
kose = [(340, 250), (340, 774), (800, 512)]
d.line(kose + kose[:2], fill=255, width=90, joint="curve")
d.polygon(kose, fill=255)
d.line([(250, 700), (790, 250)], fill=0, width=64)  # kesik
ikon.paste(Image.new("RGBA", (N, N), "white"), (0, 0), ucgen)

kok = Path(__file__).parent
ikon.save(kok / "klipbot.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
