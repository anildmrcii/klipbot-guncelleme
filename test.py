"""Hizli kontrol: python test.py"""
import klipbot as kb, panel

a = dict(kb.VARSAYILAN)
m = ("bak https://www.twitch.tv/wpragnarr/clip/Abc-12_x ve https://kick.com/wpragnar/clips/clip_01AB "
     "https://www.twitch.tv/baskasi/clip/Zzz https://kick.com.evil.test/wpragnar/clips/clip_1")
assert kb.klip_linkleri(m, a) == ["https://www.twitch.tv/wpragnarr/clip/Abc-12_x",
                                  "https://kick.com/wpragnar/clips/clip_01AB"]
k = lambda izl, z, oyun="GTA", dosya=False: {"izlenme": izl, "zaman": z, "oyun": oyun, "dosya": dosya}
b = kb.tekrarlari_birlestir([k(5, 100), k(9, 120), k(1, 500), k(0, 101, dosya=True)])
assert [(x["izlenme"], x["kisi"]) for x in b] == [(9, 2), (1, 1), (0, 1)]
assert kb.oyun_adi({"categories": ["Grand Theft Auto VI (GTA)"]}) == "Grand Theft Auto VI"
c = lambda **kw: {"tepe": 30, **kw}
assert kb.kesim(c(kurulum=20, patlama=30), 60, 22) == (20, 33)
assert kb.kesim(c(kurulum=2, patlama=40), 60, 22) == (21, 43)  # uzunsa patlama korunur
assert kb.kesim(c(kurulum=20, patlama=30, cumleler=[(18, 21, "x"), (32, 35, "y")]), 60, 22) == (18, 35)
assert kb.kesim(c(patlama=59, tepe=59), 60, 22) == (53, 60)
assert kb.kesim(c(patlama=1, tepe=1), 5, 22) == (0.0, 5)
r = kb.yanit_isle({"tur": "uydurma", "puan": "99", "kurulum": 50, "patlama": 30}, 60, 12)
assert (r["tur"], r["yz"], r["patlama"], r["kurulum"]) == ("bilinmiyor", 10.0, 30, 22)
assert kb.yanit_isle({"patlama": 999}, 60, 12)["patlama"] == 12
kb.puanla(b)
assert b[0]["puan"] > b[1]["puan"]
assert sum(map(len, kb.grupla([k(1, 1), k(1, 2), k(1, 3), k(1, 4, ""), k(1, 5, "LoL")]).values())) == 5
h = [{"puan": i, "tepe": 30, "sure": 60, "tur": "siradan" if i == 9 else "komik"} for i in range(10)]
assert [x["puan"] for x in kb.sec(h, 36, 22)] == [7, 5, 6, 8]  # ikinci, yukselen, final; siradan yok
d = kb.araliklar(c(patlama=30, cumleler=[(10, 12, "a"), (20, 22, "b")]), 8, 34)
assert d[0][0] == 9.7 and d[-1][1] == 34 and len(d) == 3 and sum(y - x for x, y in d) < 20, d
assert kb.araliklar(c(patlama=30), 8, 34) == [(8, 34)]  # konusma yoksa dokunma
assert kb.araliklar(c(patlama=30, cumleler=[(9, 29, "a")]), 8, 34) == [(8, 34)]
y = panel.ayar_uygula(dict(a, discord_token="x"), {"discord_token": "", "en_uzun": "abc", "kamera": "1,2", "twitch": "a/b"})
assert (y["discord_token"], y["en_uzun"], y["kamera"], y["twitch"]) == ("x", 90, a["kamera"], "wpragnarr")
y = panel.ayar_uygula(dict(a, otomatik=True), {"rozet_yeri": "orta"})
assert (y["otomatik"], y["rozet_yeri"]) == (True, "sag-alt")
assert panel.ayar_uygula(dict(a), {"kutular": "fragman efekt"})["fragman"] is False
kb.AYAR_DOSYA, gercek = kb.KOK / "test_ayar.json", kb.AYAR_DOSYA
assert "KAYDEDİLMEDİ" in panel.ayar_kaydet({"discord_token": "abc.def"})
assert panel.ayar_kaydet({"discord_token": "a.b.c"}) == "" and kb.ayarlar()["discord_token"] == "a.b.c"
kb.AYAR_DOSYA.unlink()
kb.AYAR_DOSYA = gercek
import tempfile, marka
from PIL import Image
with tempfile.TemporaryDirectory() as t:
    assert marka.rozet(t) is None and marka.kapanis(a, t).size == (1080, 1920)
    Image.new("RGBA", (1000, 1000), "red").save(f"{t}/logo.png")
    Image.new("RGBA", (3000, 200), "blue").save(f"{t}/yazi.png")
    assert marka.rozet(t).size == (110 + 12 + 390, 110)
    assert marka.kapanis(a, t).getpixel((540, 700))[:3] == (255, 0, 0)
havuz = {"a.mp4": {"sure": 20, "tur": "fail"}}
d = kb.parcalari_dogrula([{"klip": "../x.mp4", "bas": 0, "son": 5}, {"klip": "a.mp4", "bas": -3, "son": 99, "vurus": "x", "ses": 500}], havuz)
assert d == [{"klip": "a.mp4", "bas": 0.0, "son": 20, "hiz": 1.0, "filtre": "", "gecis": "oto", "gses": "oto", "yazi": "", "tur": "fail", "vurus": "sade", "tepki": False, "ses": 150.0}], d
assert all(kb.vurus_sec("fail", v) != v for v in kb.VURUSLAR["fail"] for _ in range(20))
db = [10.0] * 40
db[8] = db[9] = 30.0
db[30] = 25.0
assert kb.yuksek_anlar(db) == [(1.7, 2.9), (7.2, 8.4)], kb.yuksek_anlar(db)
assert kb.yuksek_anlar(db, [(7, 9)]) == [(7.2, 8.4)]
assert kb.yuksek_anlar([10.0] * 10) == []
assert kb.kural_metni({"kurallar": "  "}) == ""
assert "ucmak komik" in panel.ayar_uygula(dict(a), {"kurallar": " ucmak komik "})["kurallar"]
assert kb.kural_metni({"kurallar": "x" * 9000}).count("x") == 4000
import yz
assert yz.paket_adresi([{"assets": []}, {"assets": [{"name": "llama-b1-bin-win-vulkan-x64.zip", "browser_download_url": "u"}]}]) == "u"
g = yz.istek("soru", [(3.0, b"jpg")])["messages"][0]["content"]
assert [x["type"] for x in g] == ["text", "image_url", "text"] and g[1]["image_url"]["url"].endswith("anBn")
import tempfile
asil, kb.KOK = kb.KOK, kb.Path(tempfile.mkdtemp())
(kb.KOK / "muzik").mkdir()
(kb.KOK / "muzik" / "genel.mp3").write_bytes(b"")
assert kb.muzik_sec(["komik"]).name == "genel.mp3"
(kb.KOK / "muzik" / "komik" / "neseli.mp3").write_bytes(b"")
assert kb.muzik_sec(["komik", "komik", "fail", "kanca"]).name == "neseli.mp3"
assert kb.muzik_sec(["bilinmiyor"]).name == "genel.mp3"
kb.KOK = asil
assert kb.boyut({"bicim": "yatay"}) == (1920, 1080)
assert kb.vurus_sec("komik", None, kb.VURUS_ADLARI[1:]) == "sade"
assert kb.vurus_sec("komik", "kademe", [v for v in kb.VURUS_ADLARI[1:] if v != "kademe"]) == "kademe"
h = {"a.mp4": {"sure": 20}}
import yz
gercek = yz._kur
yz._kur = lambda klasor, bildir: bildir("m.gguf", 1e9, 4e9)
assert kb.model_indir() and kb.DURUM["model"] == "" and kb.DURUM["model_yuzde"] == 25
yz._kur = gercek
m = kb.indirme_metni(yz.MODEL, 1.8e9, 5.7e9, 10e6, 0)
assert "Dosya 2/3" in m and "1.80 / 5.70 GB" in m and "10.0 MB/sn" in m and "8 dk" in m, m
av = kb.VARSAYILAN
assert kb.efekt_sec({"efektler": []}, "komik", None, av) == "sade"
assert kb.efekt_sec({"efektler": ["emoji", "donenyuz"]}, "komik", None, dict(av, fx_emoji=False)) == "donenyuz"
assert kb.efekt_sec({"db": 2}, "komik", None, av) == "sade"
assert kb.yanit_isle({"tur": "komik", "efektler": ["emoji", "uydurma", "emoji", "ayna", "flas"]}, 20, 5)["efektler"] == ["emoji", "ayna"]
u = kb.vurusa_oturt([5.0, 6.3, 4.1], [0, 0.3, 0.04], 0.5, 0.1)
gec = [u[0] - 0.15, u[0] + u[1] - 0.3 - 0.02]
assert all(min((x - 0.1) % 0.5, 0.5 - (x - 0.1) % 0.5) < 0.03 for x in gec) and all(0 <= e - y < 0.5 for e, y in zip([5.0, 6.3, 4.1], u)), u
d = kb.efekt_dagit([{"tur": "kanca", "vurus": "sade"}, {"tur": "komik", "vurus": "sade"}, {"tur": "bilinmiyor", "vurus": "sade"}], kb.VARSAYILAN)
assert d[0]["vurus"] == "sade" and d[1]["vurus"] != "sade" and d[2]["vurus"] not in ("sade", d[1]["vurus"])
q = kb.parcalari_dogrula([{"klip": "a.mp4", "bas": 0, "son": 5, "hiz": 9, "filtre": "x", "gecis": "y", "yazi": "  a   b "}], h)[0]
assert (q["hiz"], q["filtre"], q["gecis"], q["yazi"]) == (1.0, "", "oto", "a b")
assert kb.parcalari_dogrula([{"klip": "a.mp4", "bas": 0, "son": 5, "vurus": "ayna+yok+emoji+ayna"}], h)[0]["vurus"] == "ayna+emoji"
assert kb.parcalari_dogrula([{"klip": "a.mp4", "bas": 0, "son": 5, "vurus": "sade"}], h)[0]["vurus"] == "sade"
assert all(set(v) <= set(kb.VURUS_ADLARI) and all("fx_" + x in kb.VARSAYILAN for x in v) for v in kb.VURUSLAR.values())
assert panel.ayar_uygula(dict(a), {"bicim": "kare"})["bicim"] == a.get("bicim", "dikey")
assert panel.ayar_uygula(dict(a, muzik=True), {"kutular": "muzik"})["muzik"] is False
import baslat, io, zipfile
d = kb.Path(tempfile.mkdtemp())
with zipfile.ZipFile(d / "a.zip", "w") as z:
    z.writestr("repo-main/yz.py", "X = 1\n")
    z.writestr("repo-main/kotu.py", "X = 2\n")
assert baslat.indir((d / "a.zip").as_uri()) == {"yz.py": b"X = 1\n"}
assert baslat.guncelle({"yz.py": b"X = 1\n"}, d / "kod") == ["yz.py"]
assert baslat.guncelle({"yz.py": b"X = 1\n"}, d / "kod") == []
try:
    baslat.guncelle({"yz.py": b"X = (\n"}, d / "kod")
    raise AssertionError("bozuk dosya alindi")
except SyntaxError:
    assert (d / "kod" / "yz.py").read_bytes() == b"X = 1\n"
assert len(kb.GECISLER) == len(set(kb.GECISLER)) and set(kb.GECIS_SESI_ONERI.values()) <= set(kb.GECIS_SESLERI)
assert kb.parcalari_dogrula([{"klip": "a.mp4", "bas": 0, "son": 5, "gses": "pop"}], h)[0]["gses"] == "pop"
print("Tum testler gecti")
