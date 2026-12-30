"""python3 test_anlar.py — 2 saatlik yayinda 30 belirgin an: hepsi secilir, sayi sinirlanmaz (ekransiz)."""
import numpy as np
import klipbot as kb

rng = np.random.default_rng(1)
db = rng.normal(-30, 0.5, 7200)  # sakin yayin
tepeler = np.linspace(300, 6900, 30).astype(int)
for t in tepeler:
    db[t:t + 3] += 20  # 20 dB'lik ani sesler
bulunan = kb.anlari_sec(db, max(2, (7200 - 0) // 90 + 1))
assert len(bulunan) == 30, len(bulunan)
assert all(min(abs(b - t) for t in tepeler) <= 3 for b in bulunan), bulunan
print("ANLAR TAMAM")
