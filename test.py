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
assert kb.kesim(c(kurulum=20, patlama=30, cumleler=[(18, 21, "x"), (32, 35, "y")]), 60, 22) == (18, 35.6)
assert kb.kesim(c(patlama=59, tepe=59), 60, 22) == (53, 60)
assert kb.kesim(c(patlama=1, tepe=1), 5, 22) == (0.0, 5)
r = kb.yanit_isle({"tur": "uydurma", "puan": "99", "kurulum": 50, "patlama": 30}, 60, 12)
assert (r["tur"], r["yz"], r["patlama"], r["kurulum"]) == ("bilinmiyor", 10.0, 30, 22)
assert kb.yanit_isle({"patlama": 999}, 60, 12)["patlama"] == 12
kb.puanla(b)
assert b[0]["puan"] > b[1]["puan"]
g_ = kb.grupla([k(1, 1, "CS"), k(1, 2, "CS"), k(1, 3, ""), k(1, 5, "LoL")])
assert list(g_) == ["CS"] and {x["oyun"] for x in g_["CS"]} == {"CS"}, g_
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
assert d == [{"klip": "a.mp4", "bas": 0.0, "son": 20, "hiz": 1.0, "filtre": "", "gecis": "oto", "gses": "oto", "vses": "oto", "yazi": "", "tur": "fail", "vurus": "sade", "yorum": [], "tepki": False, "ses": 150.0}], d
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
v = {"clips": [{"id": "clip_01A", "created_at": "2026-12-27T20:00:00Z"}, {"id": "clip_02B", "created_at": "2026-01-01T00:00:00Z"},
               {"id": "../x", "created_at": "2026-12-27T20:00:00Z"}]}
assert kb.kick_linkleri(v, "wpragnar", 1798000000) == ["https://kick.com/wpragnar/clips/clip_01A"]
assert {kb.klip_kimligi(u) for u in ("https://kick.com/wpragnar/clips/clip_01A", "https://kick.com/wpragnar?clip=clip_01A")} == {"clip_01A"}
assert kb.klip_kimligi("https://www.twitch.tv/wpragnarr/clip/Abc-x_1?filter=clips&range=24hr") == "Abc-x_1"
wav = kb.Path(tempfile.mkdtemp()) / "a.wav"
kb.calistir(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=3", wav])
kok, kb.KOK = kb.KOK, wav.parent
y = kb.ses_ekle(wav.read_bytes(), "../k\u00f6t\u00fc:ad", "gecis", 0.5, 1.2, True)
assert y == "efektler/gecis/k\u00f6t\u00fcad.wav" and abs((kb.KOK / y).stat().st_size - 1.2 * 192000) < 2000, y
g = kb.ses_ekle(wav.read_bytes(), "x", "vurus", 0, 1, False)
assert g == "efektler/gecici/vurus/x.wav" and kb.ses_listesi("vurus") == [g]
for bozuk in ((b"metin", "x", "gecis", 0, 1, True), (wav.read_bytes(), "x", "gecis", 0, 99, True)):
    try:
        kb.ses_ekle(*bozuk)
        raise AssertionError("bozuk ses alindi")
    except ValueError:
        pass
assert kb.ses_listesi("gecis") == [y]
kb.KOK = kok
kok, kb.KOK = kb.KOK, kb.Path(tempfile.mkdtemp())
lut = b"LUT_3D_SIZE 2\n" + b"".join(b"%d %d %d\n" % (x & 1, x >> 1 & 1, x >> 2) for x in range(8))
e = kb.efekt_ekle(lut, "ren+k", ".CUBE", 0, 1, True)
assert e == "efektler/benim/renk.cube" and kb.efekt_listesi() == [e] and kb.efekt_ayari(e)["sure"] == 1
assert kb.parcalari_dogrula([{"klip": "a.mp4", "bas": 0, "son": 5, "vurus": e, "filtre": e}], h)[0]["vurus"] == e
for bozuk in ((b"x", "a", ".cube"), (b"x", "a", ".exe"), (b"x", "a", ".mp4")):
    try:
        kb.efekt_ekle(*bozuk, 0, 1, True)
        raise AssertionError("bozuk efekt alindi")
    except ValueError:
        pass
kb.KOK = kok
import sys, types
kaynak = kb.Path(tempfile.mkdtemp()) / "a.mp4"
kaynak.write_bytes(b"video")
secilen = [str(kaynak.parent / "kopya")]
sys.modules["webview"] = types.SimpleNamespace(SAVE_DIALOG=1, windows=[types.SimpleNamespace(create_file_dialog=lambda *a, **k: secilen[0])])
assert panel.disa_aktar(kaynak).startswith("Kaydedildi") and (kaynak.parent / "kopya.mp4").read_bytes() == b"video"
secilen[0] = None
assert panel.disa_aktar(kaynak) == ""
del sys.modules["webview"]
kb.DURUM["bulunan"] = []
kb.klip_bulundu({"baslik": "x", "kaynak": "Twitch", "yol": kb.Path("/a/1.mp4")})
kb.isle({"yol": kb.Path("/b/1.mp4")}, "kurgulanıyor")
assert kb.DURUM["bulunan"][0]["durum"] == "kurgulanıyor" and kb.DURUM["su_an"] == 0
eski = kb.discord
def kopuk(*a, **k):
    raise ConnectionResetError(10054, "kapatildi")
kb.discord = kopuk
ay = dict(kb.VARSAYILAN, discord_token="a.b.c", kaynak_kanal="1", hedef_kanal="2")
assert kb.discord_klipleri(ay, 0) == ([], []) and kb.discorda_gonder(ay, __file__, "x") is False
kb.discord = eski
# yayin kaydi: kategoriler ve heyecanli anlar
b = {"bolumler": [{"start_time": 0, "end_time": 600, "title": "A"}, {"start_time": 600, "end_time": 900, "title": "B"},
                  {"start_time": 900, "end_time": 1200, "title": "A"}], "sure": 1200, "kategori": ""}
assert kb.kategorilere_ayir(b) == {"A": [(0, 600), (900, 1200)], "B": [(600, 900)]}
assert kb.kategorilere_ayir({"bolumler": [], "sure": 500, "kategori": ""}, "Kick oyunu") == {"Kick oyunu": [(0, 500)]}
ses = [40.0] * 600
ses[100] = ses[130] = 60.0; ses[100] = 62.0; ses[400] = 55.0
assert kb.anlari_sec(ses) == [100, 400] and kb.anlari_sec([40.0] * 300) == []
assert kb.kick_yayinlari([{"video": {"uuid": "kotu"}}], "x") == []
assert kb.adres_sec([{"url": "resim", "vcodec": "none", "ext": "mhtml"}, {"url": "ses", "vcodec": "none", "ext": "mp4"},
                     {"url": "v", "vcodec": "avc1", "height": 1080}]) == ("ses", "v")
# sohbet: cosku puani, aday suzme, gecerli numaralar
sm = [(100 + i % 10, "a", "asdasdas") for i in range(40)]
assert kb.sohbet_puani(sm, 600)[95] > 2 and kb.sohbet_puani(sm, 600)[400] == 0 and kb.sohbet_puani([], 5).tolist() == [0] * 5
assert kb.yorum_adaylari([(5, "Nightbot", "selam"), (6, "a", "!komut"), (7, "b", "bak www.x.com"), (8, "c", "@d oha bu ne"), (99, "e", "gec")], 0, 30) == [[8, "c", "oha bu ne"]]
assert kb.yorum_numaralari([1, 1, "2", 9, 0], 3) == [1, 0] and kb.yorum_numaralari(None, 3) == []
ses = [40.0] * 600
assert kb.anlari_sec(ses, ek=[3.0 if t == 300 else 0 for t in range(600)]) == [300]
# cesitlilik: kullanilmis efekt yeniden gelmez
for _ in range(30):
    s = kb.efekt_sec({"efektler": ["emoji", "donenyuz"]}, "komik", None, av, {"emoji", "donenyuz"}).split("+")
    assert not {"emoji", "donenyuz", "sade"} & set(s), s
    s = kb.efekt_sec({"efektler": ["emoji", "donenyuz"]}, "komik", None, av, {"emoji"}).split("+")
    assert s[0] == "donenyuz" and "emoji" not in s and len(s) == 2, s
d = kb.kayit_klasoru({"baslik": 'CS2: 5v5 / "rank" |?', "kimlik": "v1", "bilgi": {"zaman": 1798400000}})
assert d.parent.name == "KlipBot" and not set('<>:"/\\|?*') & set(d.name) and d.name.endswith("(2026-12-27)"), d.name
import panel, requests, tempfile
from pathlib import Path
_z = io.BytesIO()
with zipfile.ZipFile(_z, "w") as z:
    z.writestr("depo/yz.py", "X = 2\n")
    z.writestr("depo/kotu.py", "X = 3\n")
_eski, requests.get = requests.get, lambda *a, **k: type("C", (), {"content": _z.getvalue(), "raise_for_status": lambda s: None})()
_yedek = Path(tempfile.mkdtemp()) / "yedek"
panel.yedek_guncelle(baslat, _yedek)
requests.get = _eski
assert [p.name for p in _yedek.iterdir()] == ["yz.py"]
def _sahte(arg, **kw):
    if "h264_nvenc" in arg:
        raise RuntimeError("nvidia yok")
_eski, kb.calistir = kb.calistir, _sahte
assert kb.kodlayici()[:2] == ["-c:v", "h264_amf"]
kb.calistir = _eski
_ev, Path.home = Path.home, classmethod(lambda c, _d=Path(tempfile.mkdtemp()): _d)
_k = Path(tempfile.mkdtemp()) / "abc.mp4"
_k.write_bytes(b"x")
kb.klipleri_sakla([{"yol": _k, "oyun": "CS: 2", "baslik": "a/b?"}])
assert [p.name for p in (Path.home() / "Videos/KlipBot/Alinan klipler/CS  2").iterdir()] == ["a b abc.mp4"]
Path.home = _ev
# "Durdur": bir sonraki ilerleme adimi isi keser
kb.DURUM["iptal"] = True
try:
    kb.ilerle(1)
    raise AssertionError("durmadi")
except kb.Iptal:
    kb.DURUM["iptal"] = False
# "Klipleri tara" yayin listesine dokunmaz, yayin kayitlarina bakmaz
_eski = kb.yayinlari_listele, kb.kanallari_listele
kb.yayinlari_listele = lambda a: (_ for _ in ()).throw(AssertionError("yayinlara bakildi"))
kb.kanallari_listele = lambda a, s: ([], [], [])
kb.TARAMA["yayinlar"] = ["eski"]
kb.oyunlari_tara(24, "klip")
assert kb.TARAMA["yayinlar"] == ["eski"] and kb.TARAMA["oyunlar"] == {}
kb.yayinlari_listele, kb.kanallari_listele = _eski
# hareketli banner: yalniz bu kanal icin iner, bozuk yanit kaydedilmez
_eski = kb.KOK, requests.get
kb.KOK = Path(tempfile.mkdtemp())
_a = {"hareketli_banner": True, "twitch": "wpragnarr", "kick": "x"}
_yanit = lambda b: lambda *x, **y: type("R", (), {"content": b, "raise_for_status": lambda s: None})()
requests.get = _yanit(b"<html>")
assert kb.hareketli_banner(_a) is None and not (kb.KOK / "marka/twitch.gif").exists()
requests.get = _yanit(b"GIF89a")
assert kb.hareketli_banner({**_a, "twitch": "baska"}) is None
assert [p.read_bytes() for p in kb.hareketli_banner(_a)] == [b"GIF89a"] * 2
kb.KOK, requests.get = _eski
# arayuz dis adresi beklemez: cevap vermeyen bir font sunucusu butun paneli dondurmustu
import panel
_s = panel.sayfa()
assert "@import" not in _s and all('media="print"' in x for x in __import__("re").findall(r"<link[^>]*https?://[^>]*>", _s))
assert "<script src=\"http" not in _s
# program ici onizleme: hafif kopya bir kez uretilir, asil video degismez; uretilemezse asil oynar
_eski = kb.calistir, kb.kodlayici
_v = Path(tempfile.mkdtemp()) / "e.mp4"; _v.write_bytes(b"asil")
_n = []
kb.kodlayici = lambda: []
kb.calistir = lambda arg, **kw: (_n.append(1), arg[-1].write_bytes(b"kucuk"))
assert kb.onizleme(_v).read_bytes() == b"kucuk" and kb.onizleme(_v).read_bytes() == b"kucuk" and len(_n) == 1 and _v.read_bytes() == b"asil"
_v2 = _v.with_name("f.mp4"); _v2.write_bytes(b"asil")
kb.calistir = lambda arg, **kw: 1 / 0
assert kb.onizleme(_v2) == _v2
kb.calistir, kb.kodlayici = _eski
# hareketli kapanis gercekten uretilir (ffmpeg 8+ boyutu degisen goruntude fade'e takiliyordu)
kb.calistir, kb.kodlayici = _eski
if __import__("shutil").which("ffmpeg"):
    _d = Path(tempfile.mkdtemp())
    for _ad in kb.BANNERLAR:
        kb.calistir(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=200x50:d=0.2", _d / _ad])
    kb.calistir(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=white:s=300x300", "-frames:v", "1", _d / "kapanis.png"])
    kb.kapanis_kur(dict(kb.VARSAYILAN), _d / "son.mp4", ["-c:v", "libx264", "-preset", "ultrafast"])
    assert kb.bilgi(_d / "son.mp4")[1:3] == (1080, 1920)
print("Tum testler gecti")
