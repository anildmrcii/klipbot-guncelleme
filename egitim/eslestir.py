"""Derleme videosunun (Ragnar'in kurgusu) her parcasini ham yayinda bulur: ses parmak izi ile.

Boylece editorun ham yayindan NEREYI sectigi ve yuzu NEREDE buyuttugu ham yayin zamanina cevrilir.
Model programda ham klip gorur; egitim de ham yayindan yapilinca ayni durumda ogrenir.

Kullanim: python eslestir.py DERLEME.mp4 HAM1.webm [HAM2.webm ...] > eslesme.json
"""
import json, subprocess, sys
from pathlib import Path

import numpy as np

SR, HOP, PENCERE, BANT = 8000, 400, 512, 32  # 50 ms adim
PARCA, ADIM, ESIK = 6.0, 2.0, 0.45           # 6 sn'lik parcalar, 2 sn arayla; benzerlik esigi


def ozellik(yol):
    """log-guc, 32 bant, her bant tum dosyada standartlastirilir (ses duzeyi ve muzik farki azalsin)."""
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(ham, np.int16).astype(np.float32) / 32768
    n = 1 + (len(x) - PENCERE) // HOP
    kare = np.lib.stride_tricks.as_strided(x, (n, PENCERE), (x.strides[0] * HOP, x.strides[0])) * np.hanning(PENCERE)
    guc = np.abs(np.fft.rfft(kare, axis=1)) ** 2
    sinir = np.geomspace(4, guc.shape[1] - 1, BANT + 1).astype(int)  # 60 Hz - 4 kHz, logaritmik
    b = np.stack([guc[:, sinir[i]:max(sinir[i] + 1, sinir[i + 1])].sum(1) for i in range(BANT)], 1)
    b = np.log(b + 1e-6)
    b -= b.mean(1, keepdims=True)  # kare basina: genel ses duzeyini at
    return ((b - b.mean(0)) / (b.std(0) + 1e-6)).astype(np.float32)


class Ham:
    """Bir ham yayinin bant bant FFT'si; bir parcanin en iyi yeri normallestirilmis capraz ilinti ile."""

    def __init__(self, yol):
        self.yol, self.f = Path(yol), ozellik(yol)
        self.n = len(self.f)
        self.boy = 1 << int(np.ceil(np.log2(self.n + int(PARCA * SR / HOP))))
        self.F = np.fft.rfft(self.f, self.boy, axis=0)
        enerji = np.concatenate([[0], np.cumsum((self.f ** 2).sum(1))])
        m = int(PARCA * SR / HOP)
        self.pencere_enerji = np.sqrt(np.maximum(enerji[m:] - enerji[:-m], 1e-6))

    def bul(self, q):
        m = len(q)
        Q = np.fft.rfft(q[::-1], self.boy, axis=0)
        ilinti = np.fft.irfft(self.F * Q, self.boy, axis=0).sum(1)[m - 1:m - 1 + len(self.pencere_enerji)]
        skor = ilinti / (self.pencere_enerji * np.sqrt((q ** 2).sum()) + 1e-6)
        i = int(np.argmax(skor))
        return i * HOP / SR, float(skor[i])


def eslestir(derleme, hamlar):
    d = ozellik(derleme)
    m = int(PARCA * SR / HOP)
    parcalar = []
    for bas in np.arange(0, len(d) * HOP / SR - PARCA, ADIM):
        i = int(bas * SR / HOP)
        q = d[i:i + m]
        if len(q) < m:
            break
        en_iyi = max(((h.yol.stem, *h.bul(q)) for h in hamlar), key=lambda x: x[2])
        parcalar.append({"derleme": round(float(bas), 2), "ham": en_iyi[0], "ham_sn": round(en_iyi[1], 2), "skor": round(en_iyi[2], 3)})
    # ardisik parcalar ayni kaymayi veriyorsa guvenilir: tek tutan parca sans eseri olabilir
    for j, p in enumerate(parcalar):
        kayma = p["ham_sn"] - p["derleme"]
        komsu = [q for q in parcalar[max(0, j - 2):j + 3] if q is not p and q["ham"] == p["ham"]
                 and abs(q["ham_sn"] - q["derleme"] - kayma) < 1.0]
        p["guvenilir"] = p["skor"] >= ESIK and bool(komsu)
    return parcalar


def ham_zamani(parcalar, t):
    """Derlemedeki t saniyesinin ham yayindaki karsiligi (ham adi, saniye) ya da None."""
    aday = [p for p in parcalar if p["guvenilir"] and p["derleme"] <= t < p["derleme"] + PARCA]
    if not aday:
        return None
    p = max(aday, key=lambda p: p["skor"])
    return p["ham"], round(p["ham_sn"] + t - p["derleme"], 2)


if __name__ == "__main__":
    hamlar = [Ham(y) for y in sys.argv[2:]]
    p = eslestir(sys.argv[1], hamlar)
    json.dump({"derleme": Path(sys.argv[1]).name, "parcalar": p, "ham_sure": {h.yol.stem: round(h.n * HOP / SR, 1) for h in hamlar}},
              sys.stdout, ensure_ascii=False)
