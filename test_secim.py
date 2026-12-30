"""Yapay zekanin ses/animasyon secimi editte kullaniliyor mu."""
import tempfile
from pathlib import Path
import klipbot as kb

kb.KOK = Path(tempfile.mkdtemp())
for y in ("efektler/turkce_meme/yok artık.mp3", "efektler/paket/meme/sad-trombone.mp3", "efektler/genis/tamam",
          "efektler/genis/x/fail drum loop.ogg", "efektler/genis/x/close.wav", "efektler/paket_animasyon/Ateş topu.mov",
          "efektler/paket_animasyon/Sahne 1.mov"):
    (kb.KOK / y).parent.mkdir(parents=True, exist_ok=True)
    (kb.KOK / y).write_bytes(b"x")
(kb.KOK / "editler").mkdir()

a = dict(kb.VARSAYILAN)
assert kb.ses_sec("yok artık") == "efektler/turkce_meme/yok artık.mp3"
assert kb.ses_sec("basarisiz") == "efektler/paket/meme/sad-trombone.mp3"  # muzik dongusu ve "close" secilmez
assert kb.ses_sec("korna") is None and kb.ses_sec("uydurma") is None
assert list(kb.animasyon_adlari()) == ["Ateş topu"]
assert "yok artık" in kb.paket_sorusu(a) and "Ateş topu" in kb.paket_sorusu(a)
assert kb.paket_sorusu({**a, "vurus_sesi": False, "efekt": False}) == ""

klip = {"yol": Path("k.mp4"), "sure": 30.0, "tepe": 10.0, "tur": "komik", "efektler": [], "ses_sec": "yok artık", "animasyon": "Ateş topu"}
p = kb.plan_kur([klip], {**a, "fragman": False}, 0)[0]
assert p["vses"] == "efektler/turkce_meme/yok artık.mp3", p
assert p["vurus"] == "efektler/paket_animasyon/Ateş topu.mov", p
d = kb.parcalari_dogrula([p], {"k.mp4": klip})[0]
assert (d["vses"], d["vurus"]) == (p["vses"], p["vurus"]), d
p = kb.plan_kur([klip], {**a, "fragman": False, "vurus_sesi": False, "efekt": False}, 0)[0]
assert p["vses"] == "oto" and p["vurus"] == "sade", p
# baglanan klasor: kopyalanmaz, ust klasor adi ("Music") eslesmeyi bozmaz, "oto" sesin yerine gecmez
kb.AYAR_DOSYA = kb.KOK / "ayarlar.json"
dis = Path(tempfile.mkdtemp()) / "Music" / "paket"
for y in ("Big Explosion.wav", "Fast Whoosh.wav", "not.txt"):
    (dis / y).parent.mkdir(parents=True, exist_ok=True)
    (dis / y).write_bytes(b"x")
assert kb.ses_klasoru_bagla(dis.as_posix()) == 2
patlama, whoosh = (dis / "Big Explosion.wav").as_posix(), (dis / "Fast Whoosh.wav").as_posix()
assert patlama in kb.ses_listesi("vurus") and whoosh in kb.ses_listesi("gecis") and whoosh not in kb.ses_listesi("vurus")
assert kb.ses_sec("patlama") == patlama
assert kb.KOK / patlama == Path(patlama)
p = kb.plan_kur([{**klip, "ses_sec": "patlama"}], {**a, "fragman": False}, 0)[0]
assert p["vses"] == patlama, p
assert kb.parcalari_dogrula([p], {"k.mp4": klip})[0]["vses"] == patlama
kb.ses_klasoru_bagla("")
assert patlama not in kb.ses_listesi("vurus")
print("SECIM TAMAM")
