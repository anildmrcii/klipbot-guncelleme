"""Editler birbirinden farkli olmali: ayni an iki editte yok, tempolu kisa keser."""
from pathlib import Path
import klipbot as kb


def klip(n, tur="komik"):
    return {"yol": Path(f"{n}.mp4"), "tur": tur, "puan": 9 - n * 0.3, "sure": 30.0, "tepe": 15.0}


for adet, beklenen in ((1, 1), (2, 1), (5, 1), (6, 2), (9, 3), (14, 3)):
    c = kb.cesitle([klip(i) for i in range(adet)], kb.VARSAYILAN)
    adlar = [k["yol"].name for _, s, _ in c for k in s]
    assert len(c) == beklenen and len(adlar) == len(set(adlar)), (adet, adlar)
    assert all(len(s) >= min(3, adet) for _, s, _ in c), (adet, [len(s) for _, s, _ in c])
kesimler = {ad: kb.kesim(s[0], 30.0, 20) for ad, s, _ in kb.cesitle([klip(i) for i in range(9)], kb.VARSAYILAN)}
assert len(set(kesimler.values())) == 3 and kesimler["tempolu"] == (12.5, 17.5), kesimler
assert not any(n.startswith("y_") for t in kb.TARZLAR_ for n in t[1])
print("CESIT TAMAM")
