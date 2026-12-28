"""KlipBot penceresi: arayuz yerel sunucudan gelir (yalniz bu bilgisayar)."""
import gzip
import io, json, os, secrets, shutil, sys, threading, time, traceback, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

import klipbot as kb
import marka

PORT = 8765
JETON = secrets.token_urlsafe(16)  # baska sitelerin panele istek atmasini engeller
KILIT = threading.Lock()


def arka_planda(*a, is_=None):
    if not KILIT.acquire(blocking=False):
        return kb.log("Zaten calisiyor")
    kb.DURUM.update(aktif=True, adim=0, yuzde=0, detay="başlıyor", sonuc="", bulunan=[], oyunlar=None, yayinlar=None, bolumler=None, iptal=False)

    def calistir():
        try:
            (is_ or kb.calis)(*a)
        except kb.Iptal:
            kb.bitir("Durduruldu.")
        except Exception as h:
            kb.log(traceback.format_exc()[-1500:])
            kb.bitir(f"HATA ({type(h).__name__}): {str(h)[-500:]}")
        finally:
            kb.DURUM["aktif"] = False
            KILIT.release()
    threading.Thread(target=calistir, daemon=True).start()


def gunluk_oku(adet=15):
    try:
        return (kb.KOK / "klipbot.log").read_text(encoding="utf-8", errors="replace").splitlines()[-adet:]
    except OSError:
        return []


def yayinda_mi(a):
    import yt_dlp
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as y:
            y.extract_info(f"https://www.twitch.tv/{a['twitch']}", download=False)
        return True
    except Exception as h:
        m = str(h).lower()
        return False if ("offline" in m or "not currently live" in m) else None  # None = bilinmiyor


def otomatik_dongu():
    basladi = None
    while True:
        a = kb.ayarlar()
        if a["otomatik"]:
            durum = yayinda_mi(a)
            if durum and not basladi:
                basladi = time.time()
                kb.log("Yayin basladi")
            elif durum is False and basladi:
                saat = int((time.time() - basladi) / 3600) + 2
                basladi = None
                kb.log("Yayin bitti, 10 dakika sonra edit")
                time.sleep(600)
                arka_planda(saat)
        time.sleep(300)


def marka_resmi(ad):
    if ad == "rozet":
        g = marka.rozet(kb.marka_klasoru())
    elif ad == "kapanis":
        g = marka.kapanis(kb.ayarlar(), kb.marka_klasoru()).resize((360, 640))
    elif ad in marka.PARCALAR:
        g = marka.yukle(kb.marka_klasoru(), ad, 600, 240)
    else:
        return None
    if not g:
        return None
    b = io.BytesIO()
    g.save(b, "PNG")
    return b.getvalue()


def ayar_kaydet(f):
    """Ayarlari yazar; yapistirilan anahtar kabul edilmediyse nedenini dondurur."""
    kb.kaydet(ayar_uygula(kb.ayarlar(), f))
    yeni = f.get("discord_token", "").strip()
    if yeni and yeni.count(".") != 2:
        return (f"KAYDEDİLMEDİ: yapıştırdığın {len(yeni)} karakterlik değer bot anahtarı değil. Anahtarda iki nokta "
                "olur; Discord'da Bot sekmesi > Tokeni Sıfırla > Kopyala.")
    return ""


def baglanti_sina(a):
    if not a["discord_token"]:
        return "Bot anahtarı kayıtlı değil. Ayarlar'dan yapıştırıp Kaydet'e bas."
    try:
        r = kb.discord(a, "/users/@me")
        if r.status_code != 200:
            return "Bot anahtarı geçersiz (Discord kabul etmedi)."
        sonuc = ["Bot anahtarı doğru"]
        for ad, etiket in (("kaynak_kanal", "klip kanalı"), ("hedef_kanal", "hedef kanal")):
            if not a[ad].isdigit():
                sonuc.append(f"{etiket} boş")
                continue
            ok = kb.discord(a, f"/channels/{a[ad]}/messages?limit=1").status_code == 200
            sonuc.append(f"{etiket} {'okunuyor' if ok else 'OKUNAMIYOR (bot izni ya da ID)'}")
        return " · ".join(sonuc)
    except Exception as h:
        return "Discord'a ulaşılamadı: " + str(h)[:150]


STIL = """
*{box-sizing:border-box}body{margin:0;background:#101318;color:#e8ebf0;font:13px/1.45 Inter,"Segoe UI",sans-serif}
button,input,select,textarea{font:inherit;color:inherit}#ayar{display:flex;flex-wrap:wrap;gap:24px;align-items:flex-start;max-width:1180px;margin:auto}
#ayar nav{flex:1 1 220px;max-width:260px;display:flex;flex-direction:column;gap:6px;position:sticky;top:0}
#ayar nav button{text-align:left;border:0;background:transparent;border-radius:10px;padding:10px 14px;display:flex;flex-direction:column;gap:2px}
#ayar nav button[aria-pressed=true]{background:#1d3a37;color:#7fe0cb}
#ayar small{display:block;font-size:12px;color:#98a2b3;font-weight:400}
#ayar .icerik{flex:999 1 480px;min-width:0;max-width:860px}
#ayar .bolum{display:flex;flex-direction:column;gap:16px}
#ayar h2{font-size:24px}#ayar h3{margin:0;font-size:15px}
#ayar section{padding:4px 22px;gap:0}
#ayar section>label{flex-direction:row;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px 24px;min-height:64px;padding:8px 0;border-bottom:1px solid #2a303b;color:#e8ecf3}
#ayar section>label:last-of-type{border-bottom:0}
#ayar section>label>span{flex:1 1 220px}
#ayar .twitch b{color:#b98cff}#ayar .kick b{color:#6ee83f}
#ayar section>label>input:not([type=checkbox]),#ayar section>label>select{width:280px;max-width:100%;min-height:42px}
#ayar section>label.dik{flex-direction:column;align-items:stretch;padding:14px 0;border:0}
#ayar section>small{padding-bottom:14px}
#ayar section input[type=checkbox]{appearance:none;width:48px;height:28px;flex:none;margin:0;padding:0;border:0;border-radius:14px;background:#343c49;position:relative;cursor:pointer}
#ayar section input[type=checkbox]::after{content:"";position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:50%;background:#fff}
#ayar section input[type=checkbox]:checked{background:#1f9d86}
#ayar section input[type=checkbox]:checked::after{left:23px}
#ayar #marka{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}
#ayar .bannerlar{display:flex;flex-wrap:wrap;gap:12px;padding:4px 0 16px}
#ayar .bannerlar div{flex:1 1 220px;text-align:center;border-radius:10px;padding:12px;font-size:12px}
#ayar .bannerlar b{display:block;font-size:20px;letter-spacing:3px}
#ayar .tw{background:#9146ff;color:#fff}#ayar .kk{background:#0b0d0c;border:2px solid #53fc18;color:#53fc18}
#ayar .cipler,#ayar .cipler details>div{display:flex;flex-wrap:wrap;gap:8px}
#ayar .cipler details{flex-basis:100%}#ayar .cipler summary{padding:6px 0;cursor:pointer}
#ayar .cipler label{flex-direction:row;align-items:center;position:relative;border:1px solid #333c4a;border-radius:22px;padding:8px 16px;color:#98a2b3;cursor:pointer}
#ayar .cipler label:has(:checked){background:#1d3a37;border-color:#2f7f70;color:#7fe0cb}
#ayar .cipler label:has(:focus-visible){outline:2px solid #4fd1b5}
#ayar .cipler input{position:absolute;opacity:0;width:1px;height:1px}
#ayar .alt{display:flex;justify-content:flex-end;align-items:center;flex-wrap:wrap;gap:12px;margin-top:18px}
[hidden]{display:none!important}
button{min-height:36px;padding:0 14px;border-radius:8px;border:1px solid #353d4b;background:#222833;cursor:pointer;white-space:nowrap}
button:hover:not(:disabled){border-color:#4fd1b5}button:disabled{opacity:.4;cursor:default}
button.ana{background:#4fd1b5;border-color:#4fd1b5;color:#08221c;font-weight:600}button.ikincil{border-color:#4fd1b5;color:#7fe3cd;font-weight:600}
input,select,textarea{width:100%;height:36px;border-radius:8px;border:1px solid #353d4b;background:#101318;padding:0 10px}
textarea{height:auto;padding:8px 10px;resize:vertical}input[type=checkbox]{width:18px;height:18px;flex:none;accent-color:#4fd1b5}
input[type=range]{padding:0;border:0;background:none;accent-color:#4fd1b5}input[type=file]{padding:6px}
label{display:flex;flex-direction:column;gap:4px;color:#9aa4b5}label.yan{flex-direction:row;justify-content:space-between;align-items:center;gap:10px}
h1,h2{font-family:"Space Grotesk",Inter,sans-serif}h1{font-size:24px;margin:0}h2{font-size:15px;margin:0}p{margin:4px 0}a{color:#4fd1b5}
body>header{height:58px;display:flex;align-items:center;gap:10px;padding:0 16px;background:#171b22;border-bottom:1px solid #2a303b}
.logo{font:700 19px "Space Grotesk",sans-serif}.logo b{color:#4fd1b5}
nav.ust{display:flex;gap:2px}nav.ust a{padding:8px 14px;border-radius:8px;color:#e8ebf0;text-decoration:none;border:1px solid transparent}
nav.ust a.secili{background:#222833;border-color:#353d4b}.bos-yer{flex:1}
#editad{overflow:hidden;white-space:nowrap;text-overflow:ellipsis;min-width:0;font-weight:400}
.ekran{height:calc(100vh - 92px);display:flex;flex-direction:column;min-height:0}
.ust-alan{flex:1;display:flex;min-height:0}
.ray{width:80px;flex:none;display:flex;flex-direction:column;gap:4px;padding:8px 6px;background:#171b22;border-right:1px solid #2a303b;overflow:auto}
.ray button{min-height:56px;flex:none;padding:0;border:0;background:none;color:#9aa4b5;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font-size:12px}
.ray button[aria-pressed=true]{background:#21453e;color:#7fe3cd}
.ray svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
aside{width:290px;flex:none;display:flex;flex-direction:column;gap:10px;padding:12px;background:#1b2029;border-right:1px solid #2a303b;overflow:auto;min-height:0}
aside.sag{border:0;border-left:1px solid #2a303b}.sekme,.kliplik{display:flex;flex-direction:column;gap:10px}
aside button{flex:none}.ikili{display:grid;grid-template-columns:1fr 1fr;gap:8px}.ikili>*{min-width:0}
.orta{flex:1;min-width:0;display:flex;flex-direction:column;background:#0b0d11}
.sahne{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;padding:12px}
.sahne video,.sahne img{height:100%;max-width:100%;object-fit:contain;background:#000;border-radius:8px}
.sahne img.yatay{aspect-ratio:16/9;height:auto;width:100%;max-height:100%}
.oynat-cubugu{display:flex;align-items:center;gap:8px;padding:8px 12px;background:#171b22;border-top:1px solid #2a303b}
#sarma{flex:1;min-width:60px;width:auto}#sure{white-space:nowrap;color:#9aa4b5}
.zaman{flex:0 0 262px;background:#171b22;border-top:1px solid #2a303b;padding:8px 12px;display:flex;flex-direction:column;gap:6px;min-height:0}
.arac{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.zaman .arac button{min-height:32px;padding:0 10px}
#zum{width:120px}
.cizgi{flex:1;display:flex;gap:8px;min-height:0}
.iz-adlari{width:70px;flex:none;display:grid;grid-template-rows:26px 26px 1fr 26px;gap:4px;align-items:center;color:#9aa4b5;font-size:12px}
.kaydir{flex:1;min-width:0;overflow-x:auto;overflow-y:hidden}
#izler{width:100%;height:100%;display:grid;grid-template-rows:26px 26px 1fr 26px;gap:4px}
#izler>div{display:flex;gap:3px;min-height:0;min-width:0}
.hucre{min-width:0;display:flex;border:2px solid transparent;padding:0 6px}
.hucre button{flex:1;min-width:0;min-height:0;height:100%;margin:0 -6px;padding:0 6px;overflow:hidden;text-overflow:ellipsis;font-size:11px;text-align:left;border:0;border-radius:6px}
#iz-yazi button{background:#7a4d14}#iz-sohbet button{background:#57307e}#iz-ses button{background:#1f5a63}
#serit button{height:auto;min-height:0;min-width:0;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;
align-items:flex-start;padding:4px 6px;color:#fff;font-weight:600;border:2px solid #353d4b;border-top:5px solid;text-align:left;
background-size:cover;background-position:center;text-shadow:0 1px 3px #000,0 0 6px #000;cursor:grab;position:relative}
#serit button.secili{border-color:#fff}#serit button.isleniyor{outline:3px solid #4fd1b5;outline-offset:-3px}
#serit span{max-width:100%;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}#serit small{font-size:11px;font-weight:400}
#serit .tut{position:absolute;top:0;bottom:0;width:9px;cursor:ew-resize;background:#fff5;touch-action:none}
#serit .tut:hover{background:#4fd1b5}#serit .sol{left:0}#serit .sag{right:0}
#p-vurus details div,.fx-grup{display:grid;grid-template-columns:1fr 1fr;gap:6px 8px;padding:6px 0}
summary{cursor:pointer;padding:4px 0;font-weight:600}#p-vurus label{flex-direction:row;gap:6px;cursor:grab}
#p-yorum{display:flex;flex-direction:column;gap:6px}#p-yorum label{flex-direction:row;align-items:flex-start;gap:6px;font-size:12px}
ul{list-style:none;margin:0;padding:0}
.kart{background:#222833;border:1px solid #353d4b;border-radius:10px;overflow:hidden;color:#e8ebf0}
.kart small{display:block;color:#9aa4b5;font-size:11px}
#havuz{display:grid;grid-template-columns:1fr 1fr;gap:8px}#havuz .kart{display:flex;flex-direction:column;gap:4px;padding-bottom:6px}
#havuz img{width:100%;aspect-ratio:16/10;object-fit:cover}#havuz span{padding:0 8px;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#havuz button{margin:0 8px;min-height:30px}
.soluk{color:#9aa4b5;display:block;font-size:12px}
footer{height:34px;display:flex;align-items:center;gap:12px;padding:0 16px;background:#171b22;border-top:1px solid #2a303b;
font-size:12px;white-space:nowrap;overflow:hidden}
.cubuk{flex:0 0 220px;height:6px;border-radius:3px;background:#2a303b}#cubuk{height:6px;width:0;background:#4fd1b5;border-radius:3px}
.sayfa{height:calc(100vh - 92px);overflow:auto;padding:24px 20px}
.dar{max-width:1100px;margin:0 auto;display:flex;flex-direction:column;gap:16px}
section{background:#1b2029;border:1px solid #2a303b;border-radius:14px;padding:16px;display:flex;flex-direction:column;gap:12px}
#yayinlar,#klipler{display:flex;flex-direction:column;gap:12px}
.kayit{background:#1b2029;border:1px solid #2a303b;border-radius:14px;padding:16px;display:flex;flex-direction:column;gap:10px}
button.yayin{display:flex;align-items:center;gap:16px;padding:8px;text-align:left;white-space:normal;background:none;border:0}
button.yayin:disabled{opacity:1}button.yayin img{width:192px;flex:none;aspect-ratio:16/9;object-fit:cover;border-radius:8px}
.gorsel{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:8px;background:linear-gradient(160deg,#35506b,#1d2b3a)}
.kategoriler{display:flex;flex-wrap:wrap;gap:8px}
.klipizgara{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.klipizgara .kart .gorsel{border-radius:0}.klipizgara .kart div{display:flex;gap:10px;align-items:center;padding:10px}
#s-islem .ic-islem{display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap}
#s-islem .adim-kutu{width:320px}#s-islem .bulunan-kutu{flex:1;min-width:320px}
#adimlar{display:flex;flex-direction:column;gap:8px;color:#6f7889}#adimlar .bitti{color:#7fe3cd}#adimlar .simdi{color:#fff;font-weight:600}
#islem-iz{height:8px;border-radius:4px;background:#2a303b;overflow:hidden}#islem-cubuk{height:100%;width:0;background:#4fd1b5}
#bulunanlar{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px}
#bulunanlar img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}#bulunanlar span{display:block;padding:8px 10px;overflow:hidden}
#bulunanlar .simdi{border-color:#4fd1b5}
#liste,#bitenliste{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
#liste li,#bitenliste li{background:#1b2029;border:1px solid #2a303b;border-radius:14px;padding:12px;display:flex;flex-direction:column;gap:8px}
#bitenliste video{width:100%;height:380px;object-fit:contain;background:#000;border-radius:8px}
#liste .kapak{width:100%;aspect-ratio:1;object-fit:cover;background:#000;border-radius:8px}
.izgara{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px;max-width:1200px;margin:auto;align-items:start}
.izgara .genis{grid-column:1/-1}
.ornek{height:110px;border:1px dashed #353d4b;border-radius:8px;display:flex;align-items:center;justify-content:center;padding:8px;background:#222833}
.ornek img{max-width:100%;max-height:100%}
#indirme{position:fixed;left:50%;bottom:48px;transform:translateX(-50%);width:min(720px,92vw);z-index:9;background:#171b22;
border:2px solid #4fd1b5;border-radius:12px;padding:14px 16px;box-shadow:0 8px 30px #000a;display:flex;flex-direction:column;gap:8px}
#indirme .iz{height:18px;border-radius:9px;background:#2a303b;overflow:hidden}
#ind-cubuk{height:100%;width:0;background:#4fd1b5}#indirme .bas{display:flex;justify-content:space-between;font-weight:600;font-size:15px}
dialog{background:#171b22;color:inherit;border:1px solid #353d4b;border-radius:14px;width:min(440px,92vw);padding:18px}
#sor-metin{white-space:pre-line;overflow-wrap:anywhere}#sor-adim{list-style:none;margin:0;padding:0}#sor-cubuk{width:100%;accent-color:#4fd1b5}
.sor-dugme{display:flex;justify-content:flex-end;gap:10px}
dialog::backdrop{background:#000a}dialog form{display:flex;flex-direction:column;gap:10px}
#oyunlar{display:flex;flex-direction:column;gap:6px;max-height:60vh;overflow:auto}
pre{white-space:pre-wrap;font-size:11px;color:#9aa4b5;margin:0}
"""

GOVDE = """
<header><span class="logo">Klip<b>Bot</b></span><nav class="ust" aria-label="Çalışma alanı"><a href="#kurgu">Kurgu</a><a href="#editler">Projeler</a>
<a href="#bitenler">Biten editler</a>
<a href="#islem">İşlem</a>
<a href="#ayarlar">Ayarlar</a></nav><strong id="editad" class="soluk"></strong><span class="bos-yer"></span>
<label class="yan" style="gap:8px">Aralık<select id="saat" style="width:130px"><option value="24">Son 24 saat</option>
<option value="168">Son 7 gün</option><option value="720">Son 30 gün</option></select></label>
<button class="ikincil" id="kliptara" title="Yalnız izleyicilerin aldığı klipleri listeler">Klipleri tara</button>
<button class="ikincil" id="olustur" title="Yayın kayıtlarını ve kategorilerini listeler">Yayınları tara</button>
<button class="ana" id="videoyap">Videoyu oluştur</button></header>

<dialog id="sor" aria-labelledby="sor-metin"><form method="dialog"><strong id="sor-metin"></strong>
<ul id="sor-adim" role="status"></ul><progress id="sor-cubuk" aria-label="Yükleme sürüyor"></progress>
<div class="sor-dugme"><button value="">İptal</button><button class="ana" value="evet">Tamam</button></div></form></dialog>
<dialog id="sesd" aria-labelledby="sesbaslik"><form method="dialog"><strong id="sesbaslik">Ses ya da efekt içe aktar</strong>
<label>Dosya<input type="file" id="ses-dosya" accept="audio/*,video/mp4,video/quicktime,video/webm,image/gif,image/png,image/jpeg,.cube,.3dl"></label><audio id="ses-onizle" controls></audio>
<label>Ne olarak eklensin<select id="ses-tur"><option value="gecis">Geçiş sesi (bu klibe girerken)</option><option value="vurus">Vuruş sesi (patlama anında)</option><option value="efekt">Görsel efekt (.cube, yeşil ekran, GIF, PNG)</option></select></label>
<label>Başlangıç (saniye)<input type="number" id="ses-bas" min="0" step="0.1" value="0"></label>
<label>Uzunluk (saniye, en fazla 10)<input type="number" id="ses-sure" min="0.1" max="10" step="0.1" value="1"></label>
<div class="arac"><button type="button" id="ses-dinle">Seçili kısmı dinle</button><button type="button" id="ses-aktar" class="ana">İçe aktar</button><button>Vazgeç</button></div>
</form></dialog>

<dialog id="oyund" aria-labelledby="oyunbaslik"><form method="dialog"><strong id="oyunbaslik"></strong>
<div id="oyunlar"></div><button>Vazgeç</button></form></dialog>

<div id="indirme" role="status" hidden><div class="bas"><span>Yapay zeka indiriliyor (bir kere)</span><span id="ind-yuzde"></span></div>
<div class="iz"><div id="ind-cubuk"></div></div><span id="ind-metin"></span>
<span class="soluk">Programı küçültebilirsin ama kapatma. Kapatırsan kaldığı yerden devam eder.</span></div>

<div class="ekran" id="s-kurgu"><div class="ust-alan">
<nav class="ray" aria-label="Araçlar"><button type="button" data-sekme="klip"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 5h18v14H3zM10 9l5 3-5 3z"/></svg>Klipler</button><button type="button" data-sekme="efekt"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 3l2 7 7 2-7 2-2 7-2-7-7-2 7-2z"/></svg>Efektler</button><button type="button" data-sekme="gecis"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 5h7v14H3zM14 5h7v14h-7zM8 12h8"/></svg>Geçişler</button><button type="button" data-sekme="yazi"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 6h14M12 6v13"/></svg>Yazı</button><button type="button" data-sekme="ses"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M9 18V5l11-2v13M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0M20 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0"/></svg>Sesler</button></nav>
<aside aria-label="Kütüphane">
<div class="sekme" id="t-klip"><h2>Klip havuzu</h2><textarea id="linkler" rows="3" aria-label="Klip linkleri" placeholder="Klip linkleri (her satıra bir tane)"></textarea>
<button type="button" class="ana" id="linkekle">Linkleri ekle</button><span class="soluk" id="linkdurum" role="status">Twitch ya da Kick klip linklerini yaz, "Linkleri ekle"ye bas.</span><ul id="havuz"></ul></div>
<div class="sekme" id="t-efekt"><h2>Vuruş efektleri</h2><p class="soluk klipsiz">Uygulamak için Projeler'den bir edit aç ve zaman çizgisinden klip seç.</p><div class="kliplik"><small class="soluk">Seçili klip için işaretle ya da zaman çizgisindeki klibin üstüne sürükle.</small>
<input id="p-ara" type="search" placeholder="Efekt ara (ör. neon, oha, ayna)" aria-label="Efekt ara">
<div id="p-vurus"><details open><summary>Temel</summary><div><label><input type="checkbox" value="tekrar">Yavaş çekim tekrar</label><label><input type="checkbox" value="kademe">Sert yakınlaşma</label><label><input type="checkbox" value="parazit">Parazit</label><label><input type="checkbox" value="sarsinti">Sarsıntı</label><label><input type="checkbox" value="buyutec">Büyüteç</label><label><input type="checkbox" value="donenyuz">Dönen yüz</label><label><input type="checkbox" value="emoji">Emoji</label><label><input type="checkbox" value="renkbar">Renk barları</label><label><input type="checkbox" value="negatif">Negatif flaş</label><label><input type="checkbox" value="ayna">Ayna</label><label><input type="checkbox" value="yavaszum">Yavaş zum</label><label><input type="checkbox" value="donme">Sallanan kamera</label><label><input type="checkbox" value="bulanik">Bulanık patlama</label><label><input type="checkbox" value="piksel">Pikselleşme</label><label><input type="checkbox" value="siyahbeyaz">Siyah beyaz an</label><label><input type="checkbox" value="kirmizi">Kırmızı ekran</label><label><input type="checkbox" value="vinyet">Kararan kenarlar</label><label><input type="checkbox" value="cizgi">Çizgi film kenarı</label><label><input type="checkbox" value="flas">Çakar flaş</label></div></details><!--efekt--></div></div></div>
<div class="sekme" id="t-gecis"><h2>Geçişler</h2><p class="soluk klipsiz">Uygulamak için Projeler'den bir edit aç ve zaman çizgisinden klip seç.</p><div class="kliplik"><label>Bu klibe geçiş<select id="p-gecis"><option value="oto">Otomatik</option><option value="kes">Düz kesme</option><!--gecisler--></select></label>
<label>Geçiş sesi<select id="p-gses"><option value="oto">Geçişe uygun (otomatik)</option><option value="yok">Sessiz</option><!--sesler--></select></label></div></div>
<div class="sekme" id="t-yazi"><h2>Yazı ve sohbet</h2><p class="soluk klipsiz">Uygulamak için Projeler'den bir edit aç ve zaman çizgisinden klip seç.</p><div class="kliplik"><label>Ekrana yazı<input id="p-yazi" maxlength="60" placeholder="boşsa otomatik"></label>
<div id="p-yorum"></div></div></div>
<div class="sekme" id="t-ses"><h2>Sesler</h2><p class="soluk klipsiz">Uygulamak için Projeler'den bir edit aç ve zaman çizgisinden klip seç.</p><div class="kliplik"><label>Vuruş sesi<select id="p-vses"><option value="oto">Otomatik</option><option value="yok">Sessiz</option></select></label></div>
<button type="button" id="sesac">Kendi ses / efektini ekle…</button></div>
</aside>
<main class="orta"><div class="sahne"><video id="oynatici" controls preload="metadata"></video><img id="kare" alt="Seçili klipten kare" hidden></div>
<div class="oynat-cubugu"><button id="geri5" aria-label="5 saniye geri">« 5</button><button class="ana" id="izle">▶ Oynat</button><button id="ileri5" aria-label="5 saniye ileri">5 »</button><button id="durdur">■ Durdur</button><input id="sarma" type="range" min="0" value="0" step="0.1" aria-label="Videoda ilerle"><span id="sure">0:00 / 0:00</span></div></main>
<aside class="sag" aria-label="Seçili klip">
<div class="kliplik" id="ozellik"><h2 id="p-ad"></h2><span class="soluk" id="p-neden"></span>
<label>Hız<select id="p-hiz"><option value="0.5">0.5x ağır çekim</option><option value="0.75">0.75x</option><option value="1">Normal</option><option value="1.25">1.25x</option><option value="1.5">1.5x</option><option value="2">2x hızlı</option></select></label>
<label>Renk filtresi<select id="p-filtre"><option value="">Yok</option><option value="sb">Siyah beyaz</option><option value="sinematik">Sinematik</option><option value="canli">Canlı</option><option value="sicak">Sıcak</option><option value="soguk">Soğuk</option><option value="vhs">VHS</option></select></label>
<label>Ses düzeyi<input id="p-ses" type="range" min="0" max="150"></label>
<label class="yan">Yüz tepkisi<input id="p-tepki" type="checkbox"></label>
<div class="ikili"><label>Başlangıç (sn)<input id="p-bas" type="number" min="0" step="0.5"></label>
<label>Bitiş (sn)<input id="p-son" type="number" min="1" step="0.5"></label></div>
<button type="button" id="klipizle">▶ Seçili kısmı izle</button>
<label>Bölme noktası<input id="p-kes" type="range" step="0.1"></label>
<button id="haric">Bu klibi bir daha kullanma</button></div>
<h2>Video</h2><button id="aktar">Bilgisayara kaydet</button><button id="gonder">Discord'a gönder</button>
<div class="ikili"><button id="oynatac">Oynatıcıda aç</button><button id="klasorac">Klasörde göster</button></div>
<button id="kaydet">Yeni sürüm olarak kaydet</button>
<details><summary>Kayıtlar</summary><pre id="gunluk"></pre></details></aside></div>
<div class="zaman"><div class="arac"><button id="gerial">↶ Geri al</button><button id="bol">Böl</button><button id="cogalt">Çoğalt</button><button id="cikar">Sil</button><button id="sola">Öne al</button><button id="saga">Sona al</button><button id="dagit">Efektleri otomatik dağıt</button>
<span class="soluk" id="toplam"></span><span class="bos-yer"></span><label class="yan">Yakınlaştır<input id="zum" type="range" min="100" max="400" value="100"></label></div>
<div class="cizgi"><div class="iz-adlari"><span>Yazı</span><span>Sohbet</span><span>Video</span><span>Efekt sesi</span></div>
<div class="kaydir"><div id="izler"><div id="iz-yazi"></div><div id="iz-sohbet"></div><div id="serit"></div><div id="iz-ses"></div></div></div></div></div></div>

<div class="sayfa" id="s-yayin" hidden><div class="dar"><h1>Hangi yayından, hangi oyun?</h1>
<p class="soluk">Kategoriye tıklayınca heyecanlı anlar kesilir ve edit hazırlanır.</p><p id="yayin-durum" role="status">Başlamak için "Yayınları tara"ya bas.</p><div id="yayinlar"></div></div></div>

<div class="sayfa" id="s-klip" hidden><div class="dar"><h1>Alınan klipler</h1>
<p class="soluk">Yalnız izleyicilerin aldığı klipler taranır; yayın kayıtlarına bakılmaz.</p><p id="klip-durum" role="status">Başlamak için "Klipleri tara"ya bas.</p><div id="klipler"></div></div></div>

<div class="sayfa" id="s-islem" hidden><div class="ic-islem">
<section class="adim-kutu"><h2 id="islem-baslik" role="status">Süren bir iş yok</h2><ul id="adimlar"></ul>
<div id="islem-iz"><div id="islem-cubuk"></div></div><span class="soluk" id="islem-yuzde"></span><button type="button" id="iptal" hidden>Durdur</button></section>
<section class="bulunan-kutu"><h2>Bulunan anlar</h2><ul id="bulunanlar"></ul></section></div></div>

<div class="sayfa" id="s-editler" hidden><div class="dar"><h1>Projeler</h1>
<p class="soluk">Her edit klipleri, sırası ve kesim noktalarıyla saklanır. Düzenleme yeni sürüm olur; eskisi silinmez.</p><ul id="liste"></ul></div></div>

<div class="sayfa" id="s-bitenler" hidden><div class="dar"><h1>Biten editler</h1>
<p class="soluk">En son biten en üstte. Oynatmak için videoya bas.</p><ul id="bitenliste"></ul></div></div>
<div class="sayfa" id="s-ayarlar" hidden><form id="ayar" novalidate>
<input type="hidden" name="kutular" value="hareketli_banner fragman efekt otomatik oto_gonder muzik gecis gecis_sesi vurus_sesi kamera_zoom yuz_tepkisi kanca_yazi sohbet_goster fx_tekrar fx_kademe fx_parazit fx_sarsinti fx_buyutec fx_donenyuz fx_emoji fx_renkbar fx_negatif fx_ayna fx_yavaszum fx_donme fx_bulanik fx_piksel fx_siyahbeyaz fx_kirmizi fx_vinyet fx_cizgi fx_flas <!--kutular-->">
<nav aria-label="Ayar bölümleri"><button type="button" data-bolum="kanal" aria-pressed="false">Kanallar ve Discord<small>Twitch, Kick, bot</small></button><button type="button" data-bolum="video" aria-pressed="false">Video<small>Biçim, süre, kurgu</small></button><button type="button" data-bolum="marka" aria-pressed="false">Marka<small>Logo ve bannerlar</small></button><button type="button" data-bolum="ses" aria-pressed="false">Ses ve geçiş<small>Müzik, ses efekti</small></button><button type="button" data-bolum="efekt" aria-pressed="false">Efektler<small>Vuruş efektleri</small></button><button type="button" data-bolum="yz" aria-pressed="false">Yapay zekâ<small>Seçim kuralların</small></button></nav>
<div class="icerik">
<div class="bolum" data-b="kanal">
<h2>Kanallar ve Discord</h2>
<section>
<label><span class="twitch"><b>Twitch kanalı</b><small>Klip ve yayınlar buradan alınır</small></span><input name="twitch"></label>
<label><span class="kick"><b>Kick kanalı</b><small>Klip ve yayınlar buradan alınır</small></span><input name="kick"></label>
<label><span><b>Yayın bitince otomatik edit</b><small>Yayın kapanınca kurgu kendiliğinden başlar</small></span><input type="checkbox" name="otomatik"></label>
</section>
<section>
<label><span><b>Bot anahtarı</b></span><input name="discord_token" type="password" autocomplete="new-password"></label>
<label><span><b>Klip kanalı ID</b><small>İzleyici kliplerinin paylaşıldığı Discord kanalı</small></span><input name="kaynak_kanal"></label>
<label><span><b>Editlerin gideceği kanal ID</b></span><input name="hedef_kanal"></label>
<label><span><b>Yayın sonu editini Discord'a gönder</b><small>Elle hazırladığın editler senin göndermeni bekler</small></span><input type="checkbox" name="oto_gonder"></label>
</section>
</div>
<div class="bolum" data-b="video">
<h2>Video</h2>
<section>
<label><span><b>Biçim</b></span><select name="bicim"><option value="dikey">Dikey (Shorts, TikTok)</option><option value="yatay">Yatay (YouTube 16:9)</option></select></label>
<label><span><b>En uzun edit (saniye)</b></span><input name="en_uzun" type="number"></label>
<label><span><b>Bir klipten en fazla (saniye)</b></span><input name="klip_parca" type="number"></label>
<label><span><b>Kamera yeri</b><small>x, y, en, boy oranı; boşsa kamera kutusu yok</small></span><input name="kamera"></label>
<label><span><b>Dosya sınırı (MB)</b><small>Discord yükleme sınırın</small></span><input name="boyut_mb" type="number"></label>
</section>
<section>
<label><span><b>Yüz tepkisi tam ekran</b></span><input type="checkbox" name="yuz_tepkisi"></label>
<label><span><b>Tepkide yayıncıya yakınlaş</b></span><input type="checkbox" name="kamera_zoom"></label>
<label><span><b>Sohbet yorumlarını göster</b></span><input type="checkbox" name="sohbet_goster"></label>
<label><span><b>Ekran yazısı (kanca)</b></span><input type="checkbox" name="kanca_yazi"></label>
<label><span><b>Başa kısa fragman</b></span><input type="checkbox" name="fragman"></label>
</section>
</div>
<div class="bolum" data-b="marka">
<h2>Marka</h2>
<div id="marka"></div>
<section>
<label><span><b>Videoda köşe yeri</b><small>Klip üstündeki logo ve yazı</small></span><select name="rozet_yeri"><option value="sag-alt">Sağ alt</option><option value="sol-alt">Sol alt</option><option value="sag-ust">Sağ üst</option><option value="sol-ust">Sol üst</option></select></label>
<label><span><b>Video sonunda Twitch ve Kick bannerları</b><small>Hareketli; yalnız wpragnarr kanalında</small></span><input type="checkbox" name="hareketli_banner"></label>
<div class="bannerlar" aria-hidden="true"><div class="tw"><b>WPRAGNARR</b>twitch.tv/wpragnarr</div><div class="kk"><b>WPRAGNARR</b>kick.com/wpragnar</div></div>
</section>
</div>
<div class="bolum" data-b="ses">
<h2>Ses ve geçiş</h2>
<section>
<label><span><b>Arka plan müziği</b><small>Yalnız muzik klasörüne koyduğun dosyalar</small></span><input type="checkbox" name="muzik"></label>
<label><span><b>Müzik sesi (1-100)</b></span><input name="muzik_ses" type="number" min="1" max="100"></label>
<label><span><b>Geçiş efekti</b></span><input type="checkbox" name="gecis"></label>
<label><span><b>Geçiş sesi</b></span><input type="checkbox" name="gecis_sesi"></label>
<label><span><b>Vuruş sesi</b><small>Patlama, vuuş</small></span><input type="checkbox" name="vurus_sesi"></label>
</section>
<span class="soluk">Kendi dosyaların: müzik <b>muzik/komik, fail, gergin, aksiyon</b>; ses <b>efektler/gecis</b> ve <b>efektler/ses</b>; video <b>marka/intro.mp4</b> ve <b>marka/outro.mp4</b> (abone ol).</span>
</div>
<div class="bolum" data-b="efekt">
<h2>Efektler</h2>
<section>
<label><span><b>Vuruş efektleri</b><small>Kapalıysa klipler sade kurgulanır</small></span><input type="checkbox" name="efekt"></label>
</section>
<h3>Otomatik kurguda kullanılacaklar</h3>
<div class="cipler">
<label class="yan">Yavaş çekim tekrar<input type="checkbox" name="fx_tekrar"></label>
<label class="yan">Sert yakınlaşma<input type="checkbox" name="fx_kademe"></label>
<label class="yan">Parazit<input type="checkbox" name="fx_parazit"></label>
<label class="yan">Sarsıntı<input type="checkbox" name="fx_sarsinti"></label>
<label class="yan">Büyüteç<input type="checkbox" name="fx_buyutec"></label>
<label class="yan">Dönen yüz<input type="checkbox" name="fx_donenyuz"></label>
<label class="yan">Emoji<input type="checkbox" name="fx_emoji"></label>
<label class="yan">Renk barları<input type="checkbox" name="fx_renkbar"></label>
<label class="yan">Negatif flaş<input type="checkbox" name="fx_negatif"></label>
<label class="yan">Ayna<input type="checkbox" name="fx_ayna"></label>
<label class="yan">Yavaş zum<input type="checkbox" name="fx_yavaszum"></label>
<label class="yan">Sallanan kamera<input type="checkbox" name="fx_donme"></label>
<label class="yan">Bulanık patlama<input type="checkbox" name="fx_bulanik"></label>
<label class="yan">Pikselleşme<input type="checkbox" name="fx_piksel"></label>
<label class="yan">Siyah beyaz an<input type="checkbox" name="fx_siyahbeyaz"></label>
<label class="yan">Kırmızı ekran<input type="checkbox" name="fx_kirmizi"></label>
<label class="yan">Kararan kenarlar<input type="checkbox" name="fx_vinyet"></label>
<label class="yan">Çizgi film kenarı<input type="checkbox" name="fx_cizgi"></label>
<label class="yan">Çakar flaş<input type="checkbox" name="fx_flas"></label>
<!--fx-->
</div>
</div>
<div class="bolum" data-b="yz">
<h2>Yapay zekâ kuralları</h2>
<section>
<label class="dik"><b>Neyi komik ya da klipe değer buluyorsun, neyi istemiyorsun?</b><textarea name="kurallar" rows="8" maxlength="4000"
placeholder="Örnek: Arabayla uçmak komiktir. Menüde beklemek alınmaz. Küfürlü tepki patlama anıdır."></textarea></label>
<small class="soluk">Yapay zekâ bunu konuşma dökümünü değerlendirirken okur.</small>
</section>
</div>
<div class="alt"><span id="sinasonuc" role="status"></span><button type="button" id="sina">Kaydet ve sına</button><button class="ana">Kaydet</button></div>
</div></form></div>

<footer><span role="status" id="durum">Hazır</span><div class="cubuk"><div id="cubuk"></div></div><span id="yuzde">0%</span>
<span class="bos-yer"></span><span id="discord"></span></footer>
"""

BETIK = r"""
const $ = id => document.getElementById(id);
const RENK = {komik:'#F5D565', fail:'#FFAE7F', gergin:'#C3A8FF', aksiyon:'#7CC7FF', kanca:'#B9BEC8'};
let veri, ad = '', proje = null, sec = 0, gecmis = [], kirli = false, calisiyordu = false;
const el = (tip, metin, ek = {}) => Object.assign(document.createElement(tip), {textContent: metin ?? '', ...ek});
const kare = (klip, t) => '/kare/' + encodeURIComponent(klip) + '?t=' + t;

let sira = Promise.resolve();  // ayni anda tek pencere; ikincisi sirasini bekler
function pencere(isle) { const p = sira.then(isle); sira = p.catch(() => {}); return p; }
function sorAc(metin, evet, iptal) {
  const d = $('sor'), [hayirB, evetB] = d.querySelectorAll('button');
  $('sor-metin').textContent = metin; $('sor-adim').replaceChildren(); $('sor-cubuk').hidden = true;
  hayirB.hidden = !iptal; evetB.hidden = false; evetB.textContent = evet;
  d.returnValue = ''; d.showModal(); evetB.focus();
  return new Promise(bitti => d.addEventListener('close', () => bitti(d.returnValue === 'evet'), {once: true}));
}
const sor = (metin, evet = 'Tamam') => pencere(() => sorAc(metin, evet, true));
const bildir = metin => pencere(() => sorAc(metin, 'Tamam', false));
// sor -> yukleniyor -> sonuc: uc asama da ayni pencerede gorunur
const discordaGonder = (dosya, soru) => pencere(async () => {
  if (!await sorAc(soru, "Discord'a gönder", true)) return;
  const d = $('sor'), dugmeler = d.querySelectorAll('button'), tut = e => e.preventDefault();
  const adimlar = (...a) => $('sor-adim').replaceChildren(...a.map(x => el('li', x)));
  const basla = Date.now(), yaz = () => adimlar('✓ Video hazır', "● Discord'a yükleniyor… " + Math.round((Date.now() - basla) / 1000) + ' sn', '○ Gönderildi');
  $('sor-metin').textContent = dosya; $('sor-cubuk').hidden = false; dugmeler.forEach(b => b.hidden = true); yaz();
  d.addEventListener('cancel', tut); d.showModal();
  const sayac = setInterval(yaz, 1000);
  let mesaj = '';
  try { mesaj = (await gonder('/gonder', {ad: dosya})).mesaj || ''; }
  catch (e) { mesaj = 'Gönderilemedi: KlipBot yanıt vermedi.'; }
  clearInterval(sayac);
  const tamam = mesaj === "Discord'a gönderildi.";
  adimlar('✓ Video hazır', (tamam ? '✓' : '✗') + " Discord'a yükleme", tamam ? '✓ Gönderildi' : '✗ Gönderilemedi');
  $('sor-metin').textContent = mesaj; $('sor-cubuk').hidden = true; dugmeler[1].hidden = false; dugmeler[1].textContent = 'Kapat';
  d.removeEventListener('cancel', tut);
  if (!d.open) d.showModal();  // iki kez Esc pencereyi yine de kapatabilir; sira takilmasin
  await new Promise(bitti => d.addEventListener('close', bitti, {once: true}));
});

async function gonder(yol, alanlar = {}) {
  const g = alanlar instanceof URLSearchParams ? alanlar : new URLSearchParams(alanlar);
  g.set('jeton', JETON);
  const r = await fetch(yol, {method: 'POST', body: g});
  if (!r.ok) { bildir('İşlem yapılamadı. KlipBot\'u kapatıp yeniden aç.'); return {}; }
  return r.json();
}
for (const olay of ['loadstart', 'loadedmetadata', 'canplay', 'playing', 'stalled', 'error']) $('oynatici').addEventListener(olay, () => {
  const v = $('oynatici');
  gonder('/iz', {m: olay + ' hazir=' + v.readyState + ' ag=' + v.networkState + (v.error ? ' hata=' + v.error.code + ' ' + v.error.message : '') +
    ' h264=' + v.canPlayType('video/mp4; codecs="avc1.64002A, mp4a.40.2"')});
});
const SAYFALAR = ['kurgu', 'yayin', 'klip', 'islem', 'editler', 'bitenler', 'ayarlar'];
function sekme(ad_) {
  for (const b of document.querySelectorAll('.ray button')) b.setAttribute('aria-pressed', b.dataset.sekme === ad_);
  for (const x of document.querySelectorAll('.sekme')) x.hidden = x.id !== 't-' + ad_;
}
for (const b of document.querySelectorAll('.ray button')) b.onclick = () => sekme(b.dataset.sekme);
function sayfaSec() {
  const s = SAYFALAR.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'kurgu';
  for (const x of SAYFALAR) $('s-' + x).hidden = x !== s;
  $('videoyap').hidden = s !== 'kurgu';
  if (s !== 'bitenler') for (const v of $('bitenliste').querySelectorAll('video')) v.pause();
  document.querySelectorAll('nav a').forEach(a => a.classList.toggle('secili', a.hash === '#' + s));
}
addEventListener('hashchange', sayfaSec);

let oncekiler = null;
async function yukle(acilacak) {
  veri = await (await fetch('/veri', {cache: 'no-store'})).json();
  sesSecenek();
  $('discord').textContent = veri.token_var ? 'Discord: anahtar kayıtlı' : 'Discord: anahtar bekliyor';
  const f = $('ayar');
  for (const [k, v] of Object.entries(veri.ayar)) {
    const x = f.elements[k]; if (!x) continue;
    if (x.type === 'checkbox') x.checked = v; else x.value = v;
  }
  f.elements.discord_token.value = '';
  f.elements.discord_token.placeholder = veri.token_var ? 'kayıtlı (değiştirmek için yaz)' : 'Bot sekmesindeki Token';
  $('saat').value = [24, 168, 720].includes(veri.ayar.saat) ? veri.ayar.saat : 24;
  markaCiz(); listeCiz(); bitenCiz();
  // acilista bos gelir; yalniz acik edit ya da bu oturumda yeni olusturulan yuklenir
  const hedef = veri.editler.find(x => x.ad === acilacak) || (oncekiler && veri.editler.find(x => !oncekiler.has(x.ad)));
  if (hedef) await ac(hedef.ad); else { ad = ''; proje = null; $('oynatici').removeAttribute('src'); $('oynatici').load(); videoGoster(); ciz(); }
}
function markaCiz() {
  $('marka').replaceChildren(...[['logo', 'Logo 1000 × 1000'], ['yazi', 'Yazı tasarımı 1200 × 300']].map(([p, etiket]) => {
    const kutu = el('div'), ornek = el('div', veri.marka[p] ? '' : etiket, {className: 'ornek'});
    if (veri.marka[p]) ornek.append(el('img', '', {src: '/marka/' + p + '.png?v=' + Date.now(), alt: etiket}));
    const dosya = el('input', '', {type: 'file', accept: 'image/png,image/jpeg,image/webp', ariaLabel: etiket + ' yükle'});
    dosya.onchange = async () => {
      if (!dosya.files[0]) return;
      const r = await fetch('/yukle/' + p, {method: 'POST', headers: {'X-Jeton': JETON}, body: dosya.files[0]});
      if (r.ok) yukle(ad); else bildir('Yüklenemedi: PNG, JPG ya da WEBP olmalı, en fazla 5 MB.');
    };
    kutu.append(ornek, dosya);
    if (veri.marka[p]) kutu.append(el('button', 'Kaldır', {type: 'button', onclick: async () => { await gonder('/kaldir', {ad: p}); yukle(ad); }}));
    return kutu;
  }));
}
const klipSira = klip => Object.keys(proje.havuz).indexOf(klip);
const klipRengi = klip => 'hsl(' + (klipSira(klip) * 67) % 360 + ' 75% 60%)';
// baslik yalnizca bir kimlik numarasiysa "Klip 3" gibi goster
const klipAdi = klip => { const b = proje.havuz[klip].baslik; return /^(\d+|clip_\w+)$/.test(b) ? 'Klip ' + (klipSira(klip) + 1) : b; };
const efektAdi = v => { const c = $('p-vurus').querySelector('input[value="' + v + '"]'); return c ? c.parentElement.textContent : v; };
$('p-ara').oninput = () => {
  const q = $('p-ara').value.toLocaleLowerCase('tr');
  for (const d of $('p-vurus').querySelectorAll('details')) {
    let var_ = false;
    for (const l of d.querySelectorAll('label')) { l.style.display = l.textContent.toLocaleLowerCase('tr').includes(q) ? '' : 'none'; var_ = var_ || !l.style.display; }
    d.hidden = !var_; d.open = q ? true : d === $('p-vurus').querySelector('details');
  }
};
for (const l of $('p-vurus').querySelectorAll('label')) { l.draggable = true; l.ondragstart = e => e.dataTransfer.setData('text/plain', 'fx:' + l.firstChild.value); }
function listeCiz() {
  $('liste').replaceChildren(...veri.editler.map(x => {
    const li = el('li'), dugmeler = el('div', '', {className: 'arac'});
    dugmeler.append(el('button', x.proje ? 'Aç' : 'İzle', {className: 'ana', onclick: async () => {
      if (kirli && !await sor('Kaydedilmemiş değişiklik silinsin mi?')) return;
      await ac(x.ad); location.hash = 'kurgu'; }}));
    if (x.video) dugmeler.append(el('button', 'Bilgisayara kaydet', {onclick: async () => { const r = await gonder('/aktar', {ad: x.ad}); if (r.mesaj) bildir(r.mesaj); }}));
    li.append(el('img', '', {src: '/kapak/' + encodeURIComponent(x.ad) + '?v=' + x.zaman, alt: '', loading: 'lazy', className: 'kapak'}),
      el('strong', x.oyun || x.ad, {title: x.ad}), el('span', [tarih(x),
      x.sure ? x.sure + ' sn' : '', x.video ? '' : 'video henüz oluşturulmadı'].filter(Boolean).join(' · '), {className: 'soluk'}), dugmeler);
    return li;
  }));
  if (!veri.editler.length) $('liste').append(el('li', 'Henüz proje yok. Yayınları ya da klipleri tara.'));
}
const tarih = x => new Date(x.zaman * 1000).toLocaleString('tr-TR', {day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit'});
let bitenAnahtar;
function bitenCiz() {
  const bitenler = veri.editler.filter(x => x.video), anahtar = JSON.stringify(bitenler);
  if (anahtar === bitenAnahtar) return;  // liste degismediyse oynayan video basa sarmasin
  bitenAnahtar = anahtar;
  $('bitenliste').replaceChildren(...bitenler.map(x => {
    const li = el('li'), dugmeler = el('div', '', {className: 'arac'});
    const v = el('video', '', {controls: true, preload: 'none', poster: '/kapak/' + encodeURIComponent(x.ad) + '?v=' + x.zaman,
      src: '/edit/' + encodeURIComponent(x.ad + '.mp4') + '?v=' + x.zaman});
    v.onplay = () => { for (const d of $('bitenliste').querySelectorAll('video')) if (d !== v) d.pause(); };
    dugmeler.append(el('button', 'Bilgisayara kaydet', {className: 'ana', onclick: async () => { const r = await gonder('/aktar', {ad: x.ad}); if (r.mesaj) bildir(r.mesaj); }}),
      el('button', "Discord'a gönder", {onclick: () => discordaGonder(x.ad + '.mp4', x.ad + ' Discord kanalına gönderilsin mi?')}));
    li.append(v, el('strong', x.oyun || x.ad, {title: x.ad}), el('span', [tarih(x), x.sure ? x.sure + ' sn' : ''].filter(Boolean).join(' · '), {className: 'soluk'}), dugmeler);
    return li;
  }));
  if (!bitenler.length) $('bitenliste').append(el('li', 'Henüz biten edit yok.'));
}
async function ac(yeni) {
  ad = yeni; sec = 0; gecmis = []; kirli = false;
  const x = veri.editler.find(e => e.ad === ad);
  proje = x.proje ? await (await fetch('/proje?ad=' + encodeURIComponent(ad))).json() : null;
  const v = $('oynatici');
  if (x.video) v.src = '/edit/' + encodeURIComponent(ad + '.mp4') + '?v=' + x.zaman; else v.removeAttribute('src');
  videoGoster(); ciz();
}
function videoGoster() { $('oynatici').hidden = false; $('kare').hidden = true; }
function ciz() {
  const x = veri.editler.find(e => e.ad === ad);
  $('editad').textContent = ad ? ad + (kirli ? ' · kaydedilmedi' : '') : '';
  const p = proje ? proje.parcalar : [], s = p[sec];
  const toplam = p.reduce((t, k) => t + k.son - k.bas, 0);
  $('toplam').textContent = proje ? 'yaklaşık ' + Math.round(toplam) + ' sn' : 'Zaman çizgisi boş';
  const iz = (id, tab, yazi) => $(id).replaceChildren(...p.map((k, i) => {
    const m = yazi(k), h = el('div', '', {className: 'hucre'});
    h.style.flex = (k.son - k.bas) + ' 1 0';
    if (m) h.append(el('button', m, {title: m, onclick: () => { sec = i; sekme(tab); kareGoster(); ciz(); }}));
    return h;
  }));
  const sesAdi = v => !v || v === 'oto' ? 'otomatik' : v === 'yok' ? '' : ($('p-vses').querySelector('option[value="' + v + '"]') || $('p-gses').querySelector('option[value="' + v + '"]') || {textContent: 'ses'}).textContent;
  iz('iz-yazi', 'yazi', k => k.yazi || '');
  iz('iz-sohbet', 'yazi', k => (k.yorum || []).map(n => ((proje.havuz[k.klip].sohbet || [])[n] || [])[2]).filter(Boolean).join(' · '));
  iz('iz-ses', 'ses', k => k.vurus === 'sade' ? '' : sesAdi(k.vses));
  $('serit').replaceChildren(...p.map((k, i) => {
    const b = el('button', '', {className: i === sec ? 'secili' : '', onclick: () => { sec = i; kareGoster(); ciz(); }});
    b.draggable = true;  // surukle birak ile sira degistirme
    b.ondragstart = e => e.dataTransfer.setData('text/plain', i);
    b.ondragover = e => e.preventDefault();
    b.ondrop = e => {
      e.preventDefault();
      const veriden = e.dataTransfer.getData('text/plain'), eski = Number(veriden);
      if (veriden.startsWith('fx:')) {  // efekt klibin ustune birakildi
        const v = veriden.slice(3), var_ = k.vurus.split('+').filter(x => x !== 'sade');
        if (!var_.includes(v)) degistir(() => { k.vurus = [...var_, v].join('+'); sec = i; });
        return;
      }
      if (veriden === '' || !p[eski] || eski === i) return;
      degistir(() => { p.splice(i, 0, ...p.splice(eski, 1)); sec = i; });
    };
    b.style.flex = (k.son - k.bas) + ' 1 0';
    b.style.backgroundImage = 'linear-gradient(#0006,#0009),url("' + kare(k.klip, Math.round(proje.havuz[k.klip].tepe || 0)) + '")';
    b.style.borderTopColor = klipRengi(k.klip);
    const efektler = k.vurus.split('+').filter(v => v !== 'sade').map(efektAdi).join(', ');
    b.title = (i + 1) + '. ' + klipAdi(k.klip) + (efektler ? ' — ' + efektler : ' — efektsiz');
    b.append(el('span', (i + 1) + '. ' + (k.tur === 'kanca' ? 'Fragman · ' : '') + klipAdi(k.klip)),
      el('small', efektler || 'efektsiz'), el('small', (k.son - k.bas).toFixed(1) + ' sn', {className: 'uzun'}));
    for (const [yan, alan] of [['sol', 'bas'], ['sag', 'son']]) b.append(el('i', '', {className: 'tut ' + yan,
      title: alan === 'bas' ? 'Başlangıcı sürükle' : 'Bitişi sürükle', onpointerdown: e => kenarCek(e, b, i, alan)}));
    return b;
  }));
  $('havuz').replaceChildren(...Object.entries(proje ? proje.havuz : {}).map(([klip, m]) => {
    const li = el('li', '', {className: 'kart'}), yazi = el('span', klipAdi(klip));
    li.style.borderTop = '3px solid ' + klipRengi(klip);
    yazi.append(el('small', [m.kaynak, m.tur].filter(Boolean).join(' · ')));
    li.append(el('img', '', {src: kare(klip, Math.round(m.tepe || 0)), alt: ''}), yazi, el('button', 'Ekle', {onclick: () => degistir(() => {
      const bas = Math.max(0, (m.patlama ?? m.tepe) - 6);
      const acik = [...$('p-vurus').querySelectorAll('input')].map(c => c.value).filter(v => veri.ayar['fx_' + v]);
      const vurus = acik[Math.floor(Math.random() * acik.length)] || 'sade';
      proje.parcalar.push({klip, bas, son: Math.min(m.sure, bas + 9), tur: m.tur || 'bilinmiyor', vurus, tepki: false, ses: 100});
      sec = proje.parcalar.length - 1; })}));
    return li;
  }));
  // kutuphane (efekt, gecis, yazi, ses) klip secili degilken de gorunur, yalnizca pasiftir; sagdaki klip ayari gizlenir
  for (const x of document.querySelectorAll('.kliplik')) {
    const kutuphane = !!x.closest('.sekme');
    x.hidden = !kutuphane && !s;
    if (kutuphane) for (const c of x.querySelectorAll('input:not(#p-ara),select')) c.disabled = !s;
  }
  for (const x of document.querySelectorAll('.klipsiz')) x.hidden = !!s;
  if (s) {
    const m = proje.havuz[s.klip];
    $('p-ad').textContent = (sec + 1) + '. ' + klipAdi(s.klip); $('p-neden').textContent = m.neden || '';
    for (const [id, deger] of [['p-bas', s.bas], ['p-son', s.son], ['p-ses', s.ses]]) $(id).value = deger;
    $('p-tepki').checked = s.tepki;
    $('p-yorum').replaceChildren(...(m.sohbet || []).length ? [el('span', 'Sohbet yorumları (editte görünür, en fazla 3)'), ...m.sohbet.map(([, kim, metin], n) => {
      const l = el('label', '', {className: 'yorum'}), c = el('input', '', {type: 'checkbox', checked: (s.yorum || []).includes(n), onchange: () => {
        const eski = s.yorum || [], yeni = c.checked ? [...eski, n].slice(-3) : eski.filter(x => x !== n);
        degistir(() => { proje.parcalar[sec].yorum = yeni; });
      }});
      l.append(c, document.createTextNode(kim + ': ' + metin));
      return l;
    })] : []);
    $('p-hiz').value = s.hiz || 1; $('p-filtre').value = s.filtre || ''; $('p-yazi').value = s.yazi || ''; $('p-gecis').value = s.gecis || 'oto'; sesSecenek(); $('p-gses').value = s.gses || 'oto'; $('p-vses').value = s.vses || 'oto';
    Object.assign($('p-kes'), {min: s.bas, max: s.son}); $('p-kes').value = (s.bas + s.son) / 2;
    for (const c of $('p-vurus').querySelectorAll('input')) c.checked = s.vurus.split('+').includes(c.value);
  }
  $('sola').disabled = !s || sec === 0; $('saga').disabled = !s || sec === p.length - 1;
  $('bol').disabled = $('cogalt').disabled = !s; $('cikar').disabled = p.length < 2; $('gerial').disabled = !gecmis.length;
  $('kaydet').disabled = !kirli; $('videoyap').disabled = $('dagit').disabled = !proje;
  $('aktar').disabled = $('oynatac').disabled = $('klasorac').disabled = !x || !x.video;
  $('gonder').disabled = !x || !x.video || kirli; $('izle').disabled = !x || !x.video;
}
function kenarCek(e, b, i, alan) {
  e.preventDefault(); e.stopPropagation();
  const s = proje.parcalar[i], sure = proje.havuz[s.klip].sure, ilk = s[alan], x0 = e.clientX, kol = e.target;
  let yeni = ilk;
  sec = i; b.draggable = false; kol.setPointerCapture(e.pointerId);
  kol.onpointermove = o => {
    let t = Math.round((ilk + (o.clientX - x0) * 0.05) * 2) / 2;  // 20 piksel = 1 sn
    t = alan === 'bas' ? Math.max(0, Math.min(t, s.son - 1)) : Math.min(sure, Math.max(t, s.bas + 1));
    if (t === yeni) return;
    yeni = t;
    b.querySelector('.uzun').textContent = (alan === 'bas' ? s.son - t : t - s.bas).toFixed(1) + ' sn';
    kareGoster(); $('kare').src = kare(s.klip, alan === 'bas' ? t : t - .1);
  };
  kol.onpointerup = () => { b.draggable = true; if (yeni !== ilk) degistir(() => { s[alan] = yeni; }); else ciz(); };
}
function kareGoster() {
  const s = proje.parcalar[sec];
  $('oynatici').pause(); $('oynatici').hidden = true; $('kare').hidden = false;
  $('kare').className = 'yatay'; $('kare').src = kare(s.klip, s.bas);
}
function degistir(is_) {
  gecmis.push(JSON.stringify(proje.parcalar)); is_(); kirli = true; ciz();
}
for (const [id, alan] of [['p-bas', 'bas'], ['p-son', 'son'], ['p-ses', 'ses'], ['p-tepki', 'tepki'], ['p-hiz', 'hiz'], ['p-filtre', 'filtre'], ['p-yazi', 'yazi'], ['p-gecis', 'gecis'], ['p-gses', 'gses'], ['p-vses', 'vses']]) {
  $(id).onchange = () => {
    degistir(() => {
      const s = proje.parcalar[sec], sure = proje.havuz[s.klip].sure;
      if (alan === 'tepki') s.tepki = $(id).checked;
      else if (['filtre', 'yazi', 'gecis', 'gses', 'vses'].includes(alan)) s[alan] = $(id).value;
      else s[alan] = Number($(id).value);
      s.bas = Math.max(0, Math.min(s.bas, sure - 1)); s.son = Math.max(s.bas + 1, Math.min(s.son, sure));
    });
    if (alan === 'bas' || alan === 'son') { kareGoster(); if (alan === 'son') $('kare').src = kare(proje.parcalar[sec].klip, proje.parcalar[sec].son - .1); }
  };
}
$('p-vurus').onchange = () => degistir(() => {
  proje.parcalar[sec].vurus = [...$('p-vurus').querySelectorAll('input:checked')].map(c => c.value).join('+') || 'sade';
});
$('p-kes').oninput = () => { kareGoster(); $('kare').src = kare(proje.parcalar[sec].klip, Number($('p-kes').value)); };
$('bol').onclick = () => {
  const s = proje.parcalar[sec], t = Number($('p-kes').value);
  if (t - s.bas < 1 || s.son - t < 1) return bildir('Her iki parça da en az 1 saniye olmalı.');
  degistir(() => { proje.parcalar.splice(sec, 1, {...s, son: t}, {...s, bas: t, gecis: 'kes'}); });
};
$('cogalt').onclick = () => degistir(() => { proje.parcalar.splice(sec + 1, 0, {...proje.parcalar[sec]}); sec++; });
const dosyaAc = async ne => { const r = await gonder('/ac', {ad, ne}); if (r.mesaj) bildir(r.mesaj); };
$('oynatac').onclick = () => dosyaAc('oynat'); $('klasorac').onclick = () => dosyaAc('klasor');
$('dagit').onclick = async () => {
  const r = await gonder('/dagit', {ad, parcalar: JSON.stringify(proje.parcalar)});
  if (r.parcalar) degistir(() => { proje.parcalar = r.parcalar; }); else bildir(r.mesaj || 'Dağıtılamadı.');
};
const tasi = yon => degistir(() => { const p = proje.parcalar; [p[sec], p[sec + yon]] = [p[sec + yon], p[sec]]; sec += yon; });
$('sola').onclick = () => tasi(-1); $('saga').onclick = () => tasi(1);
$('cikar').onclick = () => degistir(() => { proje.parcalar.splice(sec, 1); sec = 0; });
$('gerial').onclick = () => { proje.parcalar = JSON.parse(gecmis.pop()); sec = Math.min(sec, proje.parcalar.length - 1); kirli = gecmis.length > 0; ciz(); };
const oynatici = $('oynatici'), dk = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
for (const olay of ['timeupdate', 'durationchange', 'play', 'pause', 'emptied']) oynatici.addEventListener(olay, () => {
  const sure = oynatici.duration || 0;
  $('sarma').max = sure; $('sarma').value = oynatici.currentTime;
  $('sure').textContent = dk(oynatici.currentTime) + ' / ' + dk(sure);
  $('izle').textContent = oynatici.paused ? '▶ Oynat' : '❚❚ Duraklat';
});
$('sarma').oninput = () => { videoGoster(); oynatici.currentTime = +$('sarma').value; };
$('geri5').onclick = () => { videoGoster(); oynatici.currentTime -= 5; };
$('ileri5').onclick = () => { videoGoster(); oynatici.currentTime += 5; };
$('durdur').onclick = () => { oynatici.pause(); oynatici.currentTime = 0; };
$('izle').onclick = () => {
  if (!oynatici.hidden && !oynatici.paused) return oynatici.pause();
  if (!oynatici.hidden && (oynatici.getAttribute('src') || '').startsWith('/klip/')) oynatici.removeAttribute('src');  // klip onizlemesinden edite don
  const x = veri.editler.find(e => e.ad === ad), v = $('oynatici'), src = '/edit/' + encodeURIComponent(ad + '.mp4') + '?v=' + x.zaman;
  if (v.getAttribute('src') !== src) v.src = src;
  videoGoster(); v.play();
};
$('klipizle').onclick = () => {
  const s = proje.parcalar[sec], v = $('oynatici');
  videoGoster(); v.src = '/klip/' + encodeURIComponent(s.klip) + '#t=' + s.bas + ',' + s.son; v.play();
};
async function kaydet() {
  if (!kirli) return ad;
  const r = await gonder('/kaydet', {ad, parcalar: JSON.stringify(proje.parcalar)});
  if (!r.ad) { bildir(r.mesaj || 'Kaydedilemedi.'); return ''; }
  kirli = false; await yukle(r.ad); return r.ad;
}
$('kaydet').onclick = kaydet;
$('aktar').onclick = async () => {
  if (kirli && !await sor('Kaydedilmemiş değişiklikler bu videoda yok. Son oluşturulan video kaydedilsin mi?')) return;
  const r = await gonder('/aktar', {ad});
  if (r.mesaj) bildir(r.mesaj);
};
$('videoyap').onclick = async () => { const yeni = await kaydet(); if (yeni) { await gonder('/olustur', {ad: yeni}); calisiyordu = true; } };
async function baslat(linkler, oyun, yayin, secili) {
  if (kirli && !await sor('Kaydedilmemiş değişiklik silinsin mi?')) return;
  $('olustur').disabled = $('kliptara').disabled = true; if (linkler) $('linkler').value = '';
  oncekiler = new Set(veri.editler.map(x => x.ad));
  await gonder('/calis', yayin ? {yayin: yayin.yayin, kategori: yayin.kategori} : oyun === undefined ? {saat: $('saat').value, linkler} : {saat: $('saat').value, oyun, ...(secili ? {secili} : {})});
  kirli = false; ad = ''; proje = null; gecmis = []; ciz(); calisiyordu = isleniyor = true; canliSon = ''; $('bulunanlar').replaceChildren(); location.hash = 'islem';
}
let bolumBekliyor = false, secimBekliyor = '', isleniyor = false;
async function tara(ne) {
  if ($('olustur').disabled) return bildir('Süren bir iş var; bitmesini bekle ya da durdur.');
  $('olustur').disabled = $('kliptara').disabled = true; secimBekliyor = ne; location.hash = ne;
  $(ne === 'klip' ? 'klipler' : 'yayinlar').replaceChildren();
  $(ne + '-durum').textContent = 'Taranıyor…';
  await gonder('/calis', {saat: $('saat').value, ne});
}
$('olustur').onclick = () => tara('yayin');
$('kliptara').onclick = () => tara('klip');
$('iptal').onclick = () => gonder('/durdur');
const sureYaz = s => s >= 3600 ? Math.floor(s / 3600) + ' sa ' + Math.floor(s % 3600 / 60) + ' dk' : Math.round(s / 60) + ' dk';
function kategoriSor(b) {
  $('oyunbaslik').textContent = b.baslik + ': hangi kategori?';
  $('oyunlar').replaceChildren(...b.kategoriler.map(([k, s]) => el('button', k + ' — ' + sureYaz(s),
    {type: 'button', onclick: () => { $('oyund').close(); baslat('', undefined, {yayin: b.yayin, kategori: k}); }})));
  $('oyund').showModal();
}
function yayinDugmesi(y, i) {
  const kutu = el('div', '', {className: 'kayit'});
  const b = el('button', '', {type: 'button', className: 'yayin', disabled: y.kategoriler.length > 0, onclick: async () => {
    $('oyund').close(); $('olustur').disabled = true; bolumBekliyor = true; calisiyordu = true;
    await gonder('/calis', {yayin: i});
  }});
  if (y.gorsel.startsWith('https://')) b.append(el('img', '', {src: y.gorsel, alt: '', referrerPolicy: 'no-referrer'}));
  const gun = y.tarih ? new Date(y.tarih * 1000).toLocaleString('tr-TR', {day: 'numeric', month: 'long', weekday: 'long', hour: '2-digit', minute: '2-digit'}) : '';
  b.append(el('span', [gun, y.sure ? sureYaz(y.sure) : '', y.kaynak + ' · ' + y.baslik].filter(Boolean).join(' · ')));
  const secenek = el('div', '', {className: 'kategoriler'});
  secenek.append(...y.kategoriler.map(([k, s]) => el('button', k + ' — ' + sureYaz(s),
    {type: 'button', onclick: () => { $('oyund').close(); baslat('', undefined, {yayin: i, kategori: k}); }})));
  kutu.append(b, secenek);
  return kutu;
}
const resimli = (src, sinif = 'gorsel') => String(src).startsWith('https://') ? el('img', '', {src, alt: '', referrerPolicy: 'no-referrer', loading: 'lazy', className: sinif}) : el('span', '', {className: sinif});
function klipGrubu([oyun, n, , klipler]) {
  const bolum = el('section'), bas = el('div', '', {className: 'arac'}), izgara = el('div', '', {className: 'klipizgara'});
  const kutular = klipler.map((k, i) => {
    const kart = el('label', '', {className: 'kart'}), c = el('input', '', {type: 'checkbox', checked: true, value: i}), alt = el('span', k.baslik);
    alt.append(el('small', oyun || 'kategori bilinmiyor'), el('small', [k.kim, k.izlenme != null ? k.izlenme + ' izlenme' : ''].filter(Boolean).join(' · ')));
    const satir = el('div'); satir.append(c, alt); kart.append(resimli(k.gorsel), satir); izgara.append(kart);
    return c;
  });
  const yap = el('button', 'Bu kliplerden edit yap', {className: 'ana', type: 'button', onclick: () => {
    const secili = kutular.filter(c => c.checked).map(c => c.value);
    if (!secili.length) return bildir('En az bir klip işaretle.');
    baslat('', oyun, undefined, secili.length < kutular.length ? secili.join(',') : '');
  }});
  bas.append(el('h2', (oyun || 'Oyunu bilinmeyen (Discord)') + ' · ' + n + ' klip'), el('span', '', {className: 'bos-yer'}), yap);
  bolum.append(bas, izgara);
  return bolum;
}
function taramaCiz(ne, d) {
  const liste = ne === 'klip' ? (d.oyunlar || []).map(klipGrubu) : (d.yayinlar || []).map(yayinDugmesi);
  $(ne === 'klip' ? 'klipler' : 'yayinlar').replaceChildren(...liste);
  $(ne + '-durum').textContent = liste.length ? d.sonuc : (d.sonuc || 'Bir şey bulunamadı.');
}
function sesSecenek() {
  const dosyaAdi = y => y.split('/').pop().replace(/\.[^.]+$/, '') + (y.includes('/gecici/') ? ' (geçici)' : '');
  $('p-vurus').querySelector('details.benim')?.remove();
  if (veri.efektler.length) {
    const d = el('details', '', {className: 'benim', open: true}), kutu = el('div', '');
    kutu.append(...veri.efektler.map(y => {
      const l = el('label', '', {draggable: true, ondragstart: e => e.dataTransfer.setData('text/plain', 'fx:' + y)});
      l.append(el('input', '', {type: 'checkbox', value: y}), dosyaAdi(y)); return l;
    }));
    d.append(el('summary', 'Benim efektlerim'), kutu); $('p-vurus').prepend(d);
  }
  $('p-filtre').querySelector('optgroup.benim')?.remove();
  const lut = veri.efektler.filter(y => /\.(cube|3dl)$/i.test(y));
  if (lut.length) { const g = el('optgroup', '', {label: 'Benim renklerim', className: 'benim'}); g.append(...lut.map(y => el('option', dosyaAdi(y), {value: y}))); $('p-filtre').append(g); }
  for (const [id, tur] of [['p-gses', 'gecis'], ['p-vses', 'vurus']]) {
    $(id).querySelector('optgroup.benim')?.remove();
    const g = el('optgroup', '', {label: 'Benim seslerim', className: 'benim'});
    g.append(...veri.sesler[tur].map(y => el('option', y.split('/').pop().slice(0, -4) + (y.includes('/gecici/') ? ' (geçici)' : ''), {value: y})));
    if (g.children.length) $(id).append(g);
  }
}
$('sesac').onclick = () => $('sesd').showModal();
$('ses-dosya').onchange = () => {
  const d = $('ses-dosya').files[0];
  if (!d) return;
  $('ses-tur').value = /\.(cube|3dl|gif|png|jpe?g|mov|webm|mp4)$/i.test(d.name) ? 'efekt' : ($('ses-tur').value === 'efekt' ? 'gecis' : $('ses-tur').value);
  $('ses-sure').value = 1.5;
  URL.revokeObjectURL($('ses-onizle').src); $('ses-onizle').src = URL.createObjectURL(d); $('ses-bas').value = 0;
  $('ses-onizle').onloadedmetadata = () => { $('ses-sure').value = Math.min(10, Math.max(0.1, Math.floor($('ses-onizle').duration * 10) / 10 || 1)); };
};
let durdur = 0;
$('ses-dinle').onclick = () => {
  const o = $('ses-onizle'); clearTimeout(durdur); o.currentTime = Number($('ses-bas').value); o.play();
  durdur = setTimeout(() => o.pause(), Number($('ses-sure').value) * 1000);
};
$('ses-aktar').onclick = async () => {
  const d = $('ses-dosya').files[0];
  if (!d) return bildir('Önce bir ses dosyası seç.');
  $('ses-onizle').pause();
  const tur = $('ses-tur').value, efekt = tur === 'efekt';
  const kalici = await sor('Kalıcı olarak kaydedilsin mi?\n\nTamam: kaydedilir' + (efekt ? ', efekt listende hep durur.' : ', otomatik kurguda da kullanılır.') + '\nİptal: program kapanınca silinir.');
  const q = new URLSearchParams({tur, bas: $('ses-bas').value, sure: $('ses-sure').value, kalici: kalici ? 1 : 0, ad: d.name.replace(/\.[^.]+$/, ''), uzanti: (d.name.match(/\.[^.]+$/) || [''])[0]});
  const r = await fetch('/ses?' + q, {method: 'POST', headers: {'X-Jeton': JETON}, body: d});
  if (!r.ok) return bildir('Eklenemedi: dosya en fazla 100 MB olmalı.');
  const c = await r.json();
  if (!c.yol) return bildir(c.mesaj);
  veri = await (await fetch('/veri', {cache: 'no-store'})).json();
  $('sesd').close(); sesSecenek();
  const id = tur === 'gecis' ? 'p-gses' : 'p-vses';
  if (!proje || !proje.parcalar[sec]) return;
  if (!efekt) { $(id).value = c.yol; $(id).onchange(); return; }
  const k = $('p-vurus').querySelector('input[value="' + c.yol + '"]'); k.checked = true; k.dispatchEvent(new Event('change', {bubbles: true}));
};
let bekleyen = false;  // is surerken eklenen link sirasini bekler
function elleBaslat() {
  const l = $('linkler').value;
  if (!/(twitch\.tv|kick\.com)\//i.test(l)) { $('linkdurum').textContent = 'Twitch ya da Kick klip linki yaz.'; return; }
  bekleyen = $('olustur').disabled;
  $('linkdurum').textContent = bekleyen ? 'Süren iş bitince eklenecek.' : 'Klipler indiriliyor…';
  if (!bekleyen) baslat(l);
}
$('linkekle').onclick = elleBaslat;
$('gonder').onclick = () => discordaGonder(ad + '.mp4', ad + ' Discord kanalına gönderilsin mi?');
$('haric').onclick = async () => { await gonder('/haric', {id: proje.parcalar[sec].klip.replace(/\.[^.]+$/, '')}); bildir('Bu klip sonraki editlerde kullanılmayacak.'); };
async function ayarYolla(yol) { const r = await gonder(yol, new URLSearchParams(new FormData($('ayar')))); await yukle(ad); return r; }
$('ayar').onsubmit = e => { e.preventDefault(); ayarYolla('/ayar'); };
$('sina').onclick = async () => {
  $('sina').disabled = true; $('sinasonuc').textContent = 'Sınanıyor…';
  try { $('sinasonuc').textContent = (await ayarYolla('/sina')).mesaj || ''; } finally { $('sina').disabled = false; }
};

let canliSon = '';
function canliCiz(d) {
  // islenen parca zaman cizgisinde isaretlenir
  [...$('serit').querySelectorAll('button')].forEach((b, i) => b.classList.toggle('isleniyor', d.aktif && i === d.parca));
  $('iptal').hidden = !d.aktif;
  $('islem-baslik').textContent = d.aktif ? 'Edit hazırlanıyor' : (d.sonuc || 'Süren bir iş yok');
  const ozet = JSON.stringify([d.aktif, d.adim, d.detay, d.su_an, d.bulunan, d.yuzde]);
  if (ozet === canliSon) return;
  canliSon = ozet;
  $('adimlar').replaceChildren(...(d.aktif ? d.adimlar : []).map((a, i) => el('li', (i < d.adim ? '✓ ' : i === d.adim ? '● ' : '○ ') + a + (i === d.adim ? ': ' + d.detay : ''),
    {className: i === d.adim ? 'simdi' : i < d.adim ? 'bitti' : ''})));
  $('islem-cubuk').style.width = (d.yuzde || 0) + '%'; $('islem-yuzde').textContent = '%' + (d.yuzde || 0);
  if (!d.aktif) return;
  $('bulunanlar').replaceChildren(...(d.bulunan || []).map((k, i) => {
    const li = el('li', '', {className: 'kart' + (i === d.su_an ? ' simdi' : '')}), yazi = el('span', k.kaynak + ' · ' + k.ad);
    yazi.append(el('small', k.durum));
    li.append(el('img', '', {src: '/onizle/' + i + '?v=' + encodeURIComponent(k.id), alt: ''}), yazi);
    return li;
  }));
}
let videoOnce = null;  // is baslarken var olan videolar
const videolar = () => veri.editler.filter(x => x.video);
let kacan = 0;  // ust uste cevapsiz kalan yoklama
async function yokla() {
  try {
    const d = await (await fetch('/durum', {cache: 'no-store', signal: AbortSignal.timeout(5000)})).json();
    kacan = 0;
    $('durum').textContent = d.aktif ? d.adimlar[d.adim] + ' (' + (d.adim + 1) + '/8): ' + d.detay : (d.sonuc || 'Hazır');
    $('durum').title = d.sonuc;
    const yuzde = d.aktif || d.yuzde === 100 ? d.yuzde : 0;
    $('yuzde').textContent = yuzde + '%'; $('cubuk').style.width = yuzde + '%';
    $('indirme').hidden = !d.model;
    if (d.model) {
      $('ind-metin').textContent = d.model; $('ind-yuzde').textContent = '%' + (d.model_yuzde || 0);
      $('ind-cubuk').style.width = (d.model_yuzde || 0) + '%';
    }
    $('gunluk').textContent = d.gunluk.join('\n');
    $('olustur').disabled = $('kliptara').disabled = d.aktif;
    if (d.aktif && !videoOnce && veri) videoOnce = new Set(videolar().map(x => x.ad + x.zaman));
    if (!d.aktif && videoOnce) {
      const once = videoOnce; videoOnce = null;
      veri.editler = (await (await fetch('/veri', {cache: 'no-store'})).json()).editler; bitenCiz();
      const yeni = videolar().find(x => !once.has(x.ad + x.zaman));
      if (yeni && !/^(HATA|Durdur)/.test(d.sonuc) && d.gonderilen !== yeni.ad + '.mp4')
        discordaGonder(yeni.ad + '.mp4', 'Video hazır: ' + yeni.ad + "\nDiscord kanalına gönderilsin mi?");  // beklenmez: yoklama surer
    }
    if (calisiyordu && !d.aktif && !kirli) {
      const once = $('oynatici').getAttribute('src');
      await yukle(ad);
      const simdi = $('oynatici').getAttribute('src');
      if (simdi && simdi !== once && simdi.startsWith('/edit/')) { location.hash = 'kurgu'; $('oynatici').play().catch(() => {}); }  // yeni video hemen oynar
      else if (isleniyor && proje) location.hash = 'kurgu';
      isleniyor = false;
    }
    calisiyordu = d.aktif;
    if (secimBekliyor) {
      if (d.aktif) $(secimBekliyor + '-durum').textContent = 'Taranıyor: ' + d.detay;
      else if (d.oyunlar) { taramaCiz(secimBekliyor, d); secimBekliyor = ''; }
      else if (d.sonuc) { $(secimBekliyor + '-durum').textContent = d.sonuc; secimBekliyor = ''; }
    }
    if (bolumBekliyor && !d.aktif) { bolumBekliyor = false; if (d.bolumler) kategoriSor(d.bolumler); }
    if (d.aktif && oncekiler && !proje && d.adim >= 5) await yukle('');  // kurgu hazir: video islenirken zaman cizgisi gorunsun
    canliCiz(d);
    if (bekleyen && !d.aktif) elleBaslat();
  } catch (e) { if (++kacan >= 6) $('durum').textContent = 'KlipBot yanıt vermiyor; kapatıp yeniden aç.'; }  // yogun anda tek gecikme normal
  setTimeout(yokla, 1500);
}
$('zum').oninput = () => { $('izler').style.width = $('zum').value + '%'; };
function ayarBolum(b) {
  for (const x of $('ayar').querySelectorAll('.bolum')) x.hidden = x.dataset.b !== b;
  for (const x of $('ayar').querySelectorAll('nav button')) x.setAttribute('aria-pressed', x.dataset.bolum === b);
}
for (const x of $('ayar').querySelectorAll('nav button')) x.onclick = () => ayarBolum(x.dataset.bolum);
ayarBolum('kanal');
sekme('klip'); sayfaSec(); yukle().then(yokla);
"""


# katalogdaki efektler: kurgu ekraninda ve ayarlarda kategori kategori
GOVDE = (GOVDE.replace("<!--efekt-->", "".join(
    f"<details><summary>{k} ({len(l)})</summary><div>" + "".join(f'<label><input type="checkbox" value="{e[0]}">{e[1]}</label>' for e in l) + "</div></details>"
    for k, l in kb.KATALOG.items()) )
    .replace("<!--gecisler-->", "".join(f'<optgroup label="{k}">' + "".join(f'<option value="{x}">{ad}</option>' for x, ad in g.items()) + "</optgroup>"
                                       for k, (_, g) in kb.GECIS_GRUPLARI.items()))
    .replace("<!--sesler-->", "".join(f'<option value="{x}">{v[0]}</option>' for x, v in kb.GECIS_SESLERI.items()))
    .replace("<!--fx-->", "".join(
        f'<details><summary>{k}</summary><div class="fx-grup">' + "".join(f'<label class="yan">{e[1]}<input type="checkbox" name="fx_{e[0]}"></label>' for e in l) + "</div></details>"
        for k, l in kb.KATALOG.items()))
    .replace("<!--kutular-->", " ".join("fx_" + x for x in kb.EFEKTLER)))


def editler():
    """Video ya da kurgu kaydi olan butun editler, yeniden eskiye."""
    k = kb.KOK / "editler"
    adlar = {p.stem for u in ("*.mp4", "*.json") for p in k.glob(u)}
    sonuc = []
    for ad in adlar:
        dosyalar = [p for p in (k / f"{ad}.mp4", k / f"{ad}.json") if p.exists()]
        try:
            proje = kb.proje_oku(ad)
        except (OSError, ValueError):
            proje = None
        sonuc.append({"ad": ad, "video": (k / f"{ad}.mp4").exists(), "proje": proje is not None,
                      "sure": round(proje.get("sure", 0)) if proje else 0, "oyun": proje.get("oyun", "") if proje else "",
                      "zaman": int(max(p.stat().st_mtime for p in dosyalar))})
    return sorted(sonuc, key=lambda x: (x["zaman"], x["ad"]), reverse=True)


def veri():
    a = kb.ayarlar()
    return {"ayar": {x: a[x] for x in kb.VARSAYILAN if x != "discord_token"}, "token_var": bool(a["discord_token"]),
            "editler": editler(), "sesler": {t: kb.ses_listesi(t) for t in kb.SES_KLASORU},
            "efektler": kb.efekt_listesi(), "marka": {p: (kb.marka_klasoru() / f"{p}.png").exists() for p in marka.PARCALAR}}


def kare_al(ad, t):
    p = next((p for p in (kb.KOK / "editler" / "klipler").glob("*") if p.name == ad), None)
    if not p:
        return None
    try:
        return kb.calistir(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, float(t)):.2f}", "-i", p, "-frames:v", "1",
                            "-vf", "scale=640:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-"])
    except (RuntimeError, ValueError):
        return None


ONIZLEME = {}


def onizle(sira):
    """Islenmekte olan klipten bir kare (yalniz canli listedeki klipler)."""
    try:
        yol = kb.DURUM["bulunan"][int(sira)]["yol"]
        if yol not in ONIZLEME:
            ONIZLEME[yol] = kb.calistir(["ffmpeg", "-v", "error", "-ss", "1", "-i", yol, "-frames:v", "1",
                                         "-vf", "scale=640:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-"])
        return ONIZLEME[yol] or None
    except (LookupError, ValueError, RuntimeError, OSError):
        return None


def kapak(ad):
    """Edit kartindaki gorsel: videodan bir kare, video henuz yoksa ilk klipten."""
    p = next((p for p in (kb.KOK / "editler").glob("*.mp4") if p.name == f"{ad}.mp4"), None)
    try:
        if not p:
            s = kb.proje_oku(ad)["parcalar"][0]
            return kare_al(s["klip"], s["bas"] + 1)
        anahtar = (str(p), p.stat().st_mtime)
        if anahtar not in ONIZLEME:
            ONIZLEME[anahtar] = kb.calistir(["ffmpeg", "-v", "error", "-ss", "3", "-i", p, "-frames:v", "1",
                                             "-vf", "scale=360:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-"])
        return ONIZLEME[anahtar] or None
    except (LookupError, ValueError, RuntimeError, OSError):
        return None


# media=print: font sunucusu cevap vermese de sayfa ve betik beklemez (@import her seyi durduruyordu)
YAZI_TIPI = ('<link rel="stylesheet" media="print" onload="this.media=\'all\'" href="https://fonts.googleapis.com/css2?'
             'family=Inter:wght@400;500;600&family=Space+Grotesk:wght@600;700&display=swap">')


# betikten once calisir: arayuz kodu gelmezse nedeni klipbot.log'a duser ve sayfa bir kez yenilenir
IZCI = """
const iz = m => fetch('/iz', {method: 'POST', body: new URLSearchParams({jeton: JETON, m})});
addEventListener('error', e => iz('HATA ' + e.message + ' satir ' + e.lineno + ':' + e.colno));
addEventListener('unhandledrejection', e => iz('HATA (soz) ' + (e.reason && e.reason.stack || e.reason)));
setTimeout(() => {
  if (window.hazir) return;
  iz('arayuz gelmedi durum=' + document.readyState + ' ' + performance.getEntriesByType('navigation').concat(performance.getEntriesByType('resource'))
    .map(x => x.name.split('/').pop() + ':' + x.encodedBodySize + 'b/' + Math.round(x.responseEnd)).join(' '));
  if (!location.search) location.replace('/?tekrar' + location.hash);
}, 6000);
"""


def sayfa():
    return (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>KlipBot</title><style>{STIL}</style>{YAZI_TIPI}</head>'
            f'<body>{GOVDE}<script>const JETON = {json.dumps(JETON)};{IZCI}</script><script src="/betik.js"></script></body></html>')


def ayar_uygula(a, f):
    for ad, eski in kb.VARSAYILAN.items():
        if isinstance(eski, bool):  # isaretsiz kutu gonderilmez; yalniz o formda varsa degisir
            if ad in f.get("kutular", "").split():
                a[ad] = ad in f
            continue
        if ad not in f:
            continue
        yeni = f[ad].strip()
        if ad == "rozet_yeri" and yeni not in kb.ROZET_YERLERI:
            continue
        if ad == "bicim" and yeni not in ("dikey", "yatay"):
            continue
        if ad == "kanal_adi" and not yeni:
            continue
        if ad == "discord_token" and yeni.count(".") != 2:  # bos ya da bot anahtari degil
            continue
        if isinstance(eski, int):
            if not yeni.isdigit() or int(yeni) < 1:
                continue
            yeni = int(yeni)
        if ad in ("twitch", "kick") and not yeni.replace("_", "").replace("-", "").isalnum():
            continue
        if ad == "kamera" and yeni:
            try:
                if len([float(n) for n in yeni.split(",")]) != 4:
                    continue
            except ValueError:
                continue
        a[ad] = yeni
    return a


class Istek(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def yerel(self):
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def yanit(self, kod, govde=b"", tip="text/html; charset=utf-8", **ek):
        self.send_response(kod)
        self.send_header("Content-Type", tip)
        self.send_header("Content-Length", str(len(govde)))
        for k, v in ek.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        try:
            self.wfile.write(govde)
        except ConnectionError:  # oynatici videoyu yarida birakti
            pass

    def json(self, veri):
        # sikistirilmis: 64 KB'yi gecen yanit bazi bilgisayarlarda yarim kaliyor
        self.yanit(200, gzip.compress(json.dumps(veri).encode()), "application/json", Content_Encoding="gzip", Cache_Control="no-store")

    def dosya(self, veri, tip):
        aralik = self.headers.get("Range", "")
        if aralik.startswith("bytes="):
            bas, _, son = aralik[6:].partition("-")
            bas = int(bas or 0)
            son = min(int(son or len(veri) - 1), len(veri) - 1)
            return self.yanit(206, veri[bas:son + 1], tip,
                              Content_Range=f"bytes {bas}-{son}/{len(veri)}", Accept_Ranges="bytes")
        return self.yanit(200, veri, tip, Accept_Ranges="bytes")

    def video(self, p):
        """Videoyu parca parca verir: tum dosyayi bellege okumadan hemen oynamaya baslar."""
        boy, aralik = p.stat().st_size, self.headers.get("Range", "")
        bas, _, son = aralik[6:].partition("-") if aralik.startswith("bytes=") else ("", "", "")
        bas, son = int(bas or 0), min(int(son or boy - 1), boy - 1)
        if aralik:
            # Bazi Windows bilgisayarlarda (teshis: 2026-12-28) baglanti basina yalniz ilk 64 KB ulasip takiliyor
            son = min(son, bas + 60_000 - 1)  # oynatici kalanini kendisi ister
        with open(p, "rb") as f:
            f.seek(bas)
            veri = f.read(son - bas + 1)
        ek = {"Content_Range": f"bytes {bas}-{son}/{boy}"} if aralik else {}
        if not bas:
            kb.log(f"video istegi: {p.name}")
        return self.yanit(206 if aralik else 200, veri, "video/mp4", Accept_Ranges="bytes", **ek)

    def do_GET(self):
        if not self.yerel():
            return self.yanit(403)
        u = urlsplit(self.path)
        yol, q = unquote(u.path), {k: v[0] for k, v in parse_qs(u.query).items()}
        # sikistirilmis: bazi bilgisayarlarda buyuk sayfa pencereye yarim ulasiyordu
        if yol == "/":
            return self.yanit(200, gzip.compress(sayfa().encode()), Content_Encoding="gzip", Cache_Control="no-store")
        if yol == "/betik.js":  # icinde jeton yok: baska bir site <script> ile cekse de bir sey ogrenemez
            return self.yanit(200, gzip.compress((BETIK + "\nwindow.hazir = true;").encode()), "text/javascript; charset=utf-8",
                              Content_Encoding="gzip", Cache_Control="no-store")
        if yol == "/durum":
            canli = [{"ad": x["ad"], "kaynak": x["kaynak"], "durum": x["durum"], "id": kb.Path(x["yol"]).stem}
                     for x in list(kb.DURUM.get("bulunan", []))]  # dosya yolu disari verilmez
            return self.json(dict(kb.DURUM, bulunan=canli, adimlar=[ad for ad, _ in kb.ADIMLAR], gunluk=gunluk_oku(8)))
        if yol.startswith("/kapak/"):
            ad = yol[7:]
            jpg = kapak(ad) if ad in {x["ad"] for x in editler()} else None  # yalniz bilinen editler
            return self.yanit(200, jpg, "image/jpeg", Cache_Control="max-age=3600") if jpg else self.yanit(404)
        if yol.startswith("/onizle/"):
            jpg = onizle(yol[8:])
            return self.yanit(200, jpg, "image/jpeg", Cache_Control="max-age=3600") if jpg else self.yanit(404)
        if yol == "/veri":
            return self.json(veri())
        if yol == "/proje" and any(x["ad"] == q.get("ad") and x["proje"] for x in editler()):
            return self.json(kb.proje_oku(q["ad"]))
        if yol.startswith("/kare/"):
            jpg = kare_al(yol[6:], q.get("t", 0))
            return self.yanit(200, jpg, "image/jpeg", Cache_Control="max-age=3600") if jpg else self.yanit(404)
        if yol.startswith("/marka/"):
            png = marka_resmi(yol[7:-4])
            return self.yanit(200, png, "image/png", Cache_Control="no-store") if png else self.yanit(404)
        if yol.startswith("/edit/"):
            p = next((p for p in (kb.KOK / "editler").glob("*.mp4") if p.name == yol[6:]), None)
            if p:
                return self.video(kb.onizleme(p))
        if yol.startswith("/klip/"):
            p = next((p for p in (kb.KOK / "editler" / "klipler").glob("*") if p.name == yol[6:]), None)
            if p:
                return self.video(p)
        self.yanit(404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if self.path.startswith("/yukle/"):
            return self.tasarim_al(n)
        if self.path.startswith("/ses?"):
            return self.ses_al(n)
        if not self.yerel() or n > 100_000:
            return self.yanit(403)
        f = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode()).items()}
        if not secrets.compare_digest(f.get("jeton", ""), JETON):
            return self.yanit(403)
        sonuc = {}
        mevcut = {x["ad"]: x for x in editler()}
        if self.path == "/calis":
            saat = int(f["saat"]) if f.get("saat", "").isdigit() else None
            if f.get("yayin", "").isdigit():
                i = int(f["yayin"])
                if i >= len(kb.TARAMA.get("yayinlar") or []):
                    sonuc["mesaj"] = "Tarama listesi artık yok; yeniden Tara'ya bas."
                elif "kategori" in f:
                    arka_planda(saat, "", False, None, (i, f["kategori"]))
                else:  # kategorileri cikar; tarama listesi korunur
                    arka_planda(i, is_=kb.yayin_bolumle)
            elif "oyun" in f:
                secili = {int(x) for x in f["secili"].split(",") if x.isdigit()} if "secili" in f else None
                arka_planda(saat, "", False, f["oyun"], None, secili)  # panelden Discord'a yalniz "gonder" dugmesi atar
            elif f.get("linkler", "").strip():
                arka_planda(saat, f["linkler"], False)
            else:
                arka_planda(saat, f.get("ne") if f.get("ne") in ("klip", "yayin") else None, is_=kb.oyunlari_tara)
        elif self.path == "/durdur":
            if kb.DURUM["aktif"]:
                kb.DURUM.update(iptal=True, detay="durduruluyor")
        elif self.path == "/iz":
            kb.log("oynatici:", f.get("m", "")[:300])
        elif self.path == "/kaydet":
            try:
                if not mevcut.get(f.get("ad"), {}).get("proje"):
                    raise ValueError("Edit kaydı bulunamadı")
                sonuc["ad"] = kb.yeni_surum(f["ad"], json.loads(f.get("parcalar", "[]")))
            except (ValueError, TypeError, AttributeError) as h:
                sonuc["mesaj"] = str(h)[:200]
        elif self.path == "/dagit":
            try:
                if not mevcut.get(f.get("ad"), {}).get("proje"):
                    raise ValueError("Edit kaydı bulunamadı")
                parcalar = kb.parcalari_dogrula(json.loads(f.get("parcalar", "[]")), kb.proje_oku(f["ad"])["havuz"])
                sonuc["parcalar"] = kb.efekt_dagit(parcalar, kb.ayarlar(), kb.proje_oku(f["ad"])["havuz"])
            except (ValueError, TypeError, AttributeError) as h:
                sonuc["mesaj"] = str(h)[:200]
        elif self.path == "/olustur":
            if mevcut.get(f.get("ad"), {}).get("proje"):
                arka_planda(f["ad"], is_=kb.olustur)
        elif self.path == "/aktar":
            if mevcut.get(f.get("ad"), {}).get("video"):
                sonuc["mesaj"] = disa_aktar(kb.KOK / "editler" / f"{f['ad']}.mp4")
            else:
                sonuc["mesaj"] = "Bu editin videosu henüz oluşturulmadı."
        elif self.path == "/ac":  # yalniz kayitli edit adi kabul edilir
            p = kb.KOK / "editler" / f"{f.get('ad')}.mp4"
            if not mevcut.get(f.get("ad"), {}).get("video"):
                sonuc["mesaj"] = "Bu editin videosu henüz oluşturulmadı."
            elif os.name == "nt":
                kopya = kb.VIDEOLAR / p.name
                hedef = kopya if kopya.exists() else p
                os.startfile(hedef if f.get("ne") == "oynat" else hedef.parent)
        elif self.path == "/sina":  # once kaydet: yazip dogrudan "sina"ya basilabilir
            hata = ayar_kaydet(f)
            sonuc["mesaj"] = hata or baglanti_sina(kb.ayarlar())  # butonun altinda gorunur, is surerken de
            if not kb.DURUM["aktif"]:
                kb.bitir(sonuc["mesaj"])
        elif self.path == "/kaldir":
            if f.get("ad") in marka.PARCALAR:
                (kb.marka_klasoru() / f"{f['ad']}.png").unlink(missing_ok=True)
        elif self.path == "/haric":
            if f.get("id"):
                kb.haric_tut(f["id"][:200])
        elif self.path == "/ayar":
            hata = ayar_kaydet(f)
            if not kb.DURUM["aktif"]:
                kb.bitir(hata or "Ayarlar kaydedildi.")
        elif self.path == "/gonder":
            p = next((p for p in (kb.KOK / "editler").glob("*.mp4") if p.name == f.get("ad")), None)
            if not p:
                sonuc["mesaj"] = "Video bulunamadı."
            elif kb.DURUM["aktif"]:
                sonuc["mesaj"] = "Gönderilmedi: süren iş bitince tekrar bas."
            else:
                tamam = kb.discorda_gonder(kb.ayarlar(), p, "Edit hazır")
                sonuc["mesaj"] = ("Discord'a gönderildi." if tamam else
                                  "Gönderilemedi: bağlantıyı, bot anahtarını ve kanal ID'sini kontrol et (ayrıntı klipbot.log'da).")
                kb.bitir(sonuc["mesaj"])
        self.json(sonuc)

    def ses_al(self, n):
        if not (self.yerel() and secrets.compare_digest(self.headers.get("X-Jeton", ""), JETON) and 0 < n <= 100_000_000):
            return self.yanit(403)
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        try:
            veri_, ortak = self.rfile.read(n), (q.get("bas", 0), q.get("sure", 1), q.get("kalici") == "1")
            if q.get("tur") == "efekt":
                yol = kb.efekt_ekle(veri_, q.get("ad", ""), q.get("uzanti", ""), *ortak)
            else:
                yol = kb.ses_ekle(veri_, q.get("ad", ""), q.get("tur"), *ortak)
            self.json({"yol": yol})
        except ValueError as h:
            self.json({"mesaj": str(h)[:200]})

    def tasarim_al(self, n):
        ad = self.path[7:]
        if not (self.yerel() and secrets.compare_digest(self.headers.get("X-Jeton", ""), JETON)
                and ad in marka.PARCALAR and 0 < n <= 5_000_000):
            return self.yanit(403)
        try:
            from PIL import Image
            g = Image.open(io.BytesIO(self.rfile.read(n)))
            if g.format not in ("PNG", "JPEG", "WEBP") or max(g.size) > 6000:
                raise ValueError
            kb.marka_klasoru().mkdir(exist_ok=True)
            g.convert("RGBA").save(kb.marka_klasoru() / f"{ad}.png")
        except Exception:
            return self.yanit(400)
        self.yanit(204)


def disa_aktar(kaynak):
    """Windows'un 'Farkli kaydet' penceresini acar; vazgecilirse bos mesaj doner."""
    try:
        import webview
        secim = webview.windows[0].create_file_dialog(webview.SAVE_DIALOG, save_filename=kaynak.name,
                                                      file_types=("MP4 video (*.mp4)",))
        if not secim:
            return ""
        hedef = kb.Path(secim if isinstance(secim, str) else secim[0]).with_suffix(".mp4")
        if hedef.resolve() != kaynak.resolve():
            shutil.copy(kaynak, hedef)
        return f"Kaydedildi: {hedef}"
    except Exception as h:  # pencere yoksa (tarayici) ya da diske yazilamadiysa
        kb.log("Disa aktarilamadi:", str(h)[:200])
        return f"Kaydedilemedi. Video burada: {kaynak}"


def sunucu_ac(portlar=(PORT, 8787, 5057, 0)):
    """Windows bazi portlari vermeyebilir; sirayla dener (0 = bos olan herhangi biri)."""
    global PORT
    for port in portlar:
        try:
            sunucu = ThreadingHTTPServer(("127.0.0.1", port), Istek)
        except OSError as h:
            kb.log(f"port {port} kullanilamiyor: {h}")
            continue
        PORT = sunucu.server_address[1]
        return sunucu
    raise SystemExit("Panel icin bos port bulunamadi. Bilgisayari yeniden baslatip tekrar dene.")


def mesaj_kutusu(metin):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, metin, "KlipBot", 0x40)


def yedek_guncelle(giris, hedef):
    """Bazi bilgisayarlarda exe'nin guncelleyicisi (urllib) sertifika hatasi verir; requests kendi sertifikalariyla alir."""
    try:
        import io, requests, zipfile
        r = requests.get(giris.DEPO, timeout=30)
        r.raise_for_status()
        z = zipfile.ZipFile(io.BytesIO(r.content))
        istenen = {f"{m}.py" for m in giris.MODULLER}
        yeni = giris.guncelle({n.split("/", 1)[1]: z.read(n) for n in z.namelist() if n.split("/", 1)[-1] in istenen}, hedef)
        if yeni:
            kb.log("Guncelleme indirildi, KlipBot'u kapatip acinca gecerli olur:", ", ".join(yeni))
    except Exception as h:
        kb.log("Yedek guncelleme alinamadi:", str(h)[:200])


def main():
    if sys.stdout is None:  # exe konsolsuz: kutuphanelerin yazdiklari patlamasin
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if os.name == "nt":  # ikinci kopya iki kez edit yapmasin
        import ctypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW(None, False, "KlipBotTekKopya")
        if ctypes.get_last_error() == 183:
            return mesaj_kutusu("KlipBot zaten açık.")
    shutil.rmtree(kb.KOK / "efektler" / "gecici", ignore_errors=True)  # kalici istenmeyen sesler
    giris = sys.modules.get("__main__")
    if getattr(sys, "frozen", False) and hasattr(giris, "guncelle"):
        threading.Thread(target=yedek_guncelle, args=(giris, kb.KOK / "kod"), daemon=True).start()
    sunucu = sunucu_ac()
    adres = f"http://127.0.0.1:{PORT}"
    threading.Thread(target=otomatik_dongu, daemon=True).start()
    # video sonu bannerlari acilista iner, ilk videoda beklenmez
    threading.Thread(target=lambda: kb.hareketli_banner(kb.ayarlar()), daemon=True).start()
    if os.name == "nt":  # yapay zeka yoksa hemen inmeye baslar
        threading.Thread(target=kb.model_indir, daemon=True).start()
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    try:
        import webview
        webview.create_window("KlipBot", adres, width=1440, height=920, min_size=(1100, 700),
                              background_color="#141517")
        webview.start()
    except Exception as h:
        kb.log("Pencere acilamadi, tarayiciya geciliyor:", str(h)[:200])
        webbrowser.open(adres)
        mesaj_kutusu("Pencere açılamadı, panel tarayıcıda açıldı. KlipBot'u kapatmak için Tamam'a bas.")
        if os.name != "nt":
            threading.Event().wait()


if __name__ == "__main__":
    main()
