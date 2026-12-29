"""Kesim konunun sonunu birakmaz, ayni an elenir, taramadan sonra edit baslar, teslim yeri dogru."""
import random, tempfile
from pathlib import Path
import klipbot as kb

# gulme/konusma surerken kesmez; konusmanin basina doner
k = {"tur": "komik", "tepe": 30.0, "patlama": 30.0, "kurulum": 24.0,
     "cumleler": [(20.0, 23.5, "a"), (23.8, 26.0, "b"), (31.0, 36.0, "c"), (37.0, 41.0, "d")]}
bas, son = kb.kesim(k, 60.0, 30)
assert bas == 20.0 and son == 42.5, (bas, son)
bas, son = kb.kesim(k, 60.0, 16)  # sinir dar: tepkiye en az 8 sn kalir
assert son >= 38 and son - bas <= 16, (bas, son)

# ayni ses, farkli baslangic = ayni an; farkli ses degil
random.seed(1)
ses = [random.uniform(20, 60) for _ in range(400)]
assert kb.ayni_ses(ses[:250], ses[120:])
assert not kb.ayni_ses(ses[:200], [random.uniform(20, 60) for _ in range(200)])

# Klipleri tara -> edit baslar (yalniz klip bulunduysa)
cagri = []
kb.oyunlari_tara = lambda s, n: kb.TARAMA.update(oyunlar={"x": {}} if s == 24 else {})
kb.calis = lambda s: cagri.append(s)
kb.tara_ve_isle(12); kb.tara_ve_isle(24)
assert cagri == [24], cagri

# Discord yoksa masaustu; bagliysa Discord
T = Path(tempfile.mkdtemp()); v = T / "v.mp4"; v.write_bytes(b"x")
kb.masaustu = lambda: T / "masa"
kb.discorda_gonder = lambda *a: True  # gercek gonderim yok
assert kb.teslim(kb.VARSAYILAN, v, "m") == "masaustu" and (T / "masa" / "KlipBot" / "v.mp4").exists()
assert kb.teslim({**kb.VARSAYILAN, "discord_token": "t", "hedef_kanal": "1"}, v, "m") == "discord"
print("KESIM TAMAM")
