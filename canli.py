"""Canli yayini arabellege alir; istendiginde son N saniyeyi klip olarak kaydeder."""
import shutil, subprocess, threading, time
from pathlib import Path

import klipbot as kb

PARCA = 2  # saniye; Twitch/Kick anahtar kare araligi
ADET = 60  # 120 sn geriye kadar


def adres(a, platform):
    """(akis adresi, ffmpeg ag secenekleri); yayin yoksa hata firlatir."""
    import yt_dlp
    url = f"https://www.twitch.tv/{a['twitch']}" if platform == "Twitch" else f"https://kick.com/{a['kick']}"
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "format": "best"}) as y:
        b = y.extract_info(url, download=False)
    bas = "".join(f"{k}: {v}\r\n" for k, v in (b.get("http_headers") or {}).items())
    return b["url"], (["-headers", bas] if bas else [])


class Kayitci:
    def __init__(self, klasor):
        self.klasor = Path(klasor)
        self.surec = None
        self.durum = "kapali"  # kapali | baglaniyor | izliyor
        self.hata = ""
        self.kilit = threading.Lock()

    def baslat(self, kaynak, once=()):
        """kaynak: akis adresi ya da () -> (adres, secenekler)."""
        self.durdur()
        self.durum, self.hata = "baglaniyor", ""
        self.istek = istek = object()

        def calis():
            try:
                kb.araclar_kur()
                url, secenek = kaynak() if callable(kaynak) else (kaynak, list(once))
                if self.istek is not istek:
                    return
                shutil.rmtree(self.klasor, ignore_errors=True)
                self.klasor.mkdir(parents=True, exist_ok=True)
                self.surec = subprocess.Popen(
                    ["ffmpeg", "-v", "error", "-y", *secenek, "-i", url, "-c", "copy", "-f", "segment",
                     "-segment_time", str(PARCA), "-segment_wrap", str(ADET),
                     str(self.klasor / "p%03d.ts")],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=kb.BAYRAK)
                self.durum = "izliyor"
            except Exception as h:
                kb.log("canli yayin acilamadi:", str(h)[:300])
                self.durum = "kapali"
                self.hata = "Yayın açılamadı. Kanal şu an canlı olmayabilir."
        threading.Thread(target=calis, daemon=True).start()

    def yokla(self):
        if self.durum == "izliyor" and self.surec and self.surec.poll() is not None:
            self.durum, self.hata = "kapali", "Yayın bitti ya da bağlantı koptu."
        return self.durum

    def parcalar(self):
        """Tamamlanmis parcalar, eskiden yeniye (en yenisi hala yaziliyor olabilir)."""
        p = sorted((x for x in self.klasor.glob("p*.ts") if x.stat().st_size),  # ffmpeg siradaki bos dosyayi erken acar
                   key=lambda x: x.stat().st_mtime_ns)
        return p[:-1] if self.durum == "izliyor" else p

    def saniye(self):
        return len(self.parcalar()) * PARCA

    def kaydet(self, sn, hedef_klasor):
        with self.kilit:
            parcalar = self.parcalar()[-max(1, round(sn / PARCA)):]
            if not parcalar:
                raise RuntimeError("Arabellekte henüz görüntü yok")
            hedef_klasor = Path(hedef_klasor)
            hedef_klasor.mkdir(parents=True, exist_ok=True)
            hedef = hedef_klasor / f"canli {time.strftime('%Y-%m-%d %H-%M-%S')}.mp4"
            birlesik = self.klasor / "kayit.ts"  # MPEG-TS uc uca eklenebilir
            with open(birlesik, "wb") as f:
                for p in parcalar:
                    f.write(p.read_bytes())
            kb.calistir(["ffmpeg", "-v", "error", "-y", "-i", birlesik, "-c", "copy", "-movflags", "+faststart", hedef])
            birlesik.unlink()
            return hedef

    def durdur(self):
        self.istek = None
        if self.surec and self.surec.poll() is None:
            self.surec.kill()
            self.surec.wait()
        self.surec, self.durum = None, "kapali"
