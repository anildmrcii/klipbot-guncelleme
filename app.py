"""KlipBot: yerel Windows penceresi (Qt). Motor klipbot.py'de."""
import json, os, re, shutil, subprocess, sys, threading, time, traceback
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize, Signal, QAbstractNativeEventFilter, QRectF, QUrl, QEvent, QRect, QPropertyAnimation
from PySide6.QtGui import QFontDatabase, QShortcut, QKeySequence, QAction, QIcon, QPixmap, QPainter, QPainterPath, QColor, QPen
from PySide6.QtWidgets import *

import klipbot as kb
import yz
import guncelle
from ui import *
from ui import Ekran, TEMALAR

KILIT = threading.Lock()
BASLADI = time.time()
# calisan kodun tarihi: guncelleme inse de yeniden acilana kadar degismez
SURUM = time.strftime("%d.%m.%Y %H:%M", time.localtime(Path(__file__).stat().st_mtime))
SAYFALAR = [("panel", "Panel"), ("kaynak", "Kaynak"), ("analiz", "Analiz"), ("kurgu", "Kurgu"),
            ("editler", "Editler"), ("kurulum", "Kütüphane"), ("zeka", "Zeka"), ("ayarlar", "Ayarlar"), ("gecmis", "Geçmiş")]
ADIM_KISA = ["Ara", "İndir", "Ses çöz", "Konuşma", "Görüntü", "Kurgu", "Birleştir", "Teslim"]
SAYFA_ALT = {"panel": "Genel durum ve hızlı başlat", "kaynak": "Yayın ve klip seçimi", "analiz": "Yapay zekanın o an ne yaptığı",
             "kurgu": "", "editler": "Hazır videolar", "kurulum": "Ses, efekt, animasyon ve yazı tipi paketleri",
             "zeka": "Yerel model, kurallar ve teslim", "ayarlar": "Kanal, görünüm, efektler, güncelleme", "gecmis": "İncelenen klipler ve puanları"}
KURAL_SABLONU = """WP Ragnar "Funny Moment" tarzı bir edit istiyorum: klipler art arda dizilmiş olmasın, her anın hazırlığı, patlaması ve tepkisi olsun.

SEÇİM: Gülme, bağırma, şaşırma, saçma ölüm, rezil olma, son saniye kurtuluş ve sohbetle atışma önce gelsin. Sessiz yürüme, menü, envanter ve bekleme düşük puan alsın. İki iyi an dokuz boş andan iyidir.
KESİM: Olay başlamadan 2-3 saniye önce başla. Hazırlığı kesme. Gülme, laf ve tepki bitmeden bitirme. Cümleyi ortadan bölme.
SIRA: Güçlü bir an başta, en komik an sonda. Aynı tür iki an arka arkaya gelmesin.
EFEKT: Yalnız patlama anına koy, hazırlığın üstüne efekt binmesin. Ani ölüm ve hata: parazit. Utanç verici fail: renkbar. Küçük ama önemli ayrıntı: buyutec. Patlama ve bağırma: sarsinti. Yayıncının komik yüzü: donenyuz. Şaşkınlık: kademe. Çok iyi vuruş: tekrar. Sakin anda efekt yok. Aynı efekti üst üste kullanma.
SES EFEKTİ: İnce ses (sesince) komik çığlık ve panikte. Kalın ses (seskalin) dramatik lafta ve ağır failde. Eko unutulmayacak lafta. Her klibe koyma, editte en fazla iki üç kez.
GEÇİŞ: Çoğunlukla düz kesme. Konu değişirken parazit, parlama ya da zum. Aynı geçiş arka arkaya gelmesin."""

# sayfa -> adimlar: (baslik, metin, hareketli cizim: kes / yakin / gecis)
REHBER_ADIM = {
    "panel": [("Genel durum", "İşlenen klipler ve hazır editler burada.", "gecis"),
              ("Başlamak için", "Kaynak sayfasına geç ya da 'Otomatik başlat'a bas.", "kes")],
    "kaynak": [("Tara", "Zamanı seç; klipleri ya da geçmiş yayınları tara.", "gecis"),
               ("Seç", "Beğendiklerini işaretle. Tarama tek başına edit yapmaz.", "kes"),
               ("İsteğini yaz", "Açılan pencerede nasıl bir edit istediğini değiştir, 'Devam et'e bas.", "yakin")],
    "analiz": [("Dinle ve izle", "Yapay zeka klipleri dinler, izler ve puanlar.", "gecis"),
               ("Takip et", "Hangi adımda olduğunu üstten görürsün; duraklatabilir ya da iptal edebilirsin.", "kes")],
    "kurgu": [("Kes ve sırala", "Parçayı seç; S ile böl, sürükleyip yerini değiştir.", "kes"),
              ("Yayıncıya yakınlaş", "Sağda Dönüştür > Ölçek. Baklava düğmesi anahtar kare koyar. Yüz kutusu yüzü kendi bulur.", "yakin"),
              ("Geçiş ve ses", "Soldaki Efekt, Geçiş, Ses ve Filtre sekmelerinden tıklayıp uygula.", "gecis"),
              ("Bitir", "Yazıyı ve zamanını düzelt, 'Videoyu oluştur'a bas.\nKısayollar: Space oynat · S böl · Delete sil · Ctrl+Z geri al", "kes")],
    "editler": [("Hazır videolar", "İzle, düzenle, dışa aktar, Discord'a gönder ya da sil.", "gecis")],
    "zeka": [("Model seç", "Bilgisayarına uygun modeli seç; 'Otomatik' çoğu zaman doğrusudur.", "gecis")],
    "ayarlar": [("Kanal ve görünüm", "Kanal, Discord, video biçimi, yazı tipi ve tema burada.", "gecis"),
                ("Yayıncı kamerası", "Kanal ve marka > Kareden seç. Yüz kutudan taşarsa program kutuyu yüze kaydırır.", "yakin"),
                ("Kaydet", "Değişiklikler 'Kaydet' ile geçerli olur.", "kes")],
    "kurulum": [("Kütüphane", "Ses, efekt, animasyon ve yazı tipi paketleri buradan iner.", "gecis"),
                ("Meme sesleri", "Kendi klasörünü 'Meme sesi klasörü ekle' ile bir kerede al.", "kes")],
    "gecmis": [("Geçmiş", "Daha önce incelenen klipler, puanları ve gerekçeleri.", "kes")],
}


def kamera_orani(x1, y1, x2, y2, en, boy):
    """Resim uzerinde cizilen kutu -> "x,y,en,boy" (oran). Cok kucuk kutu: None."""
    x1, x2 = sorted((max(0, min(x1, en)), max(0, min(x2, en))))
    y1, y2 = sorted((max(0, min(y1, boy)), max(0, min(y2, boy))))
    if x2 - x1 < 0.05 * en or y2 - y1 < 0.05 * boy:
        return None
    return ",".join(f"{v:.3f}" for v in (x1 / en, y1 / boy, (x2 - x1) / en, (y2 - y1) / boy))


class KameraSec(QDialog):
    """Klipten alinan karede yayinci kamerasinin kutusu fareyle cizilir."""

    def __init__(self, resim, ust=None):
        super().__init__(ust)
        self.setWindowTitle("Kamera kutusunu fareyle çiz")
        self.deger, self.bas = None, None
        self.resim = QLabel()
        self.resim.setPixmap(resim.scaled(960, 540, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.resim.setFixedSize(self.resim.pixmap().size())
        self.resim.setCursor(Qt.CrossCursor)
        self.kutu = QRubberBand(QRubberBand.Rectangle, self.resim)
        self.resim.installEventFilter(self)
        v = QVBoxLayout(self)
        v.addWidget(etiket("Yayıncının kamerasının tamamını içine alacak şekilde sürükle.", "soluk"))
        v.addWidget(self.resim)
        v.addWidget(dugme("Kullan", self.accept, "ana"))

    def eventFilter(self, nesne, olay):
        t = olay.type()
        if t == QEvent.MouseButtonPress:
            self.bas = olay.position().toPoint()
            self.kutu.setGeometry(QRect(self.bas, QSize()))
            self.kutu.show()
        elif t in (QEvent.MouseMove, QEvent.MouseButtonRelease) and self.bas is not None:
            son = olay.position().toPoint()
            self.kutu.setGeometry(QRect(self.bas, son).normalized())
            if t == QEvent.MouseButtonRelease:
                self.deger = kamera_orani(self.bas.x(), self.bas.y(), son.x(), son.y(), self.resim.width(), self.resim.height())
                self.bas = None
        return False


TARZLAR = [("Komik anlar", "Komik tepkileri ve gülmeleri öne al."), ("Aksiyon", "Çatışma ve gergin anları öne al."),
           ("Fail", "Komik ölümleri ve hataları öne al."), ("Sohbet", "Yayıncının chatle atışmalarını öne al."),
           ("Kısa ve hızlı", "Uzun bekleyişleri at, sadece vuruş anını al."), ("Sakin anları at", "Sessiz ve sıradan anlara düşük puan ver.")]


AYLAR = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()
GUNLER = "Pzt Sal Çar Per Cum Cmt Paz".split()


def sure_yaz(sn):
    sa, dk = divmod(int(sn) // 60, 60)
    return f"{sa} sa {dk} dk" if sa else f"{dk} dk"


def saat_(t):
    return time.strftime("%H:%M", time.localtime(t))


def yayin_hucreleri(y):
    """Yayin satiri: tarih, saat araligi, sure, izlenme."""
    t, tarih, aralik = y.get("tarih"), "", ""
    if t:
        z = time.localtime(t)
        tarih = f"{z.tm_mday} {AYLAR[z.tm_mon - 1]} {GUNLER[z.tm_wday]}"
        aralik = f"{saat_(t)} – {saat_(t + y['sure'])}"
    izlenme = y.get("izlenme")
    return [tarih, aralik, sure_yaz(y["sure"]), "" if izlenme is None else f"{izlenme:,}".replace(",", ".")]


def saat_araligi(y, kat):
    """Kategorinin yayinda oynandigi saatler; tarih yoksa bos."""
    t = y.get("tarih")
    if not t:
        return ""
    return ", ".join(f"{saat_(t + b)} – {saat_(t + s)}" for b, s in y.get("araliklar", {}).get(kat, []))


def uyanik_tut(acik):
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if acik else 0x80000000)


def arka_planda(*a, is_=None):
    """Motor islerini tek tek calistirir. False: baska is suruyor."""
    if not KILIT.acquire(blocking=False):
        return False
    kb.DURUM.update(aktif=True, adim=0, yuzde=0, detay="başlıyor", sonuc="", bulunan=[], su_an=None,
                    oyunlar=None, yayinlar=None, bolumler=None, son_edit=None, kurgulanan=None, iptal=False, duraklat=False)

    def calistir():
        uyanik_tut(True)
        try:
            (is_ or kb.calis)(*a)
        except kb.Iptal:
            kb.bitir("İptal edildi.")
        except Exception as h:
            kb.log(traceback.format_exc()[-1500:])
            kb.bitir(f"HATA ({type(h).__name__}): {str(h)[-500:]}")
        finally:
            kb.DURUM.update(aktif=False, duraklat=False)
            KILIT.release()
            uyanik_tut(False)
    threading.Thread(target=calistir, daemon=True).start()
    return True


def yayinda_mi(a):
    import yt_dlp
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as y:
            y.extract_info(f"https://www.twitch.tv/{a['twitch']}", download=False)
        return True
    except Exception as h:
        m = str(h).lower()
        return False if ("offline" in m or "not currently live" in m) else None


def otomatik_dongu():
    basladi = None
    while True:
        if kb.ayarlar()["otomatik"]:
            durum = yayinda_mi(kb.ayarlar())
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


def editler():
    k = kb.KOK / "editler"
    adlar = {p.stem for p in k.glob("*.json")} | {p.stem for p in kb.VIDEOLAR.glob("*.mp4")}
    sonuc = []
    for ad in adlar:
        video, proje = kb.VIDEOLAR / f"{ad}.mp4", None
        try:
            proje = kb.proje_oku(ad)
        except (OSError, ValueError):
            pass
        zaman = max(p.stat().st_mtime for p in (video, k / f"{ad}.json") if p.exists())
        sonuc.append({"ad": ad, "video": video if video.exists() else None, "proje": proje, "zaman": zaman})
    return sorted(sonuc, key=lambda x: (x["zaman"], x["ad"]), reverse=True)


def klasor_ac(yol):
    Path(yol).mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.startfile(yol)


class Isci:
    """Kisa isleri arayuzu dondurmadan yapar; sonucu ana is parcaciginda teslim eder."""

    def __init__(self):
        self.bitenler = []

    def __call__(self, is_, sonra):
        def calis():
            try:
                self.bitenler.append((sonra, is_(), None))
            except Exception as h:
                kb.log("is basarisiz:", str(h)[:300])
                self.bitenler.append((sonra, None, str(h)[:300]))
        threading.Thread(target=calis, daemon=True).start()

    def dagit(self):
        while self.bitenler:
            sonra, deger, hata = self.bitenler.pop(0)
            sonra(deger, hata)


TEMEL_EFEKTLER = {"sarsinti": "Sarsıntı", "bulanik": "Bulanık", "kirmizi": "Kırmızı", "flas": "Flaş", "buyutec": "Büyüteç",
                  "renkbar": "Renk barı", "yavaszum": "Yavaş zum", "piksel": "Piksel", "donenyuz": "Dönen yüz", "donme": "Dönme",
                  "siyahbeyaz": "Siyah beyaz", "cizgi": "Çizgi film", "kademe": "Kademeli zum",
                  "sesince": "Ses inceltme", "seskalin": "Ses kalınlaştırma", "eko": "Eko"}


FILTRE_ADLARI = {"sb": "Siyah beyaz", "sinematik": "Sinematik", "canli": "Canlı", "sicak": "Sıcak", "soguk": "Soğuk", "vhs": "VHS"}


def dalga_resmi(ses):
    """Sesin dalga sekli (kutuda gorunen)."""
    hedef = kb.KOK / "calisma" / "ornek" / f"dalga_{Path(ses).stem}.png"
    if not hedef.exists() or hedef.stat().st_mtime < Path(ses).stat().st_mtime:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        try:
            kb.calistir(["ffmpeg", "-v", "error", "-y", "-i", ses, "-filter_complex", "showwavespic=s=200x124:colors=0x56e0b0:scale=sqrt",
                         "-frames:v", "1", hedef])
        except (RuntimeError, OSError) as h:
            kb.log("dalga resmi yapilamadi:", str(h)[-150:])
    return hedef


MENU_RENK = {"panel": "#b9a8ff", "kaynak": MAVI, "analiz": MINT, "kurgu": "#ff8a5c", "editler": "#ff6b9d",
             "zeka": SARI, "ayarlar": "#b9a8ff", "gecmis": MAVI, "kurulum": MINT}


YAYIN_RENK = ("#8f6bff", "#53c7ff", "#ffcf4d", "#3ddc97", "#ff6b9d", "#ff8a5c")


class Serit(QWidget):
    """Yayinin zaman seridi: hangi oyun ne zaman oynandi, renk renk."""

    def __init__(self, sure, parcalar):
        super().__init__()
        self.sure, self.parcalar = sure, parcalar  # [(bas_sn, son_sn, renk)]
        self.setFixedHeight(14)

    def paintEvent(self, olay):
        p_ = QPainter(self)
        p_.setRenderHint(QPainter.Antialiasing)
        yol = QPainterPath()
        yol.addRoundedRect(QRectF(self.rect()), 7, 7)
        p_.setClipPath(yol)
        p_.fillRect(self.rect(), QColor(r("#0d0b1c")))
        for bas, son, renk in self.parcalar:
            x = self.width() * bas / self.sure
            p_.fillRect(QRectF(x, 0, max(2, self.width() * (son - bas) / self.sure - 2), self.height()), QColor(renk))


def yayin_parcalari(y, renkler):
    """Serit parcalari; aralik bilinmiyorsa kategoriler sureleriyle art arda dizilir."""
    parcalar = [(b, s, renkler[k]) for k, _ in y["kategoriler"] for b, s in y.get("araliklar", {}).get(k, [])]
    if not parcalar:
        bas = 0
        for k, sn in y["kategoriler"]:
            parcalar.append((bas, bas + sn, renkler[k]))
            bas += sn
    return parcalar


def yayin_karti(i, y, sec):
    """Bir yayin: gorsel, baslik, tarih, serit ve tiklanabilir oyun dugmeleri. sec((i, kategori))."""
    k = QFrame()
    k.setObjectName("yayin")
    k.setStyleSheet("#yayin{background:#151130;border:1px solid #3a3275;border-radius:16px}")
    v = QVBoxLayout(k)
    v.setContentsMargins(16, 16, 16, 16)
    v.setSpacing(14)
    tarih, aralik, sure, izlenme = yayin_hucreleri(y)
    k.gorsel = Resim(108, i)
    k.gorsel.setFixedWidth(192)
    rozet = etiket(y["kaynak"].upper(), "", False)
    zemin, yazi = ("#53fc18", "#0b2400") if y["kaynak"] == "Kick" else ("#9146ff", "#ffffff")
    rozet.setStyleSheet(f"background:{zemin};color:{yazi};border-radius:8px;padding:3px 10px;font-weight:800")
    baslik = etiket(y["baslik"], "altbaslik")
    k.zaman = etiket("  ·  ".join(x for x in (tarih, aralik) if x), "soluk", False)
    bilgiler = [etiket(x, "rozet", False) for x in (f"⏱ {sure}", f"👁 {izlenme}" if izlenme else "") if x]
    orta = QVBoxLayout()
    orta.setSpacing(8)
    ekle(orta, None, satir(rozet, None), baslik, k.zaman, satir(*bilgiler, None, bosluk=8), None)
    ust = satir(k.gorsel, bosluk=16)
    ust.addLayout(orta, 1)
    v.addLayout(ust)
    renkler = {kat: YAYIN_RENK[n % len(YAYIN_RENK)] for n, (kat, _) in enumerate(y["kategoriler"])}
    k.dugmeler = {}
    if not renkler:
        v.addWidget(etiket("Bu yayının oyun bilgisi okunamadı.", "soluk"))
        return k
    if y["sure"]:
        v.addWidget(Serit(y["sure"], yayin_parcalari(y, renkler)))
    izgara = QGridLayout()
    izgara.setSpacing(10)
    for n, (kat, sn) in enumerate(y["kategoriler"]):
        saatler = saat_araligi(y, kat)
        kisa = saatler.split(", ")[0] + (f"  +{saatler.count(',')}" if "," in saatler else "")
        alt = "  ·  ".join(x for x in (sure_yaz(sn), f"%{round(100 * sn / y['sure'])}" if y["sure"] else "", kisa) if x)
        d = dugme(f"{kat}\n{alt}", lambda kat=kat: sec((i, kat)), ipucu=f"{kat} {saatler}\nTıkla: bu bölümden edit hazırla")
        d.setStyleSheet(f"QPushButton{{text-align:left;padding:10px 14px;background:#1f1a45;border:0;border-left:6px solid {renkler[kat]};"
                        "border-radius:10px;color:#f4f2ff}QPushButton:hover{background:#322a6b}QPushButton:focus{background:#322a6b}")
        k.dugmeler[kat] = d
        izgara.addWidget(d, n // 3, n % 3)
    for n in range(3):
        izgara.setColumnStretch(n, 1)
    v.addLayout(izgara)
    return k


class Cip(QCheckBox):
    """Ac/kapa cipi: acikken mor ve isaretli, her yerine tiklanir."""

    def __init__(self, yazi):
        super().__init__(yazi)
        self.setObjectName("cip")
        self.setCursor(Qt.PointingHandCursor)
        self.toggled.connect(lambda x: self.setText(("✓  " if x else "") + yazi))

    def hitButton(self, nokta):
        return self.rect().contains(nokta)


def edit_bilgisi(x):
    """(puan | None, sure_sn, parca_sayisi)"""
    parcalar = (x["proje"] or {}).get("parcalar") or []
    puanlar = [p["puan"] for p in parcalar if isinstance(p.get("puan"), (int, float))]
    sure = sum(max(0, p["son"] - p["bas"]) / p.get("hiz", 1.0) for p in parcalar)
    return (min(10.0, sum(puanlar) / len(puanlar)) if puanlar else None), sure, len(parcalar)


def bosalt(duzen):
    while duzen.count():
        w = duzen.takeAt(0).widget()
        if w:
            w.hide()
            w.deleteLater()


class Pencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KlipBot")
        self.setWindowIcon(QIcon(str(kb.KOK / "klipbot.ico")))
        ekran = QApplication.primaryScreen().availableGeometry()  # Windows %125-150 olcekte ekran "kucuk"tur
        self.setMinimumSize(min(900, ekran.width() - 40), min(520, ekran.height() - 60))
        self.resize(min(1360, ekran.width() - 80), min(860, ekran.height() - 80))
        self.move(ekran.center() - self.rect().center())
        self.isci = Isci()
        self.parcalar, self.secili, self.kurgu_adi = [], 0, None
        self.imza = {}  # degismeyen listeleri yeniden cizmemek icin

        self.kisayollar = [("Genel", "Ctrl+K", "Komut çubuğu")]
        self.yigin = QStackedWidget()
        orta = QWidget()
        d = QHBoxLayout(orta)
        d.setContentsMargins(0, 0, 0, 0)
        d.setSpacing(0)
        d.addWidget(self.serit())
        sag = QVBoxLayout()
        sag.setContentsMargins(0, 0, 0, 0)
        sag.setSpacing(0)
        sag.addWidget(self.ust_cubuk())
        for ad, _ in SAYFALAR:
            self.yigin.addWidget(getattr(self, "s_" + ad)())
        sag.addWidget(self.yigin, 1)
        sag.addWidget(self.durum_seridi())
        d.addLayout(sag, 1)
        self.setCentralWidget(orta)
        self.fisilti = Fisilti(self)
        self.menuler()

        self.yigin.currentChanged.connect(self.hepsini_durdur)
        self.saat = QTimer(self)
        self.saat.timeout.connect(self.tik)
        self.saat.start(300)
        self.olcer = QTimer(self)
        self.olcer.timeout.connect(self.olc)
        self.olcer.start(2000)
        self.olc()
        self.git("panel")

    # ---------- cerceve ----------
    def hepsini_durdur(self, *_):
        for o in self.findChildren(Oynatici):
            o.oynat.pause()
        if self.g_bekleyen:  # yuklenen klip hazir olunca calmaya baslamasin
            self.g_bekleyen = (self.g_bekleyen[0], False)
        self.ornek_ses.stop()
        self.g_oynat_tusu.setText("▶ Oynat")

    def git(self, ad):
        self.navlar[ad].setChecked(True)
        self.nav_isaret.git(self.navlar[ad])
        self.fisilti.gizle()
        i = [a for a, _ in SAYFALAR].index(ad)
        degisti = self.yigin.currentIndex() != i
        self.yigin.setCurrentIndex(i)
        if degisti:
            belir(self.yigin.currentWidget())
        self.u_baslik.setText(dict(SAYFALAR)[ad])
        self.u_proje.setText(getattr(self, "kurgu_alt", "") if ad == "kurgu" else SAYFA_ALT[ad])
        yenile = getattr(self, "y_" + ad, None)
        if yenile:
            yenile()

    def rehber(self):
        """Acik sayfanin adim adim, hareketli rehberi; disari tiklayinca kapanir."""
        ad = SAYFALAR[self.yigin.currentIndex()][0]
        adimlar = REHBER_ADIM[ad]
        if getattr(self, "rehber_penceresi", None):
            self.rehber_penceresi.deleteLater()  # kapali rehberin saati bosa donmesin
        k = self.rehber_penceresi = QFrame(self, Qt.Popup)
        k.setObjectName("kart")
        k.setFixedWidth(340)
        v = QVBoxLayout(k)
        baslik, metin = etiket("", "altbaslik"), etiket("", "soluk")
        metin.setMinimumHeight(74)
        metin.setAlignment(Qt.AlignTop)
        resim = RehberResmi()
        noktalar = [dugme("●", ipucu=f"{n + 1}. adım", ad="cip") for n in range(len(adimlar))]
        ileri = k.ileri = dugme("İleri", ad="ana")
        k.adim = 0

        def goster(n):
            k.adim = n
            bas, yazi, resim.tur = adimlar[n]
            baslik.setText(bas)
            metin.setText(yazi)
            resim.an = 0.0
            for i, d in enumerate(noktalar):
                d.setStyleSheet(f"color:{SARI if i == n else SOLUK};padding:0 4px")
            ileri.setText("Bitir" if n == len(adimlar) - 1 else "İleri")
        for n, d in enumerate(noktalar):
            d.clicked.connect(lambda _=False, n=n: goster(n))
        ileri.clicked.connect(lambda: k.close() if k.adim == len(adimlar) - 1 else goster(k.adim + 1))
        v.addWidget(etiket(f"{dict(SAYFALAR)[ad]} rehberi", "altbaslik"))
        v.addWidget(resim)
        v.addWidget(baslik)
        v.addWidget(metin)
        v.addLayout(satir(*noktalar, None, ileri, bosluk=2))
        goster(0)
        k.adjustSize()
        alt = self.rehber_tusu.mapToGlobal(self.rehber_tusu.rect().bottomRight())
        k.move(alt.x() - k.width(), alt.y() + 6)
        k.setWindowOpacity(0)
        k.show()
        anim = QPropertyAnimation(k, b"windowOpacity", k)
        anim.setDuration(180)
        anim.setEndValue(1.0)
        anim.start()

    def serit(self):
        """Soldaki ikon seridi: logo, sayfalar, altta surum."""
        u = QFrame()
        u.setObjectName("yan")
        u.setFixedWidth(60)
        v = QVBoxLayout(u)
        v.setContentsMargins(8, 10, 8, 10)
        v.setSpacing(4)
        lg = QLabel()
        lg.setPixmap(logo(30))
        lg.setAlignment(Qt.AlignCenter)
        lg.setToolTip(f"KlipBot · {SURUM}")
        v.addWidget(lg)
        v.addSpacing(8)
        self.navlar = {}
        grup = QButtonGroup(self)
        for n, (ad, baslik) in enumerate(SAYFALAR):
            d = QToolButton()
            d.setIcon(self.serit_ikonu(ad))
            d.setIconSize(QSize(20, 20))
            d.setFixedSize(44, 40)
            d.setCheckable(True)
            d.setCursor(Qt.PointingHandCursor)
            d.setAccessibleName(baslik)
            d.setAccessibleDescription(f"Ctrl+{(n + 1) % 10}")
            d.fisilti = f"{baslik}   Ctrl+{(n + 1) % 10}"
            d.installEventFilter(self)
            d.clicked.connect(lambda _=False, a=ad: self.git(a))
            d.pressed.connect(lambda d=d: self.ikon_zipla(d))
            grup.addButton(d)
            v.addWidget(d, 0, Qt.AlignHCenter)
            self.navlar[ad] = d
        v.addStretch(1)
        self.nav_isaret = Isaretci(u, True)
        return u

    def eventFilter(self, w, olay):
        """Yan serit: ikonun uzerine gelince sayfa adi yanina kayarak cikar."""
        if hasattr(w, "fisilti"):
            if olay.type() == QEvent.Enter:
                self.fisilti.goster(w, w.fisilti)
            elif olay.type() in (QEvent.Leave, QEvent.MouseButtonPress):
                self.fisilti.gizle()
        return super().eventFilter(w, olay)

    def showEvent(self, olay):
        super().showEvent(olay)
        QTimer.singleShot(0, lambda: self.nav_isaret.git(next((d for d in self.navlar.values() if d.isChecked()), None)))

    def ikon_zipla(self, d):
        canlandir(d, 320, lambda x: d.setIconSize(QSize(20, 20) * (1 + 0.25 * math.sin(math.pi * x))))

    def serit_ikonu(self, ad):
        """Secili degilken soluk cizgi, seciliyken vurgu renginde dolu ikon."""
        i = QIcon(ikon_resmi(ad, T["muted"], 80))
        i.addPixmap(ikon_resmi(ad, T["accent"], 80, True), QIcon.Normal, QIcon.On)
        return i

    def ust_cubuk(self):
        """Tek satir: menu, sayfa basligi ve aciklamasi, komut arama, geri/yinele, Rehber, gostergeler, ana eylem."""
        u = QFrame()
        u.setObjectName("ust")
        u.setFixedHeight(52)
        h = QHBoxLayout(u)
        h.setContentsMargins(10, 0, 12, 0)
        h.setSpacing(8)
        self.mbar = QMenu(self)  # Dosya, Duzen, Klip... tek dugmede; kisayollar pencereye eklenir
        menu_tusu = QToolButton()
        menu_tusu.setText("☰")
        menu_tusu.setToolTip("Menü: Dosya, Düzen, Klip, Görünüm, Sekans, Pencere, Yardım")
        menu_tusu.setAccessibleName("Menü")
        menu_tusu.setFixedSize(32, 30)
        menu_tusu.setPopupMode(QToolButton.InstantPopup)
        menu_tusu.setMenu(self.mbar)
        menu_tusu.setStyleSheet("QToolButton{border:1px solid #2a3048;border-radius:8px;font-size:15px}QToolButton::menu-indicator{image:none}")
        self.u_baslik = etiket("", "sayfabasi", False)
        self.u_proje = etiket("", "soluk", False)
        self.u_proje.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        h.addWidget(menu_tusu)
        h.addSpacing(6)
        h.addWidget(self.u_baslik)
        h.addWidget(self.u_proje, 1)
        self.komut = QLineEdit()
        self.komut.setObjectName("komut")
        self.komut.setPlaceholderText("Ara veya komut yaz…   Ctrl+K")
        self.komut.setClearButtonEnabled(True)
        self.komut.setAccessibleName("Komut çubuğu")
        self.komutlar = {**{f"{b} sayfası": (lambda a=a: self.git(a)) for a, b in SAYFALAR},
                         "Yeni tarama": lambda: self.git("kaynak"), "Otomatik başlat": self.otomatik_edit,
                         "Videoyu oluştur": self.kurgu_olustur, "Yeni sürüm olarak kaydet": self.kurgu_kaydet,
                         "Son 3 editi Discord'a gönder": self.ucunu_gonder, "Editler klasörünü aç": lambda: klasor_ac(kb.VIDEOLAR),
                         "Klipler klasörünü aç": lambda: klasor_ac(kb.KLIPLER), "Duraklat / devam et": self.duraklat,
                         "İptal et": self.iptal, "Güncellemeleri denetle": self.guncelleme_denetle, "Günlük dosyasını aç": self.gunluk_ac}
        tamam = QCompleter(list(self.komutlar), self.komut)
        tamam.setCaseSensitivity(Qt.CaseInsensitive)
        tamam.setFilterMode(Qt.MatchContains)
        tamam.activated.connect(self.komut_calistir)
        self.komut.setCompleter(tamam)
        self.komut.returnPressed.connect(lambda: self.komut_calistir(self.komut.text()))
        QShortcut(QKeySequence("Ctrl+K"), self, activated=lambda: (self.komut.setFocus(), self.komut.selectAll()))
        h.addWidget(self.komut)
        for yazi, is_, ipucu in (("↶", lambda: (self.git("kurgu"), self.geri_al()), "Kurguda geri al (Ctrl+Z)"),
                                 ("↷", lambda: (self.git("kurgu"), self.ileri_al()), "Kurguda yinele (Ctrl+Y)")):
            d = dugme(yazi, is_, ipucu=ipucu)
            d.setFixedSize(32, 30)
            d.setStyleSheet("padding:0;font-size:14px")
            h.addWidget(d)
        self.rehber_tusu = dugme("Rehber", self.rehber, ipucu="Bu sayfa nasıl kullanılır?")
        h.addWidget(self.rehber_tusu)
        self.gostergeler = [Gosterge("GPU", MOR), Gosterge("CPU", MAVI), Gosterge("RAM", MINT)]
        for w in self.gostergeler:
            h.addWidget(w)
        h.addWidget(dugme("Videoyu oluştur", self.kurgu_olustur, "ana", ipucu="Kurgudaki editten videoyu üretir"))
        self.sayac, self.gpu = None, None
        threading.Thread(target=self.gpu_izle, daemon=True).start()
        return u

    def komut_calistir(self, yazi):
        f = self.komutlar.get(yazi) or next((f for ad, f in self.komutlar.items() if yazi and yazi.casefold() in ad.casefold()), None)
        if f:
            self.komut.clear()
            self.komut.clearFocus()
            QTimer.singleShot(0, f)  # tamamlayici kapandiktan sonra

    def durum_seridi(self):
        """Alttaki islem hatti: ince ilerleme cizgisi, durum, sekiz adim, ayrinti, duraklat/iptal."""
        u = QFrame()
        u.setObjectName("hat")
        v = QVBoxLayout(u)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.ilerleme = QProgressBar()
        self.ilerleme.setFixedHeight(2)
        self.ilerleme.setStyleSheet("QProgressBar{border-radius:0;background:transparent;min-height:2px;max-height:2px}QProgressBar::chunk{border-radius:0}")
        v.addWidget(self.ilerleme)
        h = QHBoxLayout()
        h.setContentsMargins(12, 5, 12, 6)
        h.setSpacing(6)
        self.asama = etiket("", "", False)
        h.addWidget(self.asama)
        h.addSpacing(6)
        self.adimlar = []
        for ad in ADIM_KISA:
            e = etiket(f"●  {ad}", "adim", False)
            e.setToolTip(ad)
            self.adimlar.append(e)
            h.addWidget(e)
        self.detay = etiket("", "soluk", False)
        self.detay.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.detay.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        h.addWidget(self.detay, 1)
        self.dur_tusu = dugme("Duraklat", self.duraklat)
        self.iptal_tusu = dugme("İptal et", self.iptal, "tehlike")
        self.sorun_tusu = dugme("", self.sorunlar_penceresi, ipucu="Son sorunları göster")
        self.sorun_tusu.setStyleSheet("padding:3px 10px;font-size:11px;color:#ffb86b;border-color:#ffb86b")
        self.sorun_tusu.hide()
        h.addWidget(self.sorun_tusu)
        for w in (self.dur_tusu, self.iptal_tusu):
            w.setStyleSheet("padding:3px 10px;font-size:11px")
            h.addWidget(w)
        v.addLayout(h)
        return u

    def hat_boya(self, adim, aktif):
        for n, e in enumerate(self.adimlar):
            durum = ("bitti" if n < adim else "simdi" if n == adim else "") if aktif else "bitti"
            if e.property("durum") != durum:
                e.setProperty("durum", durum)
                e.style().unpolish(e)
                e.style().polish(e)
                degisti = True
        if locals().get("degisti"):
            self.menu_olcekle()

    def tema_sec(self, ad):
        eski = kb.ayarlar().get("tema") or "Grafit"
        if ad != eski and self.sor(f"{ad} teması için program yeniden açılsın mı?"):
            self.ayar_yaz(tema=ad)
            self.yeniden = True  # renkler acilista uygulanir
            self.close()

    def gpu_izle(self):
        """nvidia-smi yavas olabilir: ayri is parcaciginda okunur. Kart yoksa gosterge gizli kalir."""
        while True:
            try:
                r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                                   capture_output=True, text=True, timeout=5, creationflags=kb.BAYRAK)
                self.gpu = int(r.stdout.split()[0])
            except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
                self.gpu = None
                return
            time.sleep(3)

    def olc(self):
        cpu, ram, self.sayac = sistem_olc(self.sayac)
        for g, deger in zip(self.gostergeler, (self.gpu, cpu, ram)):
            g.koy(deger)

    def menuler(self):
        def m(ad, *ogeler):
            menu = self.mbar.addMenu(ad)
            for o in ogeler:
                if not o:
                    menu.addSeparator()
                    continue
                a = QAction(o[0], self)
                a.triggered.connect(lambda _=False, f=o[1]: f())
                if len(o) > 2:
                    a.setShortcut(o[2])
                    self.addAction(a)  # menu kapaliyken de kisayol calissin
                    self.kisayollar.append(("Genel", o[2], o[0]))
                menu.addAction(a)
        m("Dosya", ("Yeni tarama", lambda: self.git("kaynak"), "Ctrl+N"), ("Editler klasörünü aç", lambda: klasor_ac(kb.VIDEOLAR)),
          ("Klipler klasörünü aç", lambda: klasor_ac(kb.KLIPLER)), None, ("Çıkış", self.close, "Ctrl+Q"))
        m("Düzen", ("Ayarlar", lambda: self.git("ayarlar"), "Ctrl+,"), ("Kurgu", lambda: self.git("kurgu")))
        m("Klip", ("Çizgiden böl", self.parca_bol), ("Çoğalt", self.parca_cogalt), ("Sil", self.parca_sil),
          ("Ses efekti ekle", self.ses_ekle))
        m("Görünüm", *[(b, lambda a=a: self.git(a), f"Ctrl+{(i + 1) % 10}") for i, (a, b) in enumerate(SAYFALAR)],
          None, ("Tam ekran", lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen(), "F11"),
          None, ("Kurgu: sol paneli gizle / göster", lambda: (self.git("kurgu"), self.panel_degis("sol")), "Ctrl+["),
          ("Kurgu: denetçiyi gizle / göster", lambda: (self.git("kurgu"), self.panel_degis("sag")), "Ctrl+]"),
          ("Kurgu: tam ekran önizleme", lambda: (self.git("kurgu"), self.tam_onizleme()), "Ctrl+Shift+F"))
        m("Sekans", ("Yeni sürüm olarak kaydet", self.kurgu_kaydet), ("Videoyu oluştur", self.kurgu_olustur), None, ("Otomatik başlat", self.otomatik_edit), ("Duraklat / devam et", self.duraklat),
          ("İptal et", self.iptal), None, ("Modeller", lambda: self.git("zeka")))
        m("Pencere", ("Günlük dosyasını aç", self.gunluk_ac),
          ("Geçici dosyaları temizle", self.temizle))
        m("Yardım", ("Kısayollar", self.kisayol_penceresi, "F1"), ("Sorunlar", self.sorunlar_penceresi), ("Yenilikler", self.yenilikler_penceresi),
          ("Kurulum asistanı", self.asistan), ("Güncellemeleri denetle", lambda: (self.git("ayarlar"), self.sekmeler.setCurrentIndex(self.sekmeler.count() - 1), self.guncelleme_denetle())), ("Hakkında", lambda: QMessageBox.about(
            self, "KlipBot", "KlipBot 2.0\nYayın kliplerinden dikey edit hazırlar. Her şey bu bilgisayarda çalışır.")))

    def uyar(self, metin):
        QMessageBox.information(self, "KlipBot", metin)

    def bildir(self, metin, tur="bilgi", eylem=None, eylem_adi=""):
        """Sag altta kisa bildirim; pencereyi kapatmadan kaybolur."""
        b = Bildirim(self, metin, tur, eylem, eylem_adi)
        b.show()
        self.bildirim_diz()
        if sys.modules["ui"].ANIM:  # sagdan kayarak belirir
            e = QGraphicsOpacityEffect(b)
            b.setGraphicsEffect(e)
            hedef = b.pos()
            canlandir(b, 320, lambda x: (e.setOpacity(x), b.move(hedef.x() + round(60 * (1 - x)), b.y())),
                      bitti=lambda: b.setGraphicsEffect(None))

    def bildirim_diz(self):
        y = self.height() - 56  # alt islem hattinin ustu
        for b in reversed([c for c in self.findChildren(Bildirim) if c.isVisible()]):
            b.adjustSize()
            y -= b.height() + 8
            b.move(self.width() - b.width() - 18, y)
            b.raise_()

    def kisayol_penceresi(self):
        d = QDialog(self)
        d.setWindowTitle("Kısayollar")
        d.resize(560, 620)
        t = QTableWidget(0, 3)
        t.setHorizontalHeaderLabels(["Nerede", "Tuş", "Ne yapar"])
        t.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        t.setColumnWidth(0, 80)
        t.setColumnWidth(1, 150)
        t.verticalHeader().hide()
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        goruldu = []
        for yer, tus, ne in self.kisayollar:
            if (yer, tus) not in goruldu:
                goruldu.append((yer, tus))
                t.insertRow(t.rowCount())
                for j, x in enumerate((yer, tus, ne)):
                    t.setItem(t.rowCount() - 1, j, QTableWidgetItem(x))
        v = QVBoxLayout(d)
        ekle(v, etiket("Kurgu kısayolları zaman çizgisine bir kez tıkladıktan sonra çalışır; yazı kutusundayken tuşlar yazı yazar.", "soluk"),
             t, satir(None, dugme("Kapat", d.accept, "ana")))
        d.exec()

    def sorunlar(self, adet=200):
        """Gunlukteki son sorunlar: atlanan klip, hata, gonderilemedi, indirilemedi."""
        try:
            with open(kb.KOK / "klipbot.log", "rb") as f:
                f.seek(max(0, f.seek(0, 2) - 200_000))
                satirlar = f.read().decode("utf-8", "replace").splitlines()
        except OSError:
            return []
        desen = re.compile(r"atland|hata|gonderilemedi|indirilemedi|başarısız|basarisiz|Traceback|Error|alınamadı|acilamadi", re.I)
        return [x for x in satirlar if desen.search(x) and not x.startswith((" ", "\t"))][-adet:]

    def sorunlar_penceresi(self):
        d = QDialog(self)
        d.setWindowTitle("Sorunlar")
        d.resize(780, 520)
        liste = QListWidget()
        sorun = self.sorunlar()
        liste.addItems(list(reversed(sorun)) or ["Kayıtlı sorun yok."])
        v = QVBoxLayout(d)
        ekle(v, etiket("Günlükteki son sorunlar, en yenisi üstte. Tam kayıt için günlük dosyasını aç.", "soluk"), liste,
             satir(dugme("Günlük dosyasını aç", self.gunluk_ac), None, dugme("Kapat", d.accept, "ana")))
        self.imza["sorun_gorulen"] = len(sorun)
        d.exec()

    def yenilikler_penceresi(self):
        d = QDialog(self)
        d.setWindowTitle("Yenilikler")
        d.resize(700, 520)
        liste = QListWidget()
        liste.setWordWrap(True)
        liste.addItem("Yükleniyor…")
        v = QVBoxLayout(d)
        ekle(v, etiket(f"Açık olan sürüm: {SURUM}. Son güncellemelerde değişenler:", "soluk"), liste, satir(None, dugme("Kapat", d.accept, "ana")))

        def bitti(notlar, hata):
            try:
                liste.clear()
                liste.addItems(notlar or [f"Sürüm notları alınamadı: {hata}" if hata else "Not yok."])
            except RuntimeError:  # pencere kapandi
                pass
        self.isci(guncelle.notlar, bitti)
        d.exec()

    def sor(self, metin):
        return QMessageBox.question(self, "KlipBot", metin) == QMessageBox.Yes

    def baslat(self, *a, is_=None, git="analiz"):
        if not arka_planda(*a, is_=is_):
            return self.uyar("Şu an başka bir iş sürüyor. Bitmesini bekle ya da iptal et.")
        if git:
            self.son_is = (a, is_)
            self.git(git)

    def yeniden_baslat(self):
        if self.istek_penceresi():
            a, is_ = getattr(self, "son_is", ((), None))
            self.baslat(*a, is_=is_)

    def istek_penceresi(self):
        """Edit baslamadan once: yapay zekadan nasil bir edit istendigi. Vazgecilirse False."""
        if kb.DURUM["aktif"]:
            self.uyar("Şu an başka bir iş sürüyor. Bitmesini bekle ya da iptal et.")
            return False
        d = QDialog(self)
        d.setWindowTitle("Nasıl bir edit istiyorsun?")
        d.resize(720, 560)
        metin = QPlainTextEdit(kb.ayarlar()["kurallar"] or KURAL_SABLONU)
        v = QVBoxLayout(d)
        v.addWidget(etiket("Yapay zeka klipleri seçerken ve efekt, geçiş ve ses efekti önerirken buna bakar. İstediğin gibi değiştir.", "soluk"))
        v.addWidget(metin, 1)
        v.addLayout(satir(dugme("Hazır metne dön", lambda: metin.setPlainText(KURAL_SABLONU)), None,
                          dugme("Vazgeç", d.reject), dugme("Devam et", d.accept, "ana")))
        if not d.exec():
            return False
        self.ayar_yaz(kurallar=metin.toPlainText().strip())
        return True

    def otomatik_edit(self):
        if self.istek_penceresi():
            self.baslat()

    def duraklat(self):
        if kb.DURUM["aktif"]:
            kb.DURUM["duraklat"] = not kb.DURUM.get("duraklat")

    def iptal(self):
        if kb.DURUM["aktif"] and self.sor("Süren iş iptal edilsin mi?"):
            kb.DURUM.update(iptal=True, detay="durduruluyor")

    def gunluk_ac(self):
        if os.name == "nt" and (kb.KOK / "klipbot.log").exists():
            os.startfile(kb.KOK / "klipbot.log")

    def temizle(self):
        if kb.DURUM["aktif"]:
            return self.uyar("Önce süren işi durdur.")
        if self.sor("İndirilen geçici dosyalar silinsin mi? Editler ve kaydedilen klipler kalır."):
            shutil.rmtree(kb.KOK / "calisma", ignore_errors=True)

    # ---------- panel ----------
    def sayac_karti(self, ad, renk, simge):
        kutu = QLabel()
        kutu.setPixmap(ikon(simge, renk, 64).pixmap(28, 28))
        sayi, alt = etiket("0", "", False), etiket("", "soluk", False)
        kutu.setPixmap(ikon(simge, renk, 64).pixmap(18, 18))
        sayi.setStyleSheet("font-size:26px;font-weight:700")
        k = kart("", satir(kutu, etiket(ad, "soluk", False), None, bosluk=8), sayi, alt)
        k.icerik.setSpacing(4)
        k.icerik.setContentsMargins(14, 12, 14, 12)
        k.sayi, k.alt = sayi, alt
        return canli(k)

    def s_panel(self):
        s, v = sayfa("Panel", "")
        # baslat cubugu
        self.p_saat = QComboBox()
        for saat, yazi in ((24, "Son 24 saat"), (72, "Son 3 gün"), (168, "Son 7 gün"), (720, "Son 30 gün")):
            self.p_saat.addItem(yazi, saat)
        kayitli = kb.ayarlar()["saat"]
        if self.p_saat.findData(kayitli) < 0:
            self.p_saat.addItem(f"Son {kayitli} saat", kayitli)
        self.p_saat.setCurrentIndex(self.p_saat.findData(kayitli))
        self.p_saat.activated.connect(lambda _: self.ayar_yaz(saat=self.p_saat.currentData()))
        self.p_sonuc = etiket("", "soluk", False)
        self.p_sonuc.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        bar = kart("", satir(etiket("Zaman", "soluk", False), self.p_saat, dugme("Otomatik başlat", self.otomatik_edit, "ana"),
                             dugme("Klip ve yayın seçerek başlat", lambda: self.git("kaynak")), None, self.klasor_dugmeleri(), bosluk=8),
                   self.p_sonuc)
        bar.icerik.setContentsMargins(10, 8, 10, 8)
        bar.icerik.setSpacing(6)
        self.p_kartlar = [self.sayac_karti(*x) for x in (("İşlenen klip", MOR, "editler"), ("Hazır edit", MINT, "kurulum"),
                                                        ("Seçilen an", MAVI, "kurgu"), ("Ortalama süre", SARI, "gecmis"))]
        # su an: son kare, durum, gunluk
        self.p_kare = Resim(300)
        self.p_kare.setFixedWidth(170)
        self.p_kare.tiklandi.connect(lambda: self.git("analiz"))
        self.p_durum = etiket("Boşta", "", False)
        self.p_durum.setStyleSheet("background:rgba(182,242,74,.12);color:#d8f99a;border-radius:10px;padding:2px 10px;font-size:11px;font-weight:700")
        self.p_is = etiket("", "altbaslik", False)
        self.p_is.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.p_detay = etiket("", "soluk")
        self.p_bar = QProgressBar()
        self.p_bar.setTextVisible(False)
        self.p_bar.setFixedHeight(4)
        self.p_gunluk = QPlainTextEdit()
        self.p_gunluk.setReadOnly(True)
        self.p_gunluk.setStyleSheet("font-family:Consolas,'Cascadia Mono',monospace;font-size:11px")
        self.p_gece = dugme("", self.gece_modu, "ana")
        self.p_gece_yazi = etiket("", "soluk", False)
        self.p_gece_yazi.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.p_gece_yazi.setMinimumWidth(200)
        gece_baslik = etiket("Gece modu", "", False)
        gece_baslik.setStyleSheet("color:@accent;font-weight:700")
        sag_sutun = QVBoxLayout()
        sag_sutun.setSpacing(10)
        ekle(sag_sutun, satir(self.p_durum, self.p_is, None, dugme("Analize git →", lambda: self.git("analiz")), bosluk=8),
             self.p_detay, self.p_bar)
        sag_sutun.addWidget(self.p_gunluk, 1)
        gece = satir(gece_baslik, bosluk=10)
        gece.addWidget(self.p_gece_yazi, 1)
        gece.addWidget(self.p_gece)
        ekle(sag_sutun, gece)
        icerik = QHBoxLayout()
        icerik.setSpacing(14)
        icerik.addWidget(self.p_kare, 0, Qt.AlignTop)
        icerik.addLayout(sag_sutun, 1)
        su_an = kart("Şu an", icerik)
        sol = QVBoxLayout()
        sol.setSpacing(14)
        ekle(sol, bar, satir(*self.p_kartlar, bosluk=10))
        sol.addWidget(su_an, 1)
        # sag: son editler
        self.p_son = QListWidget()
        self.p_son.setIconSize(QSize(36, 64))
        self.p_son.setSpacing(1)
        self.p_son.setStyleSheet("QListWidget::item{padding:4px;border-radius:8px}")
        self.p_son.itemDoubleClicked.connect(lambda o: (self.git("editler"), self.e_goster(o.data(Qt.UserRole))))
        self.p_son_bos = etiket("Henüz hazır edit yok.", "soluk")
        son = kart("", satir(etiket("Son editler", "altbaslik", False), None, dugme("Tümü →", lambda: self.git("editler")), bosluk=6),
                   self.p_son_bos, self.p_son, dugme("Son 3'ü Discord'a gönder", self.ucunu_gonder, "ana"))
        son.icerik.setStretchFactor(self.p_son, 1)
        son.setFixedWidth(380)
        govde = QHBoxLayout()
        govde.setSpacing(14)
        govde.addLayout(sol, 1)
        govde.addWidget(son)
        v.addLayout(govde, 1)
        self.p_akis = []  # is akisi artik alttaki islem hattinda
        return s

    def panel_tik(self):
        d = kb.DURUM
        aktif = d["aktif"]
        self.p_durum.setText("Çalışıyor" if aktif and not d.get("duraklat") else "Duraklatıldı" if aktif else "Boşta")
        self.p_is.setText(f"{kb.ADIMLAR[d['adim']][0]} · %{d['yuzde']}" if aktif else "Şu an çalışan iş yok")
        self.p_detay.setText(d["detay"] if aktif else (d.get("sonuc") or "Bir iş başlayınca adımlar, işlenen klip ve günlük burada görünür."))
        self.p_bar.setValue(d["yuzde"] if aktif else 0)
        self.p_bar.setVisible(aktif)
        try:
            with open(kb.KOK / "klipbot.log", "rb") as f:
                f.seek(max(0, f.seek(0, 2) - 2500))
                metin = "\n".join(f.read().decode("utf-8", "replace").splitlines()[-14:])
        except OSError:
            metin = "Günlük boş."
        if metin != self.imza.get("gunluk_panel"):
            self.imza["gunluk_panel"] = metin
            self.p_gunluk.setPlainText(metin)
            self.p_gunluk.verticalScrollBar().setValue(self.p_gunluk.verticalScrollBar().maximum())

    def gece_modu(self):
        self.ayar_yaz(otomatik=not kb.ayarlar()["otomatik"])
        self.y_panel()

    def akis_boya(self):
        d = kb.DURUM
        durum = (d["aktif"], d["adim"])
        if durum == self.imza.get("akis"):
            return
        self.imza["akis"] = durum
        for i, (cubuk, yazi, renk) in enumerate(self.p_akis):
            r = QColor(renk)
            sonuk = d["aktif"] and i > d["adim"]  # is surerken siradaki adimlar soluk
            cubuk.setStyleSheet(f"background:rgba({r.red()},{r.green()},{r.blue()},{70 if sonuk else 255});border-radius:2px")
            yazi.setStyleSheet(f"color:{'#c3c9e6' if sonuk else renk};font-weight:{900 if d['aktif'] and i == d['adim'] else 700}")

    def klasor_dugmeleri(self):
        w = QWidget()
        self.__dict__.setdefault("klasor_kutulari", []).append(w)  # dar pencerede gizlenir
        h = satir(*[dugme(f"📂  {ad}", lambda y=y: klasor_ac(y), ipucu=str(y)) for ad, y in
                    (("Editler", kb.VIDEOLAR), ("Klipler", kb.KLIPLER), ("Tüm çıktılar", kb.CIKTI))], None)
        h.setContentsMargins(0, 0, 0, 0)
        w.setLayout(h)
        return w

    def y_panel(self):
        e, rapor = editler(), self.klip_raporu()
        sureler = [edit_bilgisi(x)[1] for x in e if x["proje"]]
        ort = sum(sureler) / len(sureler) if sureler else 0
        veriler = ((len(rapor), "son çalıştırma"), (sum(1 for x in e if x["video"]), "videolar klasöründe"),
                   (sum(1 for k in rapor if k.get("secildi")), "edite giren klip"),
                   (f"{ort:.0f} sn" if ort else "–", "edit başına"))
        for k, (sayi, alt) in zip(self.p_kartlar, veriler):
            sayi_yaz(k.sayi, sayi)
            k.alt.setText(alt)
        acik = kb.ayarlar()["otomatik"]
        self.p_gece.setText("Durdur" if acik else "Başlat")
        self.p_gece.setObjectName("tehlike" if acik else "ana")
        self.p_gece.style().unpolish(self.p_gece)
        self.p_gece.style().polish(self.p_gece)
        self.p_gece_yazi.setText("Açık: yayın bitince editler kendiliğinden hazırlanır. Program açık kalmalı."
                                 if acik else "Yayın bitince editleri kendisi hazırlar ve masaüstündeki KlipBot klasörüne koyar.")
        self.akis_boya()
        videolar = [x for x in e if x["video"]]
        imza = [(str(x["video"]), x["zaman"]) for x in videolar[:12]]
        if imza != self.imza.get("panel_son"):
            self.imza["panel_son"] = imza
            self.p_son.clear()
            gonderilen = kb.gonderilenler()
            for x in videolar[:12]:
                puan, sure, _ = edit_bilgisi(x)
                oyun = (x["proje"] or {}).get("oyun") or ""
                alt = " · ".join(y for y in (oyun, f"{int(sure) // 60:02d}:{int(sure) % 60:02d}" if sure else "",
                                             time.strftime("%d.%m %H:%M", time.localtime(x["zaman"])), "✓ Discord" if x["ad"] in gonderilen else "") if y)
                o = QListWidgetItem(QIcon(kapak(x["video"])), f"{x['ad']}" + (f"   {puan:.1f}".replace(".", ",") if puan is not None else "") + f"\n{alt}")
                o.setData(Qt.UserRole, x["video"])
                o.setToolTip("Çift tıkla: Editler'de aç")
                self.p_son.addItem(o)
            self.p_kare.koy(kapak(videolar[0]["video"]) if videolar else QPixmap())
        self.p_son.setVisible(bool(videolar))
        self.p_son_bos.setVisible(not videolar)
        self.p_sonuc.setText(kb.DURUM.get("sonuc") or f"Henüz bir iş çalışmadı. 'Otomatik başlat' son {kb.ayarlar()['saat']} saatin kliplerini işler.")
        self.panel_tik()

    def klip_raporu(self):
        try:
            return json.loads((kb.KOK / "son_klipler.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    # ---------- kaynak ----------
    def s_kaynak(self):
        s, v = sayfa("Kaynak", "")
        self.k_sekme = Sekmeler()
        self.k_saat = QComboBox()
        secenekler = {24: "Son 24 saat", 72: "Son 3 gün", 168: "Son 7 gün", 720: "Son 30 gün"}
        kayitli = kb.ayarlar()["saat"]
        secenekler.setdefault(kayitli, f"Son {kayitli} saat")  # Ayarlar'dan girilen ozel deger
        for saat, yazi in sorted(secenekler.items()):
            self.k_saat.addItem(yazi, saat)
        self.k_saat.setCurrentIndex(self.k_saat.findData(kayitli))
        a_ = kb.ayarlar()
        kanal = etiket(" · ".join(x for x in (f"Twitch: {a_['twitch']}" if a_["twitch"] else "", f"Kick: {a_['kick']}" if a_["kick"] else "") if x)
                       or "Kanal girilmedi (Ayarlar > Kanal ve marka)", "soluk", False)
        self.k_kanal = kanal
        baslik_k = etiket("Kaynak", "", False)
        baslik_k.setStyleSheet("font-weight:700")
        ust = kart("", satir(baslik_k, kanal, None, etiket("Zaman", "soluk", False), self.k_saat,
                             dugme("Klipleri tara", lambda: self.tara("klip"), "ana"), dugme("Geçmiş yayınları tara", lambda: self.tara("yayin")), bosluk=8))
        ust.icerik.setContentsMargins(12, 8, 10, 8)
        ekle(v, ust)

        klipler = QWidget()
        kv = QVBoxLayout(klipler)
        kv.setContentsMargins(0, 0, 0, 0)
        kv.setSpacing(12)
        self.k_oyun, self.k_sirala = QComboBox(), QComboBox()
        self.k_oyun.setMinimumWidth(220)
        self.k_sirala.addItem("İzlenme", "izlenme")
        self.k_sirala.addItem("Başlık", "baslik")
        for kutu in (self.k_oyun, self.k_sirala):
            kutu.activated.connect(lambda _: self.klip_diz())
        ekle(kv, satir(etiket("Oyun", "soluk", False), self.k_oyun, etiket("Sırala", "soluk", False), self.k_sirala, None,
                       dugme("Görünenlerin tümünü seç", self.tumunu_sec), dugme("Seçimi temizle", self.secimi_sil)))
        self.k_bos = BosDurum("Henüz klip yok", "Kanalının son kliplerini getirmek için 'Klipleri tara'ya bas. Klipler burada görselleriyle listelenir; "
                              "istediklerini seçip edite gönderirsin.", "Klipleri tara", lambda: self.tara("klip"), "kaynak")
        izgara = QWidget()
        self.k_izgara = QGridLayout(izgara)
        self.k_izgara.setContentsMargins(0, 0, 0, 0)
        self.k_izgara.setSpacing(12)
        for i in range(4):
            self.k_izgara.setColumnStretch(i, 1)
        self.klipler, self.klip_kartlari, self.secilen = [], [], set()
        self.k_sayac = etiket("0 klip seçili", "altbaslik", False)
        alt = kart("", satir(self.k_sayac, etiket("karta tıklayınca seçilir", "soluk", False), None,
                             dugme("Seçilenleri analiz et  →", self.secilenleri_isle, "ana")))
        ekle(kv, self.k_bos, izgara, alt, None)
        self.k_sekme.addTab(klipler, "Klipler")

        yayin = QWidget()
        yv = QVBoxLayout(yayin)
        yv.setContentsMargins(0, 0, 0, 0)
        kutu = QWidget()
        self.k_yayinlar = QVBoxLayout(kutu)
        self.k_yayinlar.setContentsMargins(0, 0, 0, 0)
        self.k_yayinlar.setSpacing(14)
        self.yayin_kartlari = []
        self.k_yayin_bos = etiket("'Geçmiş yayınları tara'ya basınca yayınların burada listelenir.", "bilgi")
        ekle(yv, etiket("Bir oyuna tıkla, o bölümden edit hazırlansın.", "soluk"), self.k_yayin_bos, kutu, None)
        self.k_sekme.addTab(yayin, "Geçmiş yayınlar")

        link = QWidget()
        lv = QVBoxLayout(link)
        lv.setContentsMargins(0, 0, 0, 0)
        self.k_link = QPlainTextEdit()
        self.k_link.setPlaceholderText("Twitch / Kick klip linkleri, her satıra bir tane")
        self.k_link.setFixedHeight(140)
        ekle(lv, self.k_link, satir(None, dugme("Ekle ve edit hazırla", self.link_isle, "ana")), None)
        self.k_sekme.addTab(link, "Linkler")
        ekle(v, self.k_sekme, None)
        return s

    def klip_diz(self):
        """Suzgec ve siralamaya gore kartlari yeniden dizer; secim korunur."""
        bosalt(self.k_izgara)
        oyun = self.k_oyun.currentData()
        gorunen = [k for k in self.klipler if oyun is None or k["oyun"] == oyun]
        if self.k_sirala.currentData() == "izlenme":
            gorunen.sort(key=lambda k: -(k["izlenme"] or 0))
        else:
            gorunen.sort(key=lambda k: k["baslik"].lower())
        self.klip_kartlari = []
        for n, k in enumerate(gorunen):
            w = QFrame()
            w.setObjectName("kart")
            v = QVBoxLayout(w)
            v.setContentsMargins(0, 0, 0, 10)
            v.setSpacing(4)
            w.resim = Resim(130, n)
            w.klip = k
            canli(w)
            baslik, alt = etiket(k["baslik"], "", False), etiket(" · ".join(x for x in (
                k["kim"], k["oyun"] or "Bilinmeyen oyun", f"{k['izlenme']} izlenme" if k["izlenme"] else "") if x), "soluk", False)
            for e in (baslik, alt):
                e.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
                e.setContentsMargins(10, 0, 10, 0)
                e.setToolTip(e.text())
            baslik.setStyleSheet("font-weight:700")
            ekle(v, w.resim, baslik, alt)
            w.resim.tiklandi.connect(lambda w=w: self.klip_sec(w))
            if not k["pix"].isNull():
                w.resim.koy(k["pix"])
            self.klip_kartlari.append(w)
            self.boya(w)
            self.k_izgara.addWidget(w, n // 4, n % 4)
        self.k_bos.setVisible(not gorunen)
        self.secim_yaz()

    def boya(self, w):
        secili = w.klip["id"] in self.secilen
        w.resim.sol = "Seçili" if secili else ""
        w.resim.update()
        w.setStyleSheet("#kart{border:2px solid " + ("#3ddc97" if secili else "#3a4268") + "}")

    def klip_sec(self, w):
        self.secilen ^= {w.klip["id"]}
        self.boya(w)
        self.secim_yaz()

    def secim_yaz(self):
        self.k_sayac.setText(f"{len(self.secilen)} klip seçili")

    def tumunu_sec(self):
        self.secilen |= {w.klip["id"] for w in self.klip_kartlari}
        for w in self.klip_kartlari:
            self.boya(w)
        self.secim_yaz()

    def secimi_sil(self):
        self.secilen.clear()
        for w in self.klip_kartlari:
            self.boya(w)
        self.secim_yaz()

    def secilenleri_isle(self):
        if not self.secilen:
            return self.uyar("Önce en az bir klip kartına tıklayıp seç.")
        secim = {}
        for oyun, sira in self.secilen:
            secim.setdefault(oyun, set()).add(sira)
        if self.istek_penceresi():
            self.baslat(None, "", None, None, None, secim)

    def klip_resmi(self, k, url):
        """Klip gorseli bir kez iner; kart yeniden dizilse de saklanir."""
        ben = self

        class Alici:
            def setIcon(self, _, simge):
                k["pix"] = simge.pixmap(640, 640)
                for w in ben.klip_kartlari:
                    if w.klip is k:
                        w.resim.koy(k["pix"])
        self.resim(Alici(), url)

    def tara(self, ne):
        self.ayar_yaz(saat=self.k_saat.currentData())
        self.baslat(self.k_saat.currentData(), ne, is_=kb.oyunlari_tara, git=None)

    def link_isle(self):
        metin = self.k_link.toPlainText().strip()
        if not metin:
            return self.uyar("Önce en az bir klip linki yapıştır.")
        if self.istek_penceresi():
            self.baslat(None, metin)

    def kaynak_tik(self):
        oyunlar, yayinlar = kb.DURUM.get("oyunlar"), kb.DURUM.get("yayinlar")
        if oyunlar is not None and self.imza.get("oyun") is not oyunlar:
            self.imza["oyun"] = oyunlar
            self.klipler, self.secilen = [], set()
            self.k_oyun.clear()
            self.k_oyun.addItem("Tüm oyunlar", None)
            for oyun, adet, _, bilgi in oyunlar:
                self.k_oyun.addItem(f"{oyun or 'Bilinmeyen oyun'} ({adet})", oyun)
                for i, b in enumerate(bilgi):
                    k = {"id": (oyun, i), "oyun": oyun, "baslik": b["baslik"], "kim": b["kim"], "izlenme": b["izlenme"], "pix": QPixmap()}
                    self.klipler.append(k)
                    self.klip_resmi(k, b["gorsel"])
            self.klip_diz()
            self.k_sekme.setCurrentIndex(0)
        if yayinlar is not None and self.imza.get("yayin") is not yayinlar:
            self.imza["yayin"] = yayinlar
            if oyunlar is None or not oyunlar:
                self.k_sekme.setCurrentIndex(1)
            for eski in self.yayin_kartlari:
                eski.hide()
                eski.deleteLater()
            self.yayin_kartlari = [yayin_karti(i, y, self.yayin_secildi) for i, y in enumerate(yayinlar)]
            self.k_yayin_bos.setVisible(not yayinlar)
            for k, y in zip(self.yayin_kartlari, yayinlar):
                self.k_yayinlar.addWidget(k)
                self.resim(k.gorsel, y["gorsel"])

    def resim(self, oge, url):
        """Kucuk gorseli arka planda indirip listedeki satira koyar."""
        url = str(url or "")
        for yer, boy in (("width", "320"), ("height", "180")):
            url = url.replace("%{" + yer + "}", boy).replace("{" + yer + "}", boy)
        if not url.startswith("https://"):
            return

        def indir():
            import requests
            r = requests.get(url, timeout=15, headers={"User-Agent": "klipbot/1.0"})
            r.raise_for_status()
            return r.content[:3_000_000]

        def koy(veri, hata):
            p = QPixmap()
            if veri and p.loadFromData(veri):
                try:
                    oge.setIcon(0, QIcon(p))
                except RuntimeError:  # liste bu arada yenilenmis
                    pass
        self.isci(indir, koy)

    def yayin_secildi(self, secim):
        if self.istek_penceresi():
            self.baslat(None, "", None, None, secim)

    # ---------- analiz ----------
    def s_analiz(self):
        s, v = sayfa("Analiz", "Yapay zekanın o an ne yaptığı: aşama, izlediği klip, her klibin durumu ve canlı günlük.")
        self.a_dur = dugme("Duraklat", self.duraklat)
        self.a_iptal = dugme("İptal et", self.iptal, "tehlike")
        ekle(v, satir(self.a_dur, self.a_iptal, dugme("Yeniden başlat", self.yeniden_baslat), None,
                      etiket("Duraklatma adımlar arasında devreye girer: o an işlenen klip bitince bekler.", "soluk", False)))
        self.a_bos = BosDurum("Şu an çalışan bir iş yok", "Bir edit başlayınca yapay zekanın izlediği klip, klip sırası ve canlı günlük burada görünür.",
                              "Otomatik başlat", self.otomatik_edit, "analiz")
        ekle(v, self.a_bos)
        self.a_oynat = Oynatici(300)
        self.a_liste = QTableWidget(0, 3)
        self.a_liste.setHorizontalHeaderLabels(["Klip", "Kaynak", "Durum"])
        self.a_liste.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.a_liste.setColumnWidth(2, 170)
        self.a_liste.verticalHeader().hide()
        self.a_liste.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.a_liste.setMinimumHeight(300)
        self.a_icerik = QWidget()
        iv = QVBoxLayout(self.a_icerik)
        iv.setContentsMargins(0, 0, 0, 0)
        iv.setSpacing(14)
        ekle(iv, satir(kart("Şu an izlenen klip", self.a_oynat), kart("Klip sırası", self.a_liste)))
        self.a_gunluk = QPlainTextEdit()
        self.a_gunluk.setReadOnly(True)
        self.a_gunluk.setMinimumHeight(220)
        ekle(iv, kart("Canlı günlük", self.a_gunluk))
        ekle(v, self.a_icerik)
        return s

    def analiz_tik(self):
        d = kb.DURUM
        bos = not d["aktif"] and not d.get("bulunan")
        if bos != self.imza.get("analiz_bos"):
            self.imza["analiz_bos"] = bos
            self.a_bos.setVisible(bos)
            self.a_icerik.setVisible(not bos)
        self.a_dur.setText("Devam et" if d.get("duraklat") else "Duraklat")
        self.a_dur.setEnabled(d["aktif"])
        self.a_iptal.setEnabled(d["aktif"])
        if SAYFALAR[self.yigin.currentIndex()][0] != "analiz":
            return
        bulunan, su_an = list(d.get("bulunan") or []), d.get("su_an")
        imza = [(x["ad"], x["durum"]) for x in bulunan] + [su_an]
        if imza != self.imza.get("analiz"):
            self.imza["analiz"] = imza
            self.a_liste.setRowCount(len(bulunan))
            for i, x in enumerate(bulunan):
                for j, t in enumerate((x["ad"], x["kaynak"], x["durum"])):
                    self.a_liste.setItem(i, j, QTableWidgetItem(t))
            if su_an is not None and su_an < len(bulunan):
                self.a_liste.selectRow(su_an)
                if self.a_oynat.oynat.playbackState() != QMediaPlayer.PlayingState:  # izlerken klip degismesin, kendi baslamasin
                    self.a_oynat.ac(bulunan[su_an]["yol"], basla=False)
        try:
            with open(kb.KOK / "klipbot.log", "rb") as f:
                f.seek(max(0, f.seek(0, 2) - 6000))
                metin = f.read().decode("utf-8", "replace")
        except OSError:
            metin = ""
        if metin != self.imza.get("gunluk"):
            self.imza["gunluk"] = metin
            self.a_gunluk.setPlainText(metin)
            self.a_gunluk.verticalScrollBar().setValue(self.a_gunluk.verticalScrollBar().maximum())

    # ---------- kurgu ----------
    def s_kurgu(self):
        s, v = sayfa("Kurgu", "")
        v.setContentsMargins(3, 3, 3, 3)
        v.setSpacing(3)
        self.g_edit = QComboBox()
        self.g_edit.setMinimumWidth(150)
        self.g_edit.activated.connect(lambda _: self.kurgu_ac(self.g_edit.currentText()))
        self.g_bos = etiket("Henüz düzenlenecek edit yok. Kaynak sayfasından bir edit hazırla; parçaları aşağıdaki zaman çizgisinde sıralanır.", "bilgi")
        self.g_kurtar_yazi = etiket("", "", False)
        self.g_kurtar = kart("", satir(self.g_kurtar_yazi, None, dugme("Geri yükle", self.otokayit_yukle, "ana"),
                                       dugme("Yok say", self.otokayit_sil), bosluk=6))
        self.g_kurtar.icerik.setContentsMargins(12, 6, 8, 6)
        self.g_kurtar.setStyleSheet("#kart{border-color:#ffb86b}")
        self.g_kurtar.hide()
        ekle(v, self.g_bos, self.g_kurtar)
        self.g_alan, self.g_doseme, self.g_kutular, self.ses_yolu = {}, {}, {}, {}
        self.ornekci = Ornekci()
        self.ornekci.hazir.connect(self.ornek_geldi)
        self.ornek_ses = QMediaPlayer(self)
        self.ornek_ses.setAudioOutput(QAudioOutput(self))

        def alan(f, ad, baslik, tur):
            if tur == "sayi":
                w = QDoubleSpinBox()
                w.setRange(0, 3600)
                w.setDecimals(1)
                w.valueChanged.connect(lambda x, a=ad: self.parca_yaz(a, x))
            elif tur == "kutu":
                w = Anahtar()
                w.toggled.connect(lambda x, a=ad: self.parca_yaz(a, x))
            else:
                w = QComboBox()
                w.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                w.activated.connect(lambda _, a=ad, w=w: self.parca_yaz(a, w.currentData()))
            self.g_alan[ad] = w
            f.addRow(baslik, w)

        def liste():  # (kaydirma alani, icindeki dikey liste)
            k = QScrollArea()
            k.setWidgetResizable(True)
            k.setFrameShape(QFrame.NoFrame)
            k.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            ic = QWidget()
            ic.setObjectName("sayfa")
            g = QGridLayout(ic)
            g.setContentsMargins(0, 0, 4, 0)
            g.setSpacing(3)
            g.setAlignment(Qt.AlignTop)
            k.setWidget(ic)
            return k, g

        def bolme(genislik, *w):
            k = kart("", *w)
            k.icerik.setContentsMargins(6, 4, 6, 6)
            k.icerik.setSpacing(6)
            if genislik:
                k.setFixedWidth(genislik)
            return k

        def dar_sekmeler():
            t = Sekmeler()
            t.layout().setSpacing(6)
            t.sira.setSpacing(0)
            return t

        # sol: medya ve kutuphane
        sol = self.g_sekme = dar_sekmeler()
        self.g_ara = QLineEdit()
        self.g_ara.setPlaceholderText("Ara…")
        self.g_ara.textChanged.connect(lambda _: self.ara_suz())
        k, self.g_medya = liste()
        sol.addTab(k, "Medya")
        for ad, baslik in (("vurus", "Efekt"), ("gecis", "Geçiş"), ("vses", "Ses"), ("filtre", "Filtre")):
            k, self.g_doseme[ad] = liste()
            if ad == "vses":
                w = QWidget()
                wv = QVBoxLayout(w)
                wv.setContentsMargins(0, 0, 0, 0)
                self.g_genis_yazi = etiket("", "soluk")
                self.g_genis = QListWidget()
                self.g_genis.itemClicked.connect(self.genis_sec)
                wv.addWidget(k, 1)
                wv.addWidget(self.g_genis_yazi)
                wv.addWidget(self.g_genis, 1)
                k = w
            sol.addTab(k, baslik)
        yazi_sayfa = QWidget()
        yv = QVBoxLayout(yazi_sayfa)
        yv.setContentsMargins(0, 0, 0, 0)
        yv.addWidget(etiket("Yazı animasyonu (seçili parça)", "soluk", False))
        cipler = QGridLayout()
        cipler.setSpacing(4)
        self.g_anim = {}
        for n, (veri, yazi) in enumerate(kb.YAZI_ANIM.items()):
            c = self.g_anim[veri] = dugme(yazi, lambda x=veri: self.anim_sec(x), ad="cip")
            c.setCheckable(True)
            cipler.addWidget(c, n // 3, n % 3)
        yv.addLayout(cipler)
        yv.addWidget(etiket("Yazı tipi (tüm yazılar)", "soluk", False))
        k, self.g_fontlar = liste()
        yv.addWidget(k, 1)
        sol.addTab(yazi_sayfa, "Yazı")
        sol.setCurrentIndex(1)
        sol_kart = bolme(290, self.g_ara, sol,
                         satir(dugme("Twitch'ten al", lambda: self.git("kaynak")), dugme("Ses ekle…", self.ses_ekle), bosluk=4))

        # orta: kaynak ve program ekranlari
        self.g_kaynak_ekrani = Ekran(kaynak=True)
        self.g_program = Ekran(kaynak=False)
        self.g_oynat = Oynatici(160, ekran=self.g_kaynak_ekrani)
        self.g_oynat.cubuk.setMinimumWidth(30)
        self.g_oynat.ses_cubugu.setFixedWidth(60)
        for d in (self.g_oynat.tus, self.g_oynat.ses_tusu):
            d.setFixedWidth(52)
        self.g_oynat.kareler.videoFrameChanged.connect(self.kare_geldi)
        for w in (self.g_oynat.tus, self.g_oynat.ses_tusu, self.g_oynat.ses_cubugu):
            w.setFixedHeight(28)
        for w in (self.g_oynat.tus, self.g_oynat.ses_tusu):
            w.setStyleSheet("padding:2px")
        self.g_buyuk = BuyukOrnek()
        self.g_ekran = QStackedWidget()
        self.g_ekran.addWidget(self.g_oynat)
        self.g_ekran.addWidget(self.g_buyuk)
        self.g_kaynak_adi = etiket("Kaynak", "altbaslik", False)
        self.g_kaynak_adi.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        kaynak_kart = bolme(0, self.g_kaynak_adi, self.g_ekran, satir(dugme("{ Giriş", lambda: self.kes_isaretle("bas"), ipucu="Seçili parça oynayan andan başlasın"),
                                    dugme("Çıkış }", lambda: self.kes_isaretle("son"), ipucu="Seçili parça oynayan anda bitsin"),
                                    dugme("Zaman çizgisine ekle", self.klibi_ekle), None, dugme("Yüz kutusu", self.kamera_sec), bosluk=4))
        guvenli = dugme("Güvenli alan", ad="cip")
        guvenli.setCheckable(True)
        guvenli.toggled.connect(lambda a: (setattr(self.g_program, "guvenli", a), self.g_program.update()))
        self.g_tc = etiket("00:00:00", "altbaslik", False)
        self.g_tc.setStyleSheet("color:@accent")
        self.g_sure = etiket("00:00:00", "soluk", False)
        ulasim = [dugme(y, f, ipucu=i) for y, f, i in (
            ("|◀", lambda: self.g_zaman.git(0), "Başa dön"), ("‹", lambda: self.g_zaman.git(self.g_zaman.konum - 0.1), "0,1 sn geri"),
            ("▶", self.cizgi_oynat, "Oynat / durdur"), ("›", lambda: self.g_zaman.git(self.g_zaman.konum + 0.1), "0,1 sn ileri"),
            ("◇", self.isaret_koy, "İşaret koy (M)"))]
        for u_ in ulasim:
            u_.setStyleSheet("padding:4px 7px")
        self.g_program_oynat = ulasim[2]
        self.g_bitmis = Oynatici(160)
        self.g_bitmis.ses_cubugu.setFixedWidth(60)
        self.g_bitmis.oynat.positionChanged.connect(self.bitmis_konumu)
        self.g_bitmis.oynat.playbackStateChanged.connect(lambda _: self.program_guncelle())
        self.g_bitmis_yer = None  # parcalarin videodaki yerleri; None: taslak onizleme
        self.g_program_yigin = QStackedWidget()
        self.g_program_yigin.addWidget(self.g_program)
        self.g_program_yigin.addWidget(self.g_bitmis)
        self.g_program_adi = etiket("Program", "altbaslik", False)
        self.g_tam_tusu = dugme("⛶", self.tam_onizleme, ipucu="Tam ekran önizleme (F / Esc ile çık)")
        self.g_tam_tusu.setStyleSheet("padding:3px 8px")
        self.g_tam_tusu.setAccessibleName("Tam ekran önizleme")
        program_kart = bolme(300, satir(self.g_program_adi, None, guvenli, self.g_tam_tusu), self.g_program_yigin,
                             satir(self.g_tc, None, *ulasim, None, self.g_sure, bosluk=3))

        # sag: inceleme sekmeleri
        sag = self.g_inceleme = dar_sekmeler()

        def sekme_sayfasi(ad):
            k = QScrollArea()
            k.setWidgetResizable(True)
            k.setFrameShape(QFrame.NoFrame)
            ic = QWidget()
            ic.setObjectName("sayfa")
            d = QVBoxLayout(ic)
            d.setContentsMargins(0, 0, 4, 0)
            d.setSpacing(8)
            k.setWidget(ic)
            sag.addTab(k, ad)
            return d

        def form():
            f = QFormLayout()
            f.setVerticalSpacing(6)
            return f

        def surgu_izgarasi(grup_):
            g = QGridLayout()
            g.setHorizontalSpacing(6)
            g.setVerticalSpacing(2)
            for n, (ad, (yazi, az, cok, v0)) in enumerate(grup_.items()):
                w = QSlider(Qt.Horizontal)
                w.setRange(az, cok)
                w.setValue(v0)
                w.setAccessibleName(yazi)
                deger = etiket(str(v0), "soluk", False)
                deger.setFixedWidth(30)
                w.valueChanged.connect(lambda x, a=ad: self.surgu_yaz(a, x))
                g.addWidget(etiket(yazi, "", False), n, 0)
                g.addWidget(w, n, 1)
                g.addWidget(deger, n, 2)
                if ad in kb.ANAHTARLI:
                    k_ = self.g_anahtar[ad] = QPushButton("◆")
                    k_.setCheckable(True)
                    k_.setFixedSize(20, 18)
                    k_.setCursor(Qt.PointingHandCursor)
                    k_.setToolTip(f"{yazi}: bu ana anahtar kare koy / kaldır")
                    k_.setStyleSheet("QPushButton{padding:0;border:0;background:transparent;color:#8b91ad}QPushButton:checked{color:@accent}")
                    k_.clicked.connect(lambda _=False, a=ad: self.anahtar_degis(a))
                    g.addWidget(k_, n, 3)
                self.g_surgu[ad] = (w, deger, v0)
            return g

        self.g_surgu, self.g_anahtar = {}, {}
        # Donustur: zaman, yuz tepkisi, konum/olcek ve anahtar kare egrisi
        d = sekme_sayfasi("Dönüştür")
        self.g_parca_adi = etiket("", "soluk", False)
        f = form()
        for x in (("bas", "Başlangıç (sn)", "sayi"), ("son", "Bitiş (sn)", "sayi"), ("tepki", "Yüz tepkisi", "kutu")):
            alan(f, *x)
        self.g_egri = QComboBox()
        for veri, yazi in kb.EGRILER.items():
            self.g_egri.addItem(yazi, veri)
        self.g_egri.setCurrentIndex(1)
        self.g_egri.activated.connect(lambda _: self.egri_sec(self.g_egri.currentData()))
        self.g_egri_resmi = EgriResmi()
        ekle(d, self.g_parca_adi, f, etiket("Dönüştür", "altbaslik"), surgu_izgarasi(kb.DONUSUM),
             etiket("Anahtar kare yumuşatma eğrisi", "altbaslik"), self.g_egri, self.g_egri_resmi,
             dugme("Sürgüleri sıfırla", self.surgu_sifirla), None)

        # Renk: videoda gorunen ayarlar
        d = sekme_sayfasi("Renk")
        ekle(d, etiket("Renk (videoda görünür)", "altbaslik"), surgu_izgarasi(kb.RENK_AYARI),
             satir(dugme("Rengi sıfırla", self.renk_sifirla), dugme("Tüm parçalara uygula", self.renk_hepsine), bosluk=6),
             etiket("Hazır renk filtreleri soldaki Filtre sekmesinde.", "soluk"),
             dugme("Filtrelere git", lambda: self.g_sekme.setCurrentIndex(4)), None)

        # Hiz: sabit hiz, hazir rampalar, kare dondurma
        d = sekme_sayfasi("Hız")
        f = form()
        alan(f, "hiz", "Hız", "sec")
        dondur = self.g_alan["dondur"] = QDoubleSpinBox()
        dondur.setRange(0, 3)
        dondur.setDecimals(1)
        dondur.setSingleStep(0.1)
        dondur.setSuffix(" sn")
        dondur.setSpecialValueText("yok")
        dondur.valueChanged.connect(lambda x: self.parca_yaz("dondur", round(x, 1)))
        f.addRow("Sonda kare dondur", dondur)
        ekle(d, f, etiket("Hazır rampalar (turuncu çizginin olduğu anda)", "altbaslik"),
             dugme("Bu anı yavaşlat (0,5x)", lambda: self.hiz_rampasi("yavas")),
             dugme("Yavaşlat, sonra hızlan", lambda: self.hiz_rampasi("yavas_hizli")),
             dugme("Bu anda kare dondur (0,4 sn)", lambda: self.hiz_rampasi("dondur")),
             dugme("Bu parçayı 2x hızlandır", lambda: self.parca_yaz("hiz", 2.0) or self.parca_sec(self.secili)),
             etiket("Kare dondurma oluşturulan videoda görünür; zaman çizgisi önizlemesinde görünmez.", "soluk"), None)

        # Efekt: uygulanan efekt, gecis ve gecis sesi
        d = sekme_sayfasi("Efekt")
        self.g_uygulanan = etiket("", "soluk")
        f = form()
        alan(f, "gses", "Geçiş sesi", "sec")
        ekle(d, etiket("Uygulanan efektler", "altbaslik"), self.g_uygulanan,
             satir(dugme("Efekti kaldır", lambda: (self.parca_yaz("vurus", "sade"), self.parca_sec(self.secili))),
                   dugme("Efekt listesi", lambda: self.g_sekme.setCurrentIndex(1)), bosluk=6),
             etiket("Bu parçaya giriş", "altbaslik"), f,
             satir(dugme("Düz kes", lambda: (self.parca_yaz("gecis", "kes"), self.parca_sec(self.secili))),
                   dugme("Geçiş listesi", lambda: self.g_sekme.setCurrentIndex(2)), bosluk=6), None)

        d = sekme_sayfasi("Yazı")
        self.g_yazi = QLineEdit()
        self.g_yazi.setMaxLength(60)
        self.g_yazi.setPlaceholderText("Seçili parçanın ekran yazısı")
        self.g_yazi.textEdited.connect(lambda x: self.parca_yaz("yazi", x))
        self.g_alan["yazi"] = self.g_yazi
        f = QFormLayout()
        for ad, baslik in (("yazi_bas", "Başlar (sn)"), ("yazi_sure", "Sürer (sn)")):
            w = self.g_alan[ad] = QDoubleSpinBox()
            w.setRange(0, 600)
            w.setDecimals(1)
            w.setSingleStep(0.1)
            w.valueChanged.connect(lambda x, a=ad: self.parca_yaz(a, round(x, 1)))
            f.addRow(baslik, w)
        self.g_alan["yazi_sure"].setSpecialValueText("otomatik")
        self.g_yazilar = QVBoxLayout()
        self.g_yazilar.setSpacing(4)
        ekle(d, self.g_yazi, f, satir(dugme("Çizgiden başlat", self.yazi_buradan), dugme("Yazıyı sil", lambda: (self.parca_yaz("yazi", ""), self.parca_sec(self.secili)))),
             etiket("Tüm yazılar", "altbaslik"),
             satir(dugme("−0,1 sn", lambda: self.yazilari_kaydir(-0.1)), dugme("+0,1 sn", lambda: self.yazilari_kaydir(0.1))),
             self.g_yazilar, None)

        d = sekme_sayfasi("Ses")
        f = form()
        alan(f, "ses", "Ses düzeyi %", "sayi")
        ekle(d, f)
        kanallar = QHBoxLayout()
        self.g_mikser = {}
        for ad, baslik, ust in (("ses", "Oyun sesi\n(seçili parça)", 150), ("muzik_ses", "Müzik\n(tüm video)", 100)):
            k = QVBoxLayout()
            deger = etiket("", "altbaslik", False)
            w = QSlider(Qt.Vertical)
            w.setRange(0, ust)
            w.setMinimumHeight(170)
            w.valueChanged.connect(lambda x, a=ad: self.mikser_yaz(a, x))
            k.addWidget(deger, 0, Qt.AlignHCenter)
            k.addWidget(w, 1, Qt.AlignHCenter)
            k.addWidget(etiket(baslik, "soluk", False), 0, Qt.AlignHCenter)
            kanallar.addLayout(k)
            self.g_mikser[ad] = (w, deger)
        self.g_normalize = Anahtar("Sesi normalize et (−14 LUFS)")
        self.g_normalize.setChecked(kb.ayarlar()["normalize"])
        self.g_normalize.toggled.connect(lambda x: self.ayar_yaz(normalize=x))
        self.g_bip = Anahtar("Küfürleri biple")
        self.g_bip.setChecked(kb.ayarlar()["bip"])
        self.g_bip.toggled.connect(lambda x: self.ayar_yaz(bip=x))
        ekle(d, kanallar, etiket("Tüm video", "altbaslik"), self.g_normalize, self.g_bip,
             etiket("Bipleme konuşma metnindeki küfürlerin yerini cümle içinden tahmin eder; birkaç yüz milisaniye kayabilir.", "soluk"), None)

        d = sekme_sayfasi("YZ")
        self.g_kural = QPlainTextEdit(kb.ayarlar()["kurallar"])
        self.g_kural.setPlaceholderText('Kendi cümlenle yaz: "sonunda gülme anı olsun"')
        self.g_kural.setMinimumHeight(140)
        cipler = QGridLayout()
        cipler.setSpacing(4)
        for n, (ad, cumle) in enumerate(TARZLAR):
            c = dugme(ad, ad="cip", ipucu=cumle)
            c.clicked.connect(lambda _=False, t=cumle: self.g_kural.appendPlainText(t))
            cipler.addWidget(c, n // 2, n % 2)
        ekle(d, dugme("Hazır talimatı yükle", lambda: self.g_kural.setPlainText(KURAL_SABLONU)), cipler, self.g_kural,
             dugme("Kaydet", self.kural_kaydet), dugme("Bu isteğe göre edit yap", self.istekle_edit, "ana"))
        self.g_oneri = etiket("", "", True)
        self.g_oneri_sira = 0
        oneri = QFrame()
        oneri.setStyleSheet("QFrame{background:#10121c;border:1px solid #2a3048;border-radius:10px}QLabel{border:0;background:transparent}")
        ov = QVBoxLayout(oneri)
        ov.setContentsMargins(10, 8, 10, 8)
        ov.setSpacing(6)
        baslik_ = etiket("✦ Öneri", "", False)
        baslik_.setStyleSheet("color:@accent;font-weight:700")
        self.g_oneri_uygula = dugme("Uygula", self.oneri_uygula, "ana")
        self.g_oneri_baska = dugme("Başka öner", self.oneri_sonraki)
        ekle(ov, baslik_, self.g_oneri, satir(self.g_oneri_uygula, self.g_oneri_baska, bosluk=6))
        sag_kart = bolme(320, sag, oneri)
        for d in (*sol.dugmeler, *sag.dugmeler):  # alti sekme 290 piksele sigsin
            d.setStyleSheet("QPushButton{background:transparent;border:0;border-bottom:2px solid transparent;border-radius:0;padding:6px 3px;color:#a7adc4;font-weight:500}"
                            "QPushButton:checked{border-bottom-color:@accent;color:@text;font-weight:700}")

        self.g_paneller = (sol_kart, kaynak_kart, program_kart)  # yukseklik pencereye gore verilir
        self.g_sol_kart, self.g_kaynak_kart, self.g_program_kart = sol_kart, kaynak_kart, program_kart
        self.g_sag = sag_kart  # denetci sagda tam boy: ekranlar + zaman cizgisi kadar
        self.g_form = QWidget()
        ust = QHBoxLayout(self.g_form)
        ust.setContentsMargins(0, 0, 0, 0)
        ust.setSpacing(3)
        for w, esneme in ((sol_kart, 0), (kaynak_kart, 1), (program_kart, 0)):
            ust.addWidget(w, esneme)
        masa = QHBoxLayout()
        masa.setSpacing(3)
        self.g_sol_sutun = QVBoxLayout()
        self.g_sol_sutun.setSpacing(3)
        self.g_sol_sutun.addWidget(self.g_form)
        masa.addLayout(self.g_sol_sutun, 1)
        masa.addWidget(sag_kart)
        v.addLayout(masa)
        self.g_zaman = Zaman()
        self.g_zaman.secildi.connect(self.parca_sec)
        self.g_zaman.degisecek.connect(self.gecmise_yaz)
        self.g_zaman.degisti.connect(lambda: self.parca_sec(self.secili))
        self.g_zaman.konumlandi.connect(self.konuma_git)
        self.g_zaman.gecis_secildi.connect(lambda i: (self.parca_sec(i), self.g_sekme.setCurrentIndex(2)))
        self.g_zaman.menu.connect(self.zaman_menusu)
        self.g_kaydirma = QScrollArea()
        self.g_kaydirma.setWidget(self.g_zaman)
        self.g_kaydirma.setWidgetResizable(True)
        self.g_kaydirma.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.g_kaydirma.setFrameShape(QFrame.NoFrame)
        self.g_kaydirma.viewport().setAutoFillBackground(False)
        self.g_zaman.setAutoFillBackground(False)
        self.g_kaydirma.setStyleSheet("QScrollArea { background: transparent }")
        self.g_gecmis, self.g_ileri = [], []

        def arac(yazi, is_, ipucu, kisayol=None):
            d = dugme(yazi, is_, ipucu=ipucu + (f"  ({kisayol})" if kisayol else ""))
            d.setStyleSheet("padding:5px 11px")
            if kisayol:  # yalniz zaman cizgisi secili iken: yazi kutusunda tuslar normal calisir
                self.kisayollar.append(("Kurgu", kisayol, ipucu))
                e = QShortcut(QKeySequence(kisayol), self.g_zaman)
                e.setContext(Qt.WidgetShortcut)
                e.activated.connect(is_)
            return d

        self.g_oynat_tusu = arac("▶ Oynat", self.cizgi_oynat, "Zaman çizgisini oynat", "Space")
        self.g_saat = etiket("00:00.0 / 00:00.0", "soluk", False)
        self.g_olcek = QSlider(Qt.Horizontal)
        self.g_olcek.setRange(6, 200)
        self.g_olcek.setValue(int(self.g_zaman.px))
        self.g_olcek.setFixedWidth(90)
        self.g_olcek.setToolTip("Yakınlaştır  (Ctrl + fare tekeri)")
        self.g_olcek.valueChanged.connect(self.g_zaman.yakinlastir)
        self.kisayollar += [("Kurgu", "Left / Right", "Çizgiyi 0,1 sn kaydır"), ("Kurgu", "Ctrl+Shift+Z", "İleri al"),
                            ("Kurgu", "M", "İşaret koy"), ("Kurgu", "Ctrl + fare tekeri", "Yakınlaştır")]
        for tus, is_ in (("Left", lambda: self.g_zaman.git(self.g_zaman.konum - 0.1)), ("Right", lambda: self.g_zaman.git(self.g_zaman.konum + 0.1)),
                         ("Ctrl+Shift+Z", self.ileri_al)):
            e = QShortcut(QKeySequence(tus), self.g_zaman)
            e.setContext(Qt.WidgetShortcut)
            e.activated.connect(is_)
        arac("↶", self.geri_al, "Geri al", "Ctrl+Z").setParent(s)  # gorunen dugmeler ust cubukta; burada kisayol
        arac("↷", self.ileri_al, "İleri al", "Ctrl+Y").setParent(s)
        for d in s.findChildren(QPushButton, options=Qt.FindDirectChildrenOnly):
            d.hide()
        self.g_yapisma = dugme("Yapışma", ipucu="Sürüklerken parça sınırlarına, işaretlere ve çizgiye yapışsın")
        self.g_yapisma.setObjectName("cip")
        self.g_yapisma.setCheckable(True)
        self.g_yapisma.setChecked(True)
        self.g_yapisma.toggled.connect(lambda a: setattr(self.g_zaman, "yapisma", a))
        surumler = QHBoxLayout()
        surumler.setSpacing(3)
        self.g_surumler = []
        for _ in range(3):
            d = dugme("", ad="cip")
            d.setCheckable(True)
            d.clicked.connect(lambda _=False, d=d: self.kurgu_ac(d.property("edit")))
            d.hide()
            surumler.addWidget(d)
            self.g_surumler.append(d)
        cubuk = satir(self.g_edit, surumler, arac("✂ Böl", self.parca_bol, "Oynatma çizgisinden böl", "S"), arac("Çoğalt", self.parca_cogalt, "Seçili parçayı çoğalt", "Ctrl+D"),
                      arac("Sil", self.parca_sil, "Dalgalı sil: seçili parçayı sil; boşluk kendiliğinden kapanır", "Delete"), arac("◀", lambda: self.parca_tasi(-1), "Parçayı öne al"),
                      arac("▶", lambda: self.parca_tasi(1), "Parçayı geriye al"), arac("♪ Ses", self.ses_ekle, "Kendi ses efektini ekle"),
                      arac("Kaydet", self.kurgu_kaydet, "Yeni sürüm olarak kaydet: düzenlemeyi yeni edit olarak saklar"),
                      None, self.g_oynat_tusu, self.g_saat, None, self.g_yapisma, self.g_olcek, bosluk=6)
        self.g_zaman.bol_istegi.connect(self.parca_bol)
        cubugu = self.g_kaydirma.horizontalScrollBar()
        self.g_zaman.kaydir.connect(lambda dx: cubugu.setValue(cubugu.value() + dx))
        araclar = QVBoxLayout()
        araclar.setSpacing(3)
        grup = QButtonGroup(self)
        for kod_, yazi, ipucu in (("V", "➤", "Seçim (V)"), ("C", "✂", "Jilet (C)"), ("H", "✋", "El (H)"), ("T", "T", "Yazı ekle (T)")):
            d = QPushButton(yazi)
            d.setFixedSize(30, 30)
            d.setToolTip(ipucu)
            d.setAccessibleName(ipucu)
            d.setStyleSheet("QPushButton{padding:0}QPushButton:checked{background:@accent;color:@on;border-color:@accent}")
            if kod_ == "T":
                d.clicked.connect(lambda _=False: (self.g_inceleme.setCurrentIndex(4), self.g_yazi.setFocus()))
            else:
                d.setCheckable(True)
                d.setChecked(kod_ == "V")
                grup.addButton(d)
                d.clicked.connect(lambda _=False, k=kod_: setattr(self.g_zaman, "arac", k))
                e = QShortcut(QKeySequence(kod_), self.g_zaman)
                e.setContext(Qt.WidgetShortcut)
                e.activated.connect(d.click)
                self.kisayollar.append(("Kurgu", kod_, ipucu.split(" (")[0] + " aracı"))
            araclar.addWidget(d)
        araclar.addStretch(1)
        cizgi = QHBoxLayout()
        cizgi.setSpacing(4)
        cizgi.addLayout(araclar)
        cizgi.addWidget(self.g_kaydirma, 1)
        self.g_seviye = SesGostergesi()
        cizgi.addWidget(self.g_seviye)
        self.seviyeler = {}
        self.g_zaman.katman_degisti.connect(self.katman_degis)
        e = QShortcut(QKeySequence("M"), self.g_zaman)
        e.setContext(Qt.WidgetShortcut)
        e.activated.connect(self.isaret_koy)
        alt = kart("", cubuk, cizgi)
        alt.icerik.setContentsMargins(6, 4, 6, 4)
        alt.icerik.setSpacing(4)
        self.g_alt_kart = alt
        self.g_sol_sutun.addWidget(alt)
        self.g_otozaman = QTimer(self, interval=60_000)  # dakikada bir kaydedilmemis degisiklik diske
        self.g_otozaman.timeout.connect(self.otokayit_yaz)
        self.g_otozaman.start()
        for tus in ("F", "Escape"):
            e = QShortcut(QKeySequence(tus), s)
            e.setContext(Qt.WidgetWithChildrenShortcut)
            e.activated.connect(lambda t=tus: (t == "F" or self.g_tam) and self.tam_onizleme())
        self.g_tam = False
        self.kisayollar += [("Kurgu", "F", "Tam ekran önizleme"), ("Kurgu", "Esc", "Tam ekrandan çık")]
        v.addStretch(1)
        self.g_oynat.cubuk.hide()  # konum zaman cizgisinden
        self.g_oynat.zaman.hide()
        self.g_oynat.tus.clicked.disconnect()
        self.g_oynat.tus.clicked.connect(self.cizgi_oynat)
        oynatici = self.g_oynat.oynat
        oynatici.positionChanged.connect(self.kaynak_konumu)
        oynatici.mediaStatusChanged.connect(self.kaynak_hazir)
        self.g_bekleyen, self.g_calan = None, 0
        return s

    def ara_suz(self):
        ara = self.g_ara.text().casefold()
        for g in (*self.g_doseme.values(), self.g_fontlar, self.g_medya):
            for i in range(g.count()):
                w = g.itemAt(i).widget()
                w.setVisible(ara in (w.toolTip() or w.text()).casefold())
        self.genis_doldur()

    def genis_doldur(self):
        """Buyuk kutuphane: binlerce ses oldugu icin kart degil liste; aramaya uyan ilk 200."""
        ara = self.g_ara.text().casefold().split()
        tum = kb.ses_genis("vurus")
        uyan = [x for x in tum if all(a in x.casefold() for a in ara)]
        self.g_genis.clear()
        for x in uyan[:200]:
            o = QListWidgetItem(f"{Path(x).stem}  ·  {Path(x).parent.name}")
            o.setData(Qt.UserRole, x)
            o.setToolTip("Tıkla: dinle ve seçili parçaya ekle")
            self.g_genis.addItem(o)
        self.g_genis_yazi.setText(f"Büyük kütüphane: {len(uyan)} ses" + (" (ilk 200; yukarıdan ara)" if len(uyan) > 200 else "")
                                  if tum else "Büyük ses kütüphanesi Kütüphane sayfasından iner.")

    def genis_sec(self, o):
        x = o.data(Qt.UserRole)
        self.ornek_ses.setSource(QUrl.fromLocalFile(str(kb.KOK / x)))
        self.ornek_ses.play()
        if self.parcalar:
            self.parca_yaz("vses", x)
            self.doseme_doldur()

    def meme_klasoru(self):
        yol = QFileDialog.getExistingDirectory(self, "Meme seslerinin olduğu klasör")
        if yol:
            try:
                n = kb.meme_ekle(yol)
            except OSError as h:
                return self.uyar(f"Sesler eklenemedi: {h}")
            self.uyar(f"{n} ses eklendi. Kurgu > Ses sekmesinde görünür.")

    def ses_klasoru(self):
        yol = QFileDialog.getExistingDirectory(self, "Ses klasörü")
        if not yol:
            return
        try:
            n = kb.ses_klasoru_bagla(Path(yol).as_posix())
        except OSError as h:
            return self.uyar(f"Klasör eklenemedi: {h}")
        self.genis_doldur()
        self.uyar(f"{n} ses bağlandı. Kurgu > Ses sekmesinde arayabilirsin." if n else "Bu klasörde ses dosyası yok.")

    def ses_klasoru_sil(self):
        try:
            kb.ses_klasoru_bagla("")
        except OSError as h:
            return self.uyar(f"Kaldırılamadı: {h}")
        self.genis_doldur()
        self.uyar("Bağlantı kaldırıldı; dosyaların yerinde duruyor.")

    def marka_video(self, ad):
        yol, _ = QFileDialog.getOpenFileName(self, "Video seç", "", "Video (*.mp4 *.mov *.mkv *.webm)")
        if not yol:
            return
        try:
            kb.bilgi(Path(yol))  # video degilse burada durur
            kb.marka_klasoru().mkdir(exist_ok=True)
            shutil.copy(yol, kb.marka_klasoru() / f"{ad}.mp4")
        except Exception as h:
            return self.uyar(f"Video eklenemedi: {str(h)[-200:]}")
        self.uyar("Eklendi; sonraki editlerde görünecek.")

    def marka_video_sil(self):
        for ad in ("intro", "outro"):
            (kb.marka_klasoru() / f"{ad}.mp4").unlink(missing_ok=True)
        self.uyar("Giriş ve çıkış videosu kaldırıldı.")

    def anim_sec(self, veri):
        self.parca_yaz("anim", veri)
        self.anim_boya()
        self.program_guncelle()

    def anim_boya(self):
        secili = self.parcalar[self.secili].get("anim", "pop") if self.parcalar else "pop"
        for veri, d in self.g_anim.items():
            d.setChecked(veri == secili)

    def font_sec(self, ad):
        self.ayar_yaz(yazi_tipi=ad)
        self.yazi_listeleri()
        self.program_guncelle()

    def yazi_aile(self, ad):
        """Indirilmis yazi tipinin Qt'deki aile adi; yoksa bos."""
        self.aileler = getattr(self, "aileler", {})
        if ad not in self.aileler:
            yol = kb.KOK / "efektler" / "yazi" / f"{ad}.ttf"
            no = QFontDatabase.addApplicationFont(str(yol)) if ad and yol.exists() else -1
            if no < 0:
                return ""
            self.aileler[ad] = QFontDatabase.applicationFontFamilies(no)[0]
        return self.aileler[ad]

    def yazi_listeleri(self):
        """Sol paneldeki yazi tipi ve medya listeleri."""
        secili = kb.ayarlar().get("yazi_tipi") or ""
        bosalt(self.g_fontlar)
        adlar = [""] + [a for a in kb.FONTLAR if (kb.KOK / "efektler" / "yazi" / f"{a}.ttf").exists()]
        for n, ad in enumerate(adlar):
            d = dugme(ad or "Sistem kalın", lambda a=ad: self.font_sec(a), ad="cip")
            d.setCheckable(True)
            d.setChecked(ad == secili)
            aile = self.yazi_aile(ad)
            if aile:
                d.setStyleSheet(f"font-family:'{aile}';font-size:17px")
            self.g_fontlar.addWidget(d, n, 0)
        if len(adlar) == 1:
            self.g_fontlar.addWidget(etiket("Yazı tipleri ilk açılışta iner.", "soluk"), 1, 0)
        bosalt(self.g_medya)
        for n, (klip, k) in enumerate(self.g_zaman.kaynak.items()):
            d = dugme(f"{k.get('baslik') or klip}  ·  {k.get('sure', 0):.0f} sn", lambda c=klip: self.medya_ekle(c), ad="cip", ipucu="Zaman çizgisine ekle")
            self.g_medya.addWidget(d, n, 0)
        self.ara_suz()

    def medya_ekle(self, klip):
        k = self.g_zaman.kaynak[klip]
        self.gecmise_yaz()
        self.parcalar.insert(self.secili + 1 if self.parcalar else 0,
                             {"klip": klip, "bas": 0.0, "son": round(min(k["sure"], 8.0), 2), "tur": k.get("tur", "bilinmiyor"),
                              "vurus": "sade", "yazi": "", "ses": 100, "tepki": False})
        self.parca_sec(min(self.secili + 1, len(self.parcalar) - 1))

    def yazi_listesi(self):
        """Her yazi icin bir kart: metin, baslar, surer, sil. Ayni yazilar varsa kartlar yeniden kurulmaz (imlec kacmasin)."""
        sira = [i for i, p in enumerate(self.parcalar) if p.get("yazi")]
        if sira != getattr(self, "g_yazi_sirasi", None):
            self.g_yazi_sirasi, self.g_yazi_kartlari = sira, {}
            bosalt(self.g_yazilar)
            for i in sira:
                k = QFrame()
                k.setObjectName("satir")
                v = QVBoxLayout(k)
                v.setContentsMargins(6, 4, 6, 4)
                v.setSpacing(3)
                metin = QLineEdit()
                metin.setMaxLength(60)
                metin.textEdited.connect(lambda x, i=i: self.yazi_duzelt(i, "yazi", x))
                bas, sure = QDoubleSpinBox(), QDoubleSpinBox()
                for w, ad, ipucu in ((bas, "yazi_bas", "Başlar (sn)"), (sure, "yazi_sure", "Sürer (sn), 0 = otomatik")):
                    w.setRange(0, 600)
                    w.setDecimals(1)
                    w.setSingleStep(0.1)
                    if ad == "yazi_sure": w.setSpecialValueText("otomatik")
                    w.setToolTip(ipucu)
                    w.valueChanged.connect(lambda x, i=i, a=ad: self.yazi_duzelt(i, a, round(x, 1)))
                ekle(v, metin, satir(etiket(f"{i + 1}. parça", "soluk", False), bas, sure,
                                     dugme("Sil", lambda i=i: (self.yazi_duzelt(i, "yazi", ""), self.parca_sec(self.secili))), bosluk=4))
                self.g_yazilar.addWidget(k)
                self.g_yazi_kartlari[i] = (metin, bas, sure)
        for i, (metin, bas, sure) in self.g_yazi_kartlari.items():
            p = self.parcalar[i]
            for w, deger in ((metin, p["yazi"]), (bas, p.get("yazi_bas") or 0.0), (sure, p.get("yazi_sure") or 0.0)):
                w.blockSignals(True)
                if w is metin:
                    if w.text() != deger:
                        w.setText(deger)
                else:
                    w.setValue(deger)
                w.blockSignals(False)

    def yazi_duzelt(self, i, ad, deger):
        if "yazi" in self.g_zaman.kilitli or self.parcalar[i].get(ad) == deger:
            return
        self.gecmise_yaz((i, ad))
        self.parcalar[i][ad] = deger
        self.g_zaman.doldur(self.parcalar, self.secili)
        if i == self.secili:
            w = self.g_alan[ad]
            w.blockSignals(True)
            w.setText(deger) if ad == "yazi" else w.setValue(deger)
            w.blockSignals(False)
        self.program_guncelle()

    def yazi_buradan(self):
        i, ic = self.g_zaman.parca_at(self.g_zaman.konum)
        if self.parcalar and i == self.secili:
            self.g_alan["yazi_bas"].setValue(round(ic, 1))
        else:
            self.uyar("Turuncu çizgi seçili parçanın üzerinde olmalı.")

    def mikser_yaz(self, ad, x):
        self.g_mikser[ad][1].setText(f"%{x}")
        if ad == "muzik_ses":
            self.ayar_yaz(muzik_ses=x)
        else:
            self.parca_yaz("ses", float(x))
            self.g_alan["ses"].blockSignals(True)
            self.g_alan["ses"].setValue(x)
            self.g_alan["ses"].blockSignals(False)

    def inceleme_doldur(self):
        p = self.parcalar[self.secili] if self.parcalar else {}
        k = self.g_zaman.kaynak.get(p.get("klip")) or {}
        ad = k.get("baslik") or p.get("klip") or ""
        self.g_parca_adi.setText(f"{self.secili + 1}. parça · {ad}" if p else "")
        self.g_kaynak_adi.setText(f"Kaynak · {ad}" if p else "Kaynak")
        vurus = [TEMEL_EFEKTLER.get(x, x) if x not in kb.EFEKTLER else kb.EFEKTLER[x][1] for x in str(p.get("vurus", "")).split("+") if x not in ("", "sade")]
        self.g_uygulanan.setText(", ".join(vurus) or "Yok")
        for alan_, deger in (("ses", p.get("ses", 100)), ("muzik_ses", kb.ayarlar()["muzik_ses"])):
            w, e = self.g_mikser[alan_]
            w.blockSignals(True)
            w.setValue(int(deger))
            w.blockSignals(False)
            e.setText(f"%{int(deger)}")
        self.surguleri_goster()
        self.anim_boya()
        self.yazi_listesi()
        self.program_guncelle()

    def kare_geldi(self, kare):
        resim = kare.toImage()
        if not resim.isNull():
            self.g_kaynak_ekrani.koy(resim)
            self.g_program.koy(resim)

    def aktif_oynatici(self):
        return (self.g_bitmis if self.g_bitmis_yer else self.g_oynat).oynat

    def bitmis_yukle(self):
        """Acik editin videosu uretilmis ve kurgu degismemisse program ekraninda o oynar."""
        yer = None
        if self.kurgu_adi and not self.g_gecmis:
            proje, yol = kb.proje_oku(self.kurgu_adi), kb.VIDEOLAR / f"{self.kurgu_adi}.mp4"
            z = proje.get("zamanlar") or []
            if yol.is_file() and len(z) == len(self.parcalar) and set(proje.get("kapali", ())) == self.g_zaman.kapali:
                yer = z
        self.g_bitmis_yer = yer
        if yer:
            self.g_bitmis.ac(yol, basla=False)
        else:
            self.g_bitmis.birak()
        self.g_program_yigin.setCurrentIndex(int(bool(yer)))
        self.g_program_adi.setText("Program · bitmiş" if yer else "Program · taslak")
        self.g_program_adi.setToolTip("Bitmiş video oynuyor" if yer else "Efekt, geçiş ve sesleri görmek için Videoyu oluştur'a bas")

    def bitmis_sar(self, i, ic, cal):
        o, z = self.g_bitmis.oynat, self.g_zaman
        uz = max(0.1, z.baslangic(i + 1) - z.baslangic(i))
        if self.g_bitmis_yer[i]:
            bas, sure = self.g_bitmis_yer[i]
            o.setPosition(int((bas + min(1.0, ic / uz) * sure) * 1000))
        self.g_oynat.oynat.pause()
        (o.play if cal else o.pause)()
        self.g_oynat_tusu.setText("❚❚ Durdur" if cal else "▶ Oynat")

    def bitmis_konumu(self, ms):
        o, z = self.g_bitmis.oynat, self.g_zaman
        if not self.g_bitmis_yer or o.playbackState() != QMediaPlayer.PlayingState:
            return
        for i, yer in reversed(list(enumerate(self.g_bitmis_yer))):
            if yer and ms / 1000 >= yer[0]:
                uz = z.baslangic(i + 1) - z.baslangic(i)
                z.konum = z.baslangic(i) + min(1.0, (ms / 1000 - yer[0]) / max(0.1, yer[1])) * uz
                break
        z.update()
        self.saati_yaz()
        self.program_guncelle()
        self.g_kaydirma.ensureVisible(int(z.x(z.konum)), 0, 60, 0)

    def kurgu_tik(self):
        """Kurgu asamasinda o an islenen edit ve parca zaman cizgisinde gosterilir."""
        d = kb.DURUM
        ad, i = d.get("kurgulanan"), d.get("parca")
        if not d["aktif"] or not ad or i is None or self.g_gecmis:
            return
        if SAYFALAR[self.yigin.currentIndex()][0] != "kurgu" or self.imza.get("kurgu") == (ad, i):
            return
        if self.kurgu_adi != ad:
            self.y_kurgu()
            self.kurgu_ac(ad)
        if i < len(self.parcalar):
            self.imza["kurgu"] = (ad, i)
            self.g_zaman.konum = self.g_zaman.baslangic(i)
            self.parca_sec(i)
            self.konuma_git(self.g_zaman.konum, cal=False)
            self.g_zaman.update()

    def program_guncelle(self):
        """Program ve kaynak ekranlarinin yazi/yuz kutusu bilgisini tazeler."""
        a = kb.ayarlar()
        try:
            kutu = tuple(float(n) for n in a["kamera"].split(",")) if a["kamera"].strip() else None
        except ValueError:
            kutu = None
        if kutu and self.parcalar:  # videoda kullanilacak kutunun aynisi: yuz takibi
            klip = kb.KOK / "editler" / "klipler" / self.parcalar[self.g_zaman.parca_at(self.g_zaman.konum)[0]]["klip"]
            if klip.is_file():
                kutu = kb.yuz_kutusu(klip, kutu, bekle=False)
        self.g_kaynak_ekrani.kutu = self.g_program.kutu = kutu
        yazi, gecen = "", 9.0
        if self.parcalar:
            i, ic = self.g_zaman.parca_at(self.g_zaman.konum)
            p = self.parcalar[i]
            bas = p.get("yazi_bas")
            sure = p.get("yazi_sure") or (1.4 if bas is not None else 1e9)
            gecen = ic - (bas or 0.0)
            if p.get("yazi") and 0 <= gecen <= sure:
                yazi = kb.yazi_metni(a, p["yazi"])
            self.g_program.anim = p.get("anim", "pop")
            if self.g_oynat.oynat.playbackState() != QMediaPlayer.PlayingState:
                gecen = 9.0  # duraklamisken yazi oturmus gorunsun
        self.g_program.yazi, self.g_program.gecen = yazi, gecen
        p = self.parcalar[self.g_zaman.parca_at(self.g_zaman.konum)[0]] if self.parcalar else {}
        t = self.parca_ani() if p and p is self.parcalar[self.secili] else 0.0
        if p and p is not self.parcalar[self.secili]:
            t = self.g_zaman.parca_at(self.g_zaman.konum)[1] * p.get("hiz", 1.0)
        anahtar = p.get("anahtar") or {}
        self.g_program.donusum = {a: p[a] for a in kb.DONUSUM if a in p}
        self.g_program.donusum.update({a: kb.anahtar_degeri(n, p.get("egri", "yumusak"), t) for a, n in anahtar.items() if n})
        if anahtar:
            self.surguleri_goster()
        if "yazi" in self.g_zaman.kapali:
            self.g_program.yazi = ""
        if "yuz" in self.g_zaman.kapali:
            self.g_program.kutu = None
        self.seviye_goster()
        kod = lambda s: f"{int(s // 60):02d}:{int(s % 60):02d}:{int(s * 60) % 60:02d}"
        self.g_tc.setText(kod(self.g_zaman.konum))
        self.g_sure.setText(kod(self.g_zaman.toplam()))
        self.g_program_oynat.setText("❚❚" if self.aktif_oynatici().playbackState() == QMediaPlayer.PlayingState else "▶")
        self.g_program.aile = self.yazi_aile(a.get("yazi_tipi") or "")
        self.g_kaynak_ekrani.update()
        self.g_program.update()

    def parca_ani(self):
        """Oynatma cizgisinin secili parcadaki kaynak saniyesi (anahtar kare zamani)."""
        p = self.parcalar[self.secili]
        i, ic = self.g_zaman.parca_at(self.g_zaman.konum)
        return round(ic * p.get("hiz", 1.0), 2) if i == self.secili else 0.0

    def surgu_yaz(self, ad, x):
        self.g_surgu[ad][1].setText(str(x))
        if not self.parcalar or "video" in self.g_zaman.kilitli:
            return
        p = self.parcalar[self.secili]
        if (p.get("anahtar") or {}).get(ad):  # anahtarli surgu: bu andaki kare yazilir
            self.gecmise_yaz((self.secili, ad))
            noktalar = dict(p["anahtar"][ad])
            noktalar[self.parca_ani()] = x
            p["anahtar"] = {**p["anahtar"], ad: [list(n) for n in sorted(noktalar.items())]}
        elif p.get(ad, self.g_surgu[ad][2]) != x:
            self.gecmise_yaz((self.secili, ad))
            p[ad] = x
        self.program_guncelle()

    def anahtar_degis(self, ad):
        if not self.parcalar or "video" in self.g_zaman.kilitli:
            return self.surguleri_goster()
        self.gecmise_yaz()
        p, t = self.parcalar[self.secili], self.parca_ani()
        tum = dict(p.get("anahtar") or {})
        noktalar = dict(tum.get(ad) or [])
        yakin = next((n for n in noktalar if abs(n - t) < 0.15), None)
        if yakin is None:
            noktalar[t] = self.g_surgu[ad][0].value()
        else:
            p[ad] = int(noktalar.pop(yakin))  # son kare kalkinca deger sabit kalir
        if noktalar:
            tum[ad] = [list(n) for n in sorted(noktalar.items())]
        else:
            tum.pop(ad, None)
        p["anahtar"] = tum
        self.surguleri_goster()
        self.program_guncelle()

    def egri_sec(self, veri):
        if self.parcalar:
            self.gecmise_yaz()
            self.parcalar[self.secili]["egri"] = veri
        self.g_egri_resmi.egri = veri
        self.g_egri_resmi.update()
        self.program_guncelle()

    def surguleri_goster(self):
        """Surgu, anahtar dugmesi ve egri; anahtarli surgu cizginin oldugu andaki degeri gosterir."""
        p = self.parcalar[self.secili] if self.parcalar else {}
        egri, t = p.get("egri", "yumusak"), self.parca_ani() if p else 0.0
        for ad, (w, e, v0) in self.g_surgu.items():
            noktalar = (p.get("anahtar") or {}).get(ad)
            w.blockSignals(True)
            w.setValue(round(kb.anahtar_degeri(noktalar, egri, t)) if noktalar else int(p.get(ad, v0)))
            w.blockSignals(False)
            e.setText(str(w.value()))
            if ad in self.g_anahtar:
                self.g_anahtar[ad].setChecked(bool(noktalar) and any(abs(n - t) < 0.15 for n, _ in noktalar))
        self.g_egri.setCurrentIndex(self.g_egri.findData(egri))
        self.g_egri_resmi.egri = egri
        self.g_egri_resmi.update()

    def surgu_sifirla(self):
        if self.parcalar:
            self.gecmise_yaz()
            for ad in (*self.g_surgu, "anahtar", "egri"):
                self.parcalar[self.secili].pop(ad, None)
            self.parca_sec(self.secili)

    def katman_degis(self, kat, ne):
        kume = self.g_zaman.kapali if ne == "kapali" else self.g_zaman.kilitli
        kume.symmetric_difference_update({kat})
        self.g_zaman.update()
        if ne == "kapali":
            self.bitmis_yukle()
        self.program_guncelle()

    def isaret_koy(self):
        t = round(self.g_zaman.konum, 2)
        if t not in self.g_zaman.isaretler:
            self.g_zaman.isaretler.append(t)
            self.g_zaman.update()

    def surum_tuslari(self):
        """Ayni calismadan cikan edit cesitleri (En iyiler, Komik...) arasinda gecis."""
        desen = r"(.+)_(\d)-(.+?)(?:_v(\d+))?"
        m = re.fullmatch(desen, self.kurgu_adi or "")
        cesitler = {}
        for x in editler():
            n = re.fullmatch(desen, x["ad"])
            if m and n and x["proje"] and n[1] == m[1]:
                sira, surum = int(n[2]), int(n[4] or 1)
                if sira not in cesitler or surum > cesitler[sira][0]:
                    cesitler[sira] = (surum, x["ad"], n[3])
        if m:
            cesitler[int(m[2])] = (0, self.kurgu_adi, m[3])
        for i, d in enumerate(self.g_surumler):
            c = cesitler.get(i + 1)
            d.setVisible(bool(c))
            if c:
                d.setText(c[2].replace("-", " ").capitalize())
                d.setProperty("edit", c[1])
                d.setChecked(c[1] == self.kurgu_adi)

    def seviye_iste(self, klip):
        """Ses gostergesi icin klibin ceyrek saniyelik seviyeleri (bir kez, arka planda)."""
        if klip in self.seviyeler:
            return
        self.seviyeler[klip] = []
        yol = kb.KOK / "editler" / "klipler" / klip
        sure = (self.g_zaman.kaynak.get(klip) or {}).get("sure", 120)
        self.isci(lambda: kb.ses_db(yol, 0, sure), lambda db, hata: self.seviyeler.__setitem__(klip, db or []))

    def seviye_goster(self):
        deger = 0.0
        if self.parcalar and self.aktif_oynatici().playbackState() == QMediaPlayer.PlayingState:
            i, ic = self.g_zaman.parca_at(self.g_zaman.konum)
            p = self.parcalar[i]
            db = self.seviyeler.get(p.get("klip")) or []
            n = int((p["bas"] + ic * p.get("hiz", 1.0)) * 4)
            if n < len(db) and not self.g_zaman.kapali & {"ses"}:
                deger = (db[n] - 25) / 60 * min(1.0, p.get("ses", 100) / 100)
        self.g_seviye.koy(deger)

    def kes_isaretle(self, ad):
        """Kaynak ekranindaki an secili parcanin basi ya da sonu olur."""
        if not self.parcalar:
            return
        p, sn = self.parcalar[self.secili], self.g_oynat.oynat.position() / 1000
        if self.g_calan != self.secili or not (sn >= p["bas"] + 1 if ad == "son" else sn <= p["son"] - 1):
            return self.uyar("Turuncu çizgiyi seçili parçada, uçlardan en az 1 saniye içeriye getir.")
        self.g_alan[ad].setValue(round(sn, 1))

    def klibi_ekle(self):
        if self.parcalar:
            self.medya_ekle(self.parcalar[self.secili]["klip"])

    def istekle_edit(self):
        self.ayar_yaz(kurallar=self.g_kural.toPlainText().strip())
        self.otomatik_edit()

    def doseme_doldur(self):
        """Efekt / gecis / ses / filtre kutulari: uzerine gel, ornegi oynar; tikla, secili parcaya uygula."""
        p = self.parcalar[self.secili] if self.parcalar else {}
        varsayilan = {"vurus": "sade", "gecis": "oto", "vses": "oto", "filtre": ""}
        for alan, g in self.g_doseme.items():
            secili = p.get(alan, varsayilan[alan])
            if not g.count():
                for n, (yazi, veri) in enumerate(self.secenekler(alan)):
                    d = Kutu(yazi, veri)
                    d.tur = {"vurus": "Efekt", "gecis": "Geçiş", "vses": "Ses", "filtre": "Filtre"}[alan]
                    d.clicked.connect(lambda _=False, a=alan, v=veri: (self.parca_yaz(a, v), self.doseme_doldur()))
                    d.ustunde.connect(lambda ac, a=alan, d=d: self.ornek_goster(a, d, ac))
                    g.addWidget(d, n, 0)
                    self.g_kutular[alan, veri] = d
                    if alan == "vses" and veri in ("oto", "yok"):
                        d.bos = "Akıllı" if veri == "oto" else "Ses yok"
                    else:
                        self.ornekci.iste(alan, veri)
            for i in range(g.count()):
                d = g.itemAt(i).widget()
                d.setChecked(d.veri == secili)

    def ornek_geldi(self, alan, veri, yol):
        if alan in ("serit", "dalga"):
            self.g_zaman.resimler[alan, veri] = QPixmap(yol)
            return self.g_zaman.update()
        d = self.g_kutular.get((alan, veri))
        if not d:
            return
        if alan == "vses":
            self.ses_yolu[veri] = yol
            d.koy(str(dalga_resmi(yol)))
        else:
            d.koy(yol)
        if d.n is not None:  # hala uzerindeyiz: simdi oynat
            self.ornek_goster(alan, d, True)

    def ornek_goster(self, alan, d, ac):
        self.ornek_ses.stop()
        if not ac:
            return self.g_ekran.setCurrentIndex(0)
        if alan == "vses":
            if d.veri in self.ses_yolu:
                self.ornek_ses.setSource(QUrl.fromLocalFile(self.ses_yolu[d.veri]))
                self.ornek_ses.play()
        elif d.serit.isNull():
            self.ornekci.iste(alan, d.veri, once=True)
        else:
            self.g_oynat.oynat.pause()
            self.g_buyuk.goster(d.ad, d.serit)
            self.g_ekran.setCurrentIndex(1)

    def y_kurgu(self):
        adlar = [x["ad"] for x in editler() if x["proje"]]
        self.g_edit.clear()
        self.g_edit.addItems(adlar)
        self.g_bos.setText("Henüz düzenlenecek edit yok. Kaynak sayfasından bir edit hazırla; parçaları aşağıdaki zaman çizgisinde sıralanır.")
        self.g_bos.setVisible(not adlar)
        self.form_ac(bool(adlar and self.parcalar))
        var = kb.ayarlar()["muzik"] and any(f.is_file() for f in (kb.KOK / "muzik").rglob("*"))
        self.g_zaman.muzik = "kendi müziğin" if var else ""
        self.g_zaman.adlar = {**{k: e[1] for k, e in kb.EFEKTLER.items()}, **TEMEL_EFEKTLER}
        self.genis_doldur()
        self.doseme_doldur()
        taslak = [x for x in adlar if not (kb.VIDEOLAR / f"{x}.mp4").is_file()]
        akim = kb.DURUM.get("kurgulanan") if kb.DURUM.get("aktif") else None
        if akim in adlar:  # o an islenen edit, eski bitmis edit degil
            self.kurgu_ac(akim)
        elif kb.DURUM.get("aktif"):  # is henuz kurguya gelmedi: eski edit acik kalmasin
            self.kurgu_adi, self.parcalar = None, []
            self.g_zaman.doldur([], 0)
            self.g_edit.setCurrentIndex(-1)
            self.g_edit.setPlaceholderText("Yeni edit hazırlanıyor…")
            self.form_ac(False)
            self.g_bos.setText(f"Yeni edit hazırlanıyor · {kb.ADIMLAR[kb.DURUM['adim']][0]} · %{kb.DURUM['yuzde']}. "
                               "İlk edit kurguya geçince burada kendiliğinden açılır.")
            self.g_bos.show()
            self.kurgu_alt = "Yeni edit hazırlanıyor"
            if SAYFALAR[self.yigin.currentIndex()][0] == "kurgu":
                self.u_proje.setText(self.kurgu_alt)
        elif self.kurgu_adi in adlar:
            self.g_edit.setCurrentText(self.kurgu_adi)
        elif taslak:
            self.kurgu_ac(taslak[0])
        else:  # bitmis editler listeden secilerek acilir
            self.g_edit.setPlaceholderText("Edit seç")
            self.g_edit.setCurrentIndex(-1)

    def kural_kaydet(self):
        self.ayar_yaz(kurallar=self.g_kural.toPlainText().strip())
        self.uyar("Kaydedildi. Sonraki editte yapay zeka bunu dikkate alacak.")

    def kurgu_ac(self, ad):
        if getattr(self, "kurgu_adi", None) and ad != self.kurgu_adi:
            self.otokayit_yaz()  # baska edite gecerken kaydedilmemis is kaybolmasin
        self.kurgu_adi, self.secili = ad, 0
        proje = kb.proje_oku(ad)
        self.parcalar = [dict(p) for p in proje["parcalar"]]
        self.g_edit.setCurrentText(ad)
        self.g_oynat.birak()
        self.g_bekleyen = None
        self.g_gecmis.clear()
        self.g_ileri.clear()
        self.g_zaman.kaynak = proje.get("havuz", {})
        self.g_zaman.kapali, self.g_zaman.kilitli = set(proje.get("kapali", ())), set()
        self.g_zaman.isaretler = [float(t) for t in proje.get("isaretler", ())]
        self.g_zaman.konum = 0.0
        for klip in {p.get("klip") for p in self.parcalar}:
            if klip and (kb.KOK / "editler" / "klipler" / klip).is_file():
                self.ornekci.iste("serit", klip, once=True)
                self.ornekci.iste("dalga", klip, once=True)
                self.seviye_iste(klip)
        self.parca_sec(0)
        self.yazi_listeleri()
        self.surum_tuslari()
        self.bitmis_yukle()
        self.kurgu_alt = f"{ad} · 1080×1920 · 60 fps" if kb.ayarlar()["bicim"] == "dikey" else f"{ad} · 1920×1080 · 60 fps"
        if SAYFALAR[self.yigin.currentIndex()][0] == "kurgu":
            self.u_proje.setText(self.kurgu_alt)
        self.cizgi_sigdir()
        QTimer.singleShot(0, self.cizgi_sigdir)  # yerlesim oturunca genislik degisebilir (denetci sagda)
        self.konuma_git(0.0, cal=False)
        self.imza["otokayit"] = None
        self.otokayit_goster()

    # ---- kurgu: otomatik kayit, tam ekran, paneller ----
    def otokayit_yolu(self, ad=None):
        return kb.KOK / "editler" / ".otokayit" / f"{ad or self.kurgu_adi}.json"

    def otokayit_yaz(self):
        """Kaydedilmemis degisiklik varsa (geri al gecmisi dolu) taslagi yedekler; kaydedilince silinir."""
        if not (self.kurgu_adi and self.g_gecmis):
            return
        veri = json.dumps({"parcalar": self.parcalar, "kapali": sorted(self.g_zaman.kapali),
                           "isaretler": self.g_zaman.isaretler, "zaman": time.time()}, ensure_ascii=False)
        if veri.split('"zaman"')[0] == self.imza.get("otokayit"):
            return
        try:
            yol = self.otokayit_yolu()
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.with_suffix(".tmp").write_text(veri, encoding="utf-8")
            os.replace(yol.with_suffix(".tmp"), yol)
            self.imza["otokayit"] = veri.split('"zaman"')[0]
        except OSError as h:
            kb.log("Otomatik kayit yazilamadi:", h)

    def otokayit_oku(self, ad):
        try:
            return json.loads(self.otokayit_yolu(ad).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def otokayit_goster(self):
        veri = self.otokayit_oku(self.kurgu_adi) if self.kurgu_adi else None
        if veri:
            self.g_kurtar_yazi.setText(f"⚠  Bu editte kaydedilmemiş değişiklikler bulundu ({time.strftime('%d.%m %H:%M', time.localtime(veri.get('zaman', 0)))}).")
        self.g_kurtar.setVisible(bool(veri))

    def otokayit_yukle(self):
        veri = self.otokayit_oku(self.kurgu_adi)
        if veri and veri.get("parcalar"):
            self.gecmise_yaz()
            self.parcalar = [dict(p) for p in veri["parcalar"]]
            self.g_zaman.kapali = set(veri.get("kapali", ()))
            self.g_zaman.isaretler = [float(t) for t in veri.get("isaretler", ())]
            self.parca_sec(0)
            self.bildir("Kaydedilmemiş değişiklikler geri yüklendi. Kalıcı olması için kaydet.", "tamam")
        self.g_kurtar.hide()

    def otokayit_sil(self, ad=None):
        try:
            self.otokayit_yolu(ad).unlink(missing_ok=True)
        except OSError:
            pass
        self.imza["otokayit"] = None
        self.g_kurtar.hide()

    def panel_degis(self, yan):
        w = self.g_sol_kart if yan == "sol" else self.g_sag
        w.setVisible(w.isHidden())
        QTimer.singleShot(0, self.cizgi_sigdir)

    def tam_onizleme(self):
        """Program ekrani tum pencereyi kaplar; cubuklar ve diger paneller gizlenir."""
        self.g_tam = not self.g_tam
        gizle = [self.g_sol_kart, self.g_kaynak_kart, self.g_alt_kart, self.g_sag, self.g_kurtar, self.findChild(QWidget, "yan"),
                 self.findChild(QWidget, "ust"), self.findChild(QWidget, "hat")]
        if self.g_tam:
            self.g_tam_eski = [(w, not w.isHidden()) for w in gizle if w is not None]
            self.g_tam_pencere = self.isFullScreen()
            for w, _ in self.g_tam_eski:
                w.hide()
            self.g_program_kart.setMinimumWidth(0)
            self.g_program_kart.setMaximumWidth(16777215)
            self.showFullScreen()
        else:
            for w, gorunur in getattr(self, "g_tam_eski", ()):
                w.setVisible(gorunur)
            self.g_program_kart.setFixedWidth(300)
            if not self.g_tam_pencere:
                self.showMaximized()
            self.imza["dar"] = None  # dar pencere kurali yeniden uygulansin
        self.g_tam_tusu.setText("✕" if self.g_tam else "⛶")
        self.resizeEvent(None)
        QTimer.singleShot(0, self.cizgi_sigdir)

    def cizgi_sigdir(self):
        en = self.g_kaydirma.viewport().width() - Zaman.SOL - 44  # Zaman.setMinimumWidth: SOL + toplam*px + 40
        px = int(en / max(1.0, self.g_zaman.toplam()))
        self.g_olcek.setValue(px)
        self.g_zaman.yakinlastir(px)  # surgu zaten bu degerdeyse sinyal gelmez; tekerle degisen olcek de sifirlansin

    def secenekler(self, ad):
        hazir_ses = [(v[0], k) for k, v in kb.GECIS_SESLERI.items()]
        if ad == "hiz":
            return [(f"{x}x", x) for x in kb.HIZLAR]
        if ad == "vurus":
            liste = [("Efektsiz" if x == "sade" else TEMEL_EFEKTLER.get(x, x.capitalize()), x) for x in kb.VURUS_ADLARI if x not in kb.EFEKTLER] + [(e[1], k) for k, e in kb.EFEKTLER.items()]
            return liste + [(Path(x).stem, x) for x in kb.efekt_listesi() if "/paket_renk/" not in x]
        if ad == "gecis":
            return [("Otomatik", "oto"), ("Düz kesme", "kes")] + [(yazi, x) for _, g in kb.GECIS_GRUPLARI.values() for x, yazi in g.items()]
        if ad == "filtre":
            return [("Filtresiz", "")] + [(FILTRE_ADLARI.get(x, x), x) for x in kb.FILTRELER] + [(Path(x).stem, x) for x in kb.efekt_listesi() if kb.OZEL_TURLERI[Path(x).suffix.lower()] is None]
        tur = "gecis" if ad == "gses" else "vurus"
        buyuk = set(kb.ses_genis(tur))  # genis, Sonniss ve baglanan klasor: binlerce ses kart/liste olmaz, ayri listede aranir
        sesler = [(f"{Path(x).parent.name}: {Path(x).stem}", x) for x in kb.ses_listesi(tur) if x not in buyuk]
        return [("Otomatik", "oto"), ("Sessiz", "yok")] + hazir_ses + sesler

    def parca_sec(self, i):
        self.secili = i
        self.form_ac(bool(self.parcalar))
        if self.parcalar:
            p = self.parcalar[i]
            varsayilan = {"hiz": 1.0, "filtre": "", "gecis": "oto", "gses": "oto", "vses": "oto", "yazi": "", "tepki": False, "ses": 100, "yazi_bas": 0.0, "yazi_sure": 0.0, "dondur": 0.0}
            for ad, w in self.g_alan.items():
                deger = p.get(ad)
                deger = varsayilan.get(ad) if deger is None else deger
                w.blockSignals(True)
                if isinstance(w, QComboBox):
                    w.clear()
                    for yazi, veri in self.secenekler(ad):
                        w.addItem(yazi, veri)
                    if w.findData(deger) < 0:  # birlesik efekt gibi listede olmayan deger kaybolmasin
                        w.addItem(str(deger), deger)
                    w.setCurrentIndex(w.findData(deger))
                elif isinstance(w, QDoubleSpinBox):
                    w.setValue(float(deger))
                elif isinstance(w, QLineEdit):
                    w.setText(deger)
                else:
                    w.setChecked(bool(deger))
                w.blockSignals(False)
        self.g_zaman.doldur(self.parcalar, self.secili)
        self.saati_yaz()
        self.doseme_doldur()
        self.inceleme_doldur()
        self.oneri_yenile()

    def form_ac(self, acik):
        self.g_form.setEnabled(acik)
        self.g_sag.setEnabled(acik)

    # ---------- denetci yardimcilari ----------
    def renk_sifirla(self):
        if self.parcalar:
            self.gecmise_yaz()
            for ad in kb.RENK_AYARI:
                self.parcalar[self.secili].pop(ad, None)
            self.parca_sec(self.secili)

    def renk_hepsine(self):
        if self.parcalar:
            self.gecmise_yaz()
            p = self.parcalar[self.secili]
            for q in self.parcalar:
                for ad, (_, _, _, v0) in kb.RENK_AYARI.items():
                    if p.get(ad, v0) == v0:
                        q.pop(ad, None)
                    else:
                        q[ad] = p[ad]
            self.parca_sec(self.secili)

    def hiz_rampasi(self, tur):
        """Turuncu cizginin oldugu ani yavaslatir ya da orada kareyi dondurur: parca bolunur, ortadaki parcaya hiz verilir."""
        if not self.parcalar or "video" in self.g_zaman.kilitli:
            return self.uyar("Önce bir edit aç (oyun katmanı kilitli olmamalı).")
        t = self.g_zaman.konum
        i, ic = self.g_zaman.parca_at(t)
        p = self.parcalar[i]
        uzun = (p["son"] - p["bas"]) / p.get("hiz", 1.0)
        bas_ = t - ic
        if tur == "dondur":
            if not 0.5 <= ic <= uzun - 0.5:
                return self.uyar("Turuncu çizgiyi parçanın ortasına getir (uçlardan en az yarım saniye içeri).")
            self.parca_bol()
            self.secili = i
            self.parca_yaz("dondur", 0.4)
            return self.parca_sec(i)
        a0, a1 = max(0.6, ic - 0.5), min(uzun - 0.6, ic + 0.75)
        if a1 - a0 < 0.6:
            return self.uyar("Parça yavaşlatmak için çok kısa ya da çizgi uca çok yakın.")
        self.g_zaman.konum = bas_ + a1
        self.parca_bol()
        self.g_zaman.konum = bas_ + a0
        self.parca_bol()
        self.secili = i + 1
        self.parca_yaz("hiz", 0.5)
        if tur == "yavas_hizli" and i + 2 < len(self.parcalar):
            self.parcalar[i + 2]["hiz"] = 1.25
        self.g_zaman.konum = bas_ + a0
        self.parca_sec(i + 1)

    def oneri_listesi(self):
        """Secili parca icin uygulanabilir oneriler: (metin, is). Kurala dayali; yapay zeka modeli gerekmez."""
        if not self.parcalar:
            return []
        p = self.parcalar[self.secili]
        meta = self.g_zaman.kaynak.get(p.get("klip"), {}) or {}
        hiz = p.get("hiz", 1.0)
        liste = []
        metin = str(meta.get("kanca") or meta.get("baslik") or "")[:40].replace("i", "İ").upper()
        if self.secili == 0 and not p.get("yazi") and metin:
            liste.append((f'Kancaya yazı ekle: "{metin}"', lambda: self.parca_yaz("yazi", metin)))
        if p.get("vurus", "sade") == "sade" and (p.get("puan") or meta.get("puan") or 0) >= 8:
            liste.append(("Güçlü an: kademeli zum ekle", lambda: self.parca_yaz("vurus", "kademe")))
        if p.get("ses", 100) < 70:
            liste.append(("Oyun sesi kısık: %100'e çıkar", lambda: self.parca_yaz("ses", 100)))
        if (p["son"] - p["bas"]) / hiz > 15:
            liste.append(("Parça uzun: 12 saniyeye kısalt", lambda: self.parca_yaz("son", round(p["bas"] + 12 * hiz, 2))))
        if p.get("vses", "oto") in ("oto", "yok") and meta.get("tur") == "komik":
            ses = next(iter(kb.GECIS_SESLERI), None)
            if ses:
                liste.append(("Komik an: ses efekti ekle", lambda: self.parca_yaz("vses", ses)))
        if not p.get("dondur") and meta.get("tur") in ("fail", "aksiyon"):
            liste.append(("Parça sonunda 0,4 sn kare dondur", lambda: self.parca_yaz("dondur", 0.4)))
        if p.get("gecis", "oto") == "oto" and self.secili and p.get("tur") == "kanca":
            liste.append(("Kancaya düz kesimle gir", lambda: self.parca_yaz("gecis", "kes")))
        return liste

    def oneri_yenile(self):
        liste = self.oneri_listesi()
        if liste:
            self.g_oneri_sira %= len(liste)
            self.g_oneri.setText(liste[self.g_oneri_sira][0])
        else:
            self.g_oneri.setText("Bu parça için öneri yok.")
        self.g_oneri_uygula.setEnabled(bool(liste))
        self.g_oneri_baska.setEnabled(len(liste) > 1)

    def oneri_sonraki(self):
        self.g_oneri_sira += 1
        self.oneri_yenile()

    def oneri_uygula(self):
        liste = self.oneri_listesi()
        if liste:
            liste[self.g_oneri_sira % len(liste)][1]()
            self.parca_sec(self.secili)

    def parca_yaz(self, ad, deger):
        if self.parcalar:
            if ("yazi" in self.g_zaman.kilitli and ad.startswith("yazi")) or ("video" in self.g_zaman.kilitli and ad in ("bas", "son")):
                return
            if self.parcalar[self.secili].get(ad) != deger:
                self.gecmise_yaz((self.secili, ad) if ad == "yazi" else None)
            self.parcalar[self.secili][ad] = deger
            if ad in ("bas", "son", "yazi", "yazi_bas", "yazi_sure", "vurus", "vses", "hiz", "gecis"):
                self.g_zaman.doldur(self.parcalar, self.secili)
                self.saati_yaz()
            if ad in ("yazi", "yazi_bas", "yazi_sure", "vurus"):
                if ad != "yazi":
                    self.inceleme_doldur()
                else:
                    self.yazi_listesi()
                    self.program_guncelle()

    def yazilari_kaydir(self, fark):
        if any(p.get("yazi") for p in self.parcalar):
            self.gecmise_yaz()
            for p in self.parcalar:
                if p.get("yazi"):
                    p["yazi_bas"] = round(max(0.0, (p.get("yazi_bas") or 0.0) + fark), 1)
            self.parca_sec(self.secili)

    # geri al / ileri al
    def gecmise_yaz(self, anahtar=None):
        if anahtar is not None and self.g_gecmis and self.g_gecmis[-1][2] == anahtar:
            return  # yazi yazarken her harf ayri adim olmasin
        self.g_gecmis.append((json.dumps(self.parcalar), self.secili, anahtar))
        del self.g_gecmis[:-100]
        self.g_ileri.clear()
        if self.g_bitmis_yer:
            QTimer.singleShot(0, self.bitmis_yukle)

    def _gecmisten(self, al, koy):
        if al:
            koy.append((json.dumps(self.parcalar), self.secili, None))
            veri, secili, _ = al.pop()
            self.parcalar = json.loads(veri)
            self.parca_sec(min(secili, len(self.parcalar) - 1))

    def geri_al(self):
        self._gecmisten(self.g_gecmis, self.g_ileri)

    def ileri_al(self):
        self._gecmisten(self.g_ileri, self.g_gecmis)

    def parca_tasi(self, yon):
        if "video" in self.g_zaman.kilitli:
            return self.uyar("Oyun katmanı kilitli (V1).")
        i, j = self.secili, self.secili + yon
        if 0 <= j < len(self.parcalar):
            self.gecmise_yaz()
            self.parcalar[i], self.parcalar[j] = self.parcalar[j], self.parcalar[i]
            self.parca_sec(j)

    def parca_sil(self):
        if "video" in self.g_zaman.kilitli:
            return self.uyar("Oyun katmanı kilitli (V1).")
        if len(self.parcalar) > 1:
            self.gecmise_yaz()
            del self.parcalar[self.secili]
            self.parca_sec(min(self.secili, len(self.parcalar) - 1))

    def parca_cogalt(self):
        if "video" in self.g_zaman.kilitli:
            return self.uyar("Oyun katmanı kilitli (V1).")
        if self.parcalar:
            self.gecmise_yaz()
            self.parcalar.insert(self.secili + 1, dict(self.parcalar[self.secili]))
            self.parca_sec(self.secili + 1)

    def parca_bol(self):
        """Oynatma cizgisinin altindaki parcayi ikiye ayirir."""
        if "video" in self.g_zaman.kilitli:
            return self.uyar("Oyun katmanı kilitli (V1).")
        if not self.parcalar:
            return
        i, ic = self.g_zaman.parca_at(self.g_zaman.konum)
        p = self.parcalar[i]
        kes = ic * p.get("hiz", 1.0)  # kaynak saniyesi
        if not 0.5 <= kes <= p["son"] - p["bas"] - 0.5:
            return self.uyar("Bölmek için turuncu çizgiyi bir parçanın ortasına getir (uçlardan en az yarım saniye içeri).")
        self.gecmise_yaz()
        an = self.g_zaman.an(p)
        sol, sag = dict(p), dict(p)
        sol["son"] = sag["bas"] = round(p["bas"] + kes, 2)
        sag["gecis"], sag["yorum"] = "kes", []
        # efekt, ses ve yazi hangi yarida basliyorsa orada kalir
        for ad, bosalt, yer in (("vurus", "sade", an), ("vses", "oto", p.get("ses_an", an)), ("yazi", "", p.get("yazi_bas", 0.0))):
            (sag if yer < kes else sol)[ad] = bosalt
        for ad in ("an", "ses_an", "yazi_bas"):
            if sag.get(ad) is not None:
                sag[ad] = round(max(0.0, sag[ad] - kes), 2)
        if p.get("vurus") not in (None, "", "sade") and an < kes:
            sol["an"] = round(an, 2)
        elif sag.get("vurus") != "sade":
            sag["an"] = round(max(0.0, an - kes), 2)
        self.parcalar[i:i + 1] = [sol, sag]
        self.parca_sec(i + 1)

    def zaman_menusu(self, yer):
        m = QMenu(self)
        for yazi, is_ in (("✂ Buradan böl", self.parca_bol), ("Çoğalt", self.parca_cogalt), ("Sil", self.parca_sil),
                          ("Efekti kaldır", lambda: self.parca_yaz("vurus", "sade")), ("Yazıyı kaldır", lambda: (self.parca_yaz("yazi", ""), self.parca_sec(self.secili))),
                          ("İşaretleri temizle", lambda: (self.g_zaman.isaretler.clear(), self.g_zaman.update()))):
            m.addAction(yazi, is_)
        m.exec(yer)

    # zaman cizgisini oynatma: kaynak klipler sirayla calar
    def saati_yaz(self):
        self.g_saat.setText(f"{zaman_kodu(self.g_zaman.konum)} / {zaman_kodu(self.g_zaman.toplam())}")

    def konuma_git(self, sn, cal=None):
        self.saati_yaz()
        if not self.parcalar:
            return
        i, ic = self.g_zaman.parca_at(sn)
        p, o = self.parcalar[i], self.g_oynat.oynat
        cal = self.aktif_oynatici().playbackState() == QMediaPlayer.PlayingState if cal is None else cal
        if self.g_bitmis_yer:
            self.program_guncelle()
            return self.bitmis_sar(i, ic, cal)
        self.g_calan = i
        self.program_guncelle()
        yol = kb.KOK / "editler" / "klipler" / p["klip"]
        ms = int((p["bas"] + ic * p.get("hiz", 1.0)) * 1000)
        o.setPlaybackRate(p.get("hiz", 1.0))
        if o.source() != QUrl.fromLocalFile(str(yol)):
            if not yol.exists():
                return
            self.g_bekleyen, self.g_oynat.yol = (ms, cal), str(yol)
            o.setSource(QUrl.fromLocalFile(str(yol)))
        elif self.g_bekleyen:  # klip hala yukleniyor: hazir olunca buraya sarilsin
            self.g_bekleyen = (ms, cal)
        else:
            o.setPosition(ms)
            (o.play if cal else o.pause)()
        self.g_oynat_tusu.setText("❚❚ Durdur" if cal else "▶ Oynat")

    def kaynak_hazir(self, durum):
        if self.g_bekleyen and durum in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia):
            QTimer.singleShot(0, self.kaynakta_git)  # sinyalin icinden sarma yutuluyor

    def kaynakta_git(self):
        if not self.g_bekleyen:
            return
        (ms, cal), self.g_bekleyen = self.g_bekleyen, None  # arada gelen yeni istek kazanir
        o = self.g_oynat.oynat
        (o.play if cal else o.pause)()
        o.setPosition(ms)

    def cizgi_oynat(self):
        o = self.aktif_oynatici()
        if o.playbackState() == QMediaPlayer.PlayingState:
            o.pause()
            return self.g_oynat_tusu.setText("▶ Oynat")
        z = self.g_zaman
        if z.konum >= z.toplam() - 0.1:
            z.konum = 0.0
        self.g_ekran.setCurrentIndex(0)
        self.konuma_git(z.konum, cal=True)

    def kaynak_konumu(self, ms):
        o, z = self.g_oynat.oynat, self.g_zaman
        if o.playbackState() != QMediaPlayer.PlayingState or self.g_bekleyen or not 0 <= self.g_calan < len(self.parcalar):
            return
        p = self.parcalar[self.g_calan]
        if ms / 1000 < p["bas"] - 1:  # sarma yutulmus: yeniden sar, yoksa cizgi parca basinda bekler
            return o.setPosition(int(p["bas"] * 1000))
        if ms / 1000 >= p["son"]:
            if self.g_calan + 1 >= len(self.parcalar):
                o.pause()
                z.konum = z.toplam()
                self.g_oynat_tusu.setText("▶ Oynat")
            else:
                z.konum = z.baslangic(self.g_calan + 1)
                self.konuma_git(z.konum, cal=True)
        else:
            z.konum = z.baslangic(self.g_calan) + max(0.0, ms / 1000 - p["bas"]) / p.get("hiz", 1.0)
        z.update()
        self.saati_yaz()
        self.program_guncelle()
        x = int(z.x(z.konum))
        self.g_kaydirma.ensureVisible(x, 0, 60, 0)

    def kurgu_kaydet(self, sessiz=False, ek=None):
        if not self.kurgu_adi:
            self.uyar("Düzenlenecek edit yok. Önce bir edit hazırla.")
            return None
        try:
            z = self.g_zaman
            ad = kb.yeni_surum(self.kurgu_adi, self.parcalar, {"kapali": sorted(z.kapali), "isaretler": [round(t, 2) for t in z.isaretler], **(ek or {})})
        except (ValueError, OSError) as h:
            self.uyar(str(h))
            return None
        self.otokayit_sil(self.kurgu_adi)
        self.g_gecmis.clear()  # kaydedildi: yeni edite gecerken eskisi yeniden yedeklenmesin
        self.kurgu_adi = ad
        self.y_kurgu()
        self.kurgu_ac(ad)
        if not sessiz:
            self.uyar(f"Kaydedildi: {ad}")
        return ad

    def kurgu_olustur(self):
        if kb.DURUM["aktif"]:
            return self.uyar("Şu an başka bir iş sürüyor.")
        if not self.kurgu_adi:
            return self.uyar("Düzenlenecek edit yok. Önce bir edit hazırla.")
        secim = self.disa_aktar_penceresi()
        if secim is None:
            return
        ek, secenek = secim
        ad = self.kurgu_kaydet(sessiz=True, ek=ek)
        if ad:
            self.g_oynat.birak()
            self.g_bitmis_yer = None
            self.g_bitmis.birak()  # Windows acik dosyanin ustune yazdirmaz
            self.baslat(ad, secenek, is_=kb.olustur)

    def disa_aktar_penceresi(self):
        """Videoyu olusturmadan once: format, boyut, kapak, ses ve nereye gidecegi. Vazgecilirse None."""
        a = kb.ayarlar()
        d = QDialog(self)
        d.setWindowTitle("Dışa aktar")
        d.setMinimumWidth(620)
        sure = sum((p["son"] - p["bas"]) / p.get("hiz", 1.0) + p.get("dondur", 0) for p in self.parcalar)
        bicim = QComboBox()
        bicim.addItem("Dikey 9:16 · 1080×1920", "dikey")
        bicim.addItem("Yatay 16:9 · 1920×1080", "yatay")
        bicim.setCurrentIndex(bicim.findData(a["bicim"]))
        sinir = QSpinBox()
        sinir.setRange(8, 500)
        sinir.setSuffix(" MB")
        sinir.setValue(int(a["boyut_mb"]))
        tahmin = etiket("", "soluk", False)

        def tahmin_yaz():
            kbps = min(12000, sinir.value() * 8 * 1000 * 0.9 / max(sure, 1) - 192)  # birlestir() ile ayni hesap
            mb = (kbps + 192) * sure / 8 / 1000
            tahmin.setText(f"Süre ~{int(sure) // 60:02d}:{int(sure) % 60:02d} · tahmini boyut ~{mb:.0f} MB · görüntü {kbps / 1000:.1f} Mbit/sn")
        sinir.valueChanged.connect(lambda _: tahmin_yaz())
        tahmin_yaz()
        kapak = QComboBox()
        kapak.addItem("Otomatik (kanca anı)", None)
        for n, p in enumerate(self.parcalar):
            m = self.g_zaman.kaynak.get(p.get("klip"), {}) or {}
            kapak.addItem(f"{n + 1}. parça · {str(m.get('baslik') or p.get('klip'))[:40]}", n)
        kapak_yazi = QLineEdit()
        kapak_yazi.setMaxLength(32)
        ilk = self.g_zaman.kaynak.get(self.parcalar[0].get("klip"), {}) or {} if self.parcalar else {}
        kapak_yazi.setPlaceholderText(str(ilk.get("kanca") or ilk.get("baslik") or "Kapak yazısı")[:32])
        discord_var = bool(a["discord_token"] and a["hedef_kanal"].isdigit())
        discord = QCheckBox("Discord'a gönder" + ("" if discord_var else " (Ayarlar > Discord'da bağlı değil)"))
        discord.setEnabled(discord_var)
        discord.setChecked(discord_var and a["oto_gonder"])
        masaustu = QCheckBox("Masaüstündeki KlipBot klasörüne kopyala")
        masaustu.setChecked(not discord.isChecked())
        normalize = QCheckBox("Sesi normalize et (−14 LUFS)")
        normalize.setChecked(a["normalize"])
        bip = QCheckBox("Küfürleri biple")
        bip.setChecked(a["bip"])
        diger = [x["ad"] for x in editler() if x["proje"] and not x["video"] and x["ad"] != self.kurgu_adi]
        sira = QCheckBox(f"Bekleyen {len(diger)} taslağı da sırayla oluştur")
        sira.setVisible(bool(diger))
        sira.setToolTip("\n".join(diger))
        metin = QCheckBox("Yükleme metni yaz (başlık, açıklama ve etiketler; videonun yanında .txt)")
        metin.setChecked(a.get("yukleme_metni", True))
        f = QFormLayout()
        f.setVerticalSpacing(8)
        f.addRow("Edit", etiket(self.kurgu_adi, "", False))
        f.addRow("Format", bicim)
        f.addRow("Dosya sınırı", sinir)
        f.addRow("", tahmin)
        f.addRow("Kapak karesi", kapak)
        f.addRow("Kapak yazısı", kapak_yazi)
        v = QVBoxLayout(d)
        ekle(v, etiket("Dışa aktar", "sayfabasi"), f, etiket("Ses", "altbaslik"), normalize, bip,
             etiket("Bittiğinde", "altbaslik"), etiket("Video her zaman Editler klasörüne kaydedilir.", "soluk"), discord, masaustu, metin, sira,
             satir(None, dugme("İptal", d.reject), dugme("Videoyu oluştur", d.accept, "ana")))
        if not d.exec():
            return None
        self.ayar_yaz(normalize=normalize.isChecked(), bip=bip.isChecked(), yukleme_metni=metin.isChecked())
        for w, x in ((self.g_normalize, normalize.isChecked()), (self.g_bip, bip.isChecked())):
            w.blockSignals(True)
            w.setChecked(x)
            w.blockSignals(False)
        ek = {"kapak_parca": kapak.currentData(), "kapak_yazi": kapak_yazi.text().strip()}
        secenek = {"ayar": {"bicim": bicim.currentData(), "boyut_mb": sinir.value()},
                   "discord": discord.isChecked(), "masaustu": masaustu.isChecked(), "metin": metin.isChecked(),
                   "sira": diger if sira.isChecked() else []}
        return ek, secenek

    def ses_ekle(self):
        if not self.parcalar:
            return self.uyar("Önce bir edit aç.")
        yol, _ = QFileDialog.getOpenFileName(self, "Ses efekti seç", "", "Ses dosyası (*.mp3 *.wav *.ogg *.m4a)")
        if not yol:
            return
        sure, tamam = QInputDialog.getDouble(self, "Ses efekti", "Kaç saniyesi kullanılsın? (en çok 10)", 2.0, 0.1, 10.0, 1)
        if not tamam:
            return
        try:
            goreli = kb.ses_ekle(Path(yol).read_bytes(), Path(yol).stem, "vurus", 0, sure, True)
        except (ValueError, OSError) as h:
            return self.uyar(str(h))
        self.gecmise_yaz()
        self.parcalar[self.secili]["vses"] = goreli
        self.parca_sec(self.secili)

    # ---------- editler ----------
    def s_editler(self):
        s, v = sayfa("Editler", "")
        self.e_sirala = QComboBox()
        for yazi, veri in (("En yeni", "zaman"), ("Puan", "puan")):
            self.e_sirala.addItem(yazi, veri)
        self.e_sirala.activated.connect(lambda _: self.y_editler())
        self.e_bilgi = etiket("", "soluk", False)
        self.e_ara = QLineEdit()
        self.e_ara.setPlaceholderText("🔍  Edit ara")
        self.e_ara.setClearButtonEnabled(True)
        self.e_ara.setFixedWidth(200)
        self.e_oyun, self.e_gonderim = QComboBox(), QComboBox()
        self.e_oyun.setMinimumWidth(150)
        for yazi, veri in (("Discord: tümü", ""), ("Gönderilmedi", "hayir"), ("Discord'a gönderildi", "evet")):
            self.e_gonderim.addItem(yazi, veri)
        self.e_ara.textChanged.connect(lambda _: self.y_editler())
        for kutu in (self.e_oyun, self.e_gonderim):
            kutu.activated.connect(lambda _: self.y_editler())
        ekle(v, satir(self.e_ara, self.e_oyun, self.e_gonderim, etiket("Sırala", "soluk", False), self.e_sirala, None, self.e_bilgi,
                      self.klasor_dugmeleri(), dugme("Son 3'ü Discord'a gönder", self.ucunu_gonder, "ana")))
        # olusturma sirasi: Disa aktar'da birden fazla edit secilince
        self.e_kuyruk_liste = QListWidget()
        self.e_kuyruk_liste.setMaximumHeight(120)
        self.e_kuyruk = kart("Oluşturma sırası", self.e_kuyruk_liste,
                             satir(dugme("Seçileni sıradan çıkar", self.kuyruktan_cikar), dugme("Hatalıları yeniden dene", self.kuyruk_yeniden), None,
                                   dugme("Temizle", self.kuyruk_temizle), bosluk=6))
        self.e_kuyruk.hide()
        ekle(v, self.e_kuyruk)
        # toplu islem cubugu: en az bir kart isaretliyken gorunur
        t = self.e_toplu = QFrame()
        t.setStyleSheet("QFrame{background:#343b63;border:1px solid @accent;border-radius:10px}QLabel{border:0;background:transparent}")
        self.e_toplu_yazi = etiket("", "", False)
        self.e_toplu_yazi.setStyleSheet("color:@accent;font-weight:700;border:0;background:transparent")
        h = QHBoxLayout(t)
        h.setContentsMargins(12, 6, 8, 6)
        h.addWidget(self.e_toplu_yazi)
        h.addStretch(1)
        h.addWidget(dugme("Discord'a gönder", lambda: self.gonder(*self.e_secilenler()), "ana"))
        h.addWidget(dugme("Sil", self.secilenleri_sil, "tehlike"))
        h.addWidget(dugme("Seçimi kaldır", lambda: [k.secim.setChecked(False) for k in self.edit_kartlari]))
        t.hide()
        self.e_bos = BosDurum("Henüz hazır video yok", "Kaynak sayfasından klip seçip edit hazırla ya da 'Otomatik başlat' ile son yayın kliplerini işlet. "
                              "Hazır videolar burada kapaklarıyla listelenir.", "Otomatik başlat", self.otomatik_edit, "editler")
        izgara = QWidget()
        self.e_izgara = QGridLayout(izgara)
        self.e_izgara.setContentsMargins(0, 0, 0, 0)
        self.e_izgara.setSpacing(10)
        self.e_izgara.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.edit_kartlari, self.e_secili = [], None
        sol = QVBoxLayout()
        ekle(sol, self.e_bos, izgara, None)
        # sag: secili editin ayrintisi
        self.e_detay = kart("")
        self.e_detay.setFixedWidth(300)
        dv = self.e_detay.icerik
        self.e_d_resim = Resim(300, oynat=True)
        self.e_d_resim.setFixedWidth(170)
        self.e_d_resim.tiklandi.connect(lambda: self.e_secili and self.oynat_penceresi(self.e_secili))
        self.e_d_ad = etiket("", "altbaslik")
        self.e_d_puan = etiket("", "", False)
        self.e_d_puan.setStyleSheet("font-size:26px;font-weight:700;color:@accent")
        self.e_d_bilgi = etiket("", "soluk")
        self.e_d_duzenle = dugme("Düzenle", lambda: self.e_secili and self.kurguda_ac(self.e_secili))
        izg = QGridLayout()
        izg.setSpacing(6)
        izg.addWidget(self.e_d_duzenle, 0, 0)
        izg.addWidget(dugme("Discord'a gönder", lambda: self.e_secili and self.gonder(self.e_secili), "ana"), 0, 1)
        izg.addWidget(dugme("Dışa aktar", lambda: self.e_secili and self.disa_aktar(self.e_secili)), 1, 0)
        izg.addWidget(dugme("Klasörde göster", lambda: klasor_ac(kb.VIDEOLAR)), 1, 1)
        izg.addWidget(dugme("Yükleme metni", lambda: self.e_secili and self.yukleme_metni_ac(self.e_secili)), 2, 0, 1, 2)
        ekle(dv, self.e_d_resim, self.e_d_ad, self.e_d_puan, izg, self.e_d_bilgi, None,
             dugme("Editi sil", lambda: self.e_secili and self.edit_sil(self.e_secili), "tehlike"))
        dv.setAlignment(self.e_d_resim, Qt.AlignHCenter)
        govde = QHBoxLayout()
        govde.setSpacing(14)
        govde.addLayout(sol, 1)
        govde.addWidget(self.e_detay, 0, Qt.AlignTop)
        ekle(v, t, govde, esneme=0)
        v.addStretch(1)
        return s

    def y_editler(self):
        tum = [(x, *edit_bilgisi(x)) for x in editler() if x["video"]]
        gonderilen = kb.gonderilenler()
        oyunlar = sorted({str(x["proje"].get("oyun")) for x, *_ in tum if x["proje"] and x["proje"].get("oyun")})
        if oyunlar != [self.e_oyun.itemData(i) for i in range(1, self.e_oyun.count())]:
            secili = self.e_oyun.currentData()
            self.e_oyun.clear()
            self.e_oyun.addItem("Tüm oyunlar", "")
            for o in oyunlar:
                self.e_oyun.addItem(o, o)
            self.e_oyun.setCurrentIndex(max(0, self.e_oyun.findData(secili)))
        aranan, oyun, gonderim = self.e_ara.text().strip().casefold(), self.e_oyun.currentData(), self.e_gonderim.currentData()
        liste = [t for t in tum if aranan in t[0]["ad"].casefold()
                 and (not oyun or (t[0]["proje"] or {}).get("oyun") == oyun)
                 and (not gonderim or (t[0]["ad"] in gonderilen) == (gonderim == "evet"))]
        self.e_bilgi.setText(f"{len(liste)} / {len(tum)} edit" if len(liste) != len(tum) else f"{len(tum)} edit")
        if self.e_sirala.currentData() == "puan":
            liste.sort(key=lambda t: -(t[1] or 0))
        imza = [(str(x["video"]), x["video"].stat().st_mtime if x["video"].exists() else 0, puan, x["ad"] in gonderilen) for x, puan, *_ in liste]
        if not liste and tum:  # suzgec bos birakti: bos sayfa degil
            self.e_bos.yazi.setText("Aramaya ya da süzgece uyan edit yok.")
        elif not tum:
            self.e_bos.yazi.setText("Kaynak sayfasından klip seçip edit hazırla ya da 'Otomatik başlat' ile son yayın kliplerini işlet. "
                                    "Hazır videolar burada kapaklarıyla listelenir.")
        if imza == self.imza.get("editler") and self.edit_kartlari:  # degismediyse kartlar (ve secimler) yerinde kalir
            return
        self.imza["editler"] = imza
        bosalt(self.e_izgara)
        self.edit_kartlari = []
        for n, (x, puan, sure, adet) in enumerate(liste):
            yol = x["video"]
            k = QFrame()
            k.setObjectName("kart")
            k.setFixedWidth(176)
            v = QVBoxLayout(k)
            v.setContentsMargins(6, 6, 6, 8)
            v.setSpacing(6)
            k.yol, k.bilgi = yol, (x, puan, sure, adet)
            k.resim = Resim(272, n, sag=f"{int(sure) // 60:02d}:{int(sure) % 60:02d}" if sure else "", oynat=True)
            k.resim.koy(kapak(yol))
            k.resim.tiklandi.connect(lambda p=yol: self.oynat_penceresi(p))
            k.secim = QCheckBox()
            k.secim.setToolTip("Toplu işlem için seç")
            k.secim.setAccessibleName(f"{x['ad']} seç")
            k.secim.toggled.connect(lambda _: self.e_toplu_boya())
            ad = etiket(x["ad"], "", False)
            ad.setStyleSheet("font-weight:600")
            ad.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            ad.setToolTip(x["ad"])
            p_yazi = etiket(f"{puan:.1f}".replace(".", ",") if puan is not None else "", "", False)
            p_yazi.setStyleSheet("color:@accent;font-weight:800")
            bas = satir(k.secim, bosluk=4)
            bas.addWidget(ad, 1)
            bas.addWidget(p_yazi)
            diger = dugme("⋯", ipucu="Dışa aktar, klasör, sil")
            diger.clicked.connect(lambda _=False, p=yol, d=diger: self.edit_menusu(p, d))
            duzenle = dugme("Düzenle", lambda p=yol: self.kurguda_ac(p))
            duzenle.setEnabled(x["proje"] is not None)
            gonder = dugme("↗", lambda p=yol: self.gonder(p), ipucu="Discord'a gönder")
            for d in (diger, gonder):
                d.setFixedWidth(32)
                d.setStyleSheet("padding:4px 0")
            durum = etiket(f"{adet} parça" if adet else "Proje dosyası yok", "soluk", False)
            gitti = etiket("✓ Discord" if x["ad"] in gonderilen else "", "", False)
            gitti.setStyleSheet("color:#3ddc97;font-size:11px;font-weight:700")
            gitti.setToolTip(time.strftime("Gönderildi: %d.%m %H:%M", time.localtime(gonderilen[x["ad"]])) if x["ad"] in gonderilen else "")
            ekle(v, k.resim, bas, satir(durum, None, gitti, bosluk=4), satir(duzenle, gonder, diger, bosluk=4))
            k.mousePressEvent = lambda _o, p=yol: self.e_goster(p)
            self.edit_kartlari.append(canli(k))
        self.e_dizilim()
        self.e_bos.setVisible(not liste)
        self.e_detay.setVisible(bool(liste))
        yollar = [k.yol for k in self.edit_kartlari]
        self.e_goster(self.e_secili if self.e_secili in yollar else (yollar[0] if yollar else None))
        self.e_toplu_boya()

    def e_dizilim(self):
        """Kartlar pencere genisligine gore sutunlara dizilir; yeniden olusturulmaz."""
        if not getattr(self, "edit_kartlari", None):
            return
        sutun = max(2, (self.width() - 60 - 300 - 80) // 186)
        for n, k in enumerate(self.edit_kartlari):
            self.e_izgara.addWidget(k, n // sutun, n % sutun)

    def e_goster(self, yol):
        self.e_secili = yol
        for k in self.edit_kartlari:
            k.setStyleSheet("#kart{border:1px solid @accent}" if k.yol == yol else "")
        k = next((k for k in self.edit_kartlari if k.yol == yol), None)
        if not k:
            return
        x, puan, sure, adet = k.bilgi
        self.e_d_resim.sag = f"{int(sure) // 60:02d}:{int(sure) % 60:02d}" if sure else ""
        self.e_d_resim.koy(kapak(yol))
        self.e_d_ad.setText(x["ad"])
        self.e_d_puan.setText(f"{puan:.1f}".replace(".", ",") if puan is not None else "")
        try:
            boyut, zaman = yol.stat().st_size / 1e6, time.strftime("%d.%m.%Y %H:%M", time.localtime(yol.stat().st_mtime))
        except OSError:
            boyut, zaman = 0, ""
        gitti = kb.gonderilenler().get(x["ad"])
        metin = yol.with_suffix(".txt")
        self.e_d_bilgi.setText(f"Süre  {int(sure) // 60:02d}:{int(sure) % 60:02d}\nParça  {adet}\nBoyut  {boyut:.1f} MB\nOluşturma  {zaman}"
                               + (f"\nDiscord  {time.strftime('%d.%m %H:%M', time.localtime(gitti))}" if gitti else "\nDiscord  gönderilmedi")
                               + ("\nYükleme metni  var" if metin.exists() else ""))
        self.e_d_duzenle.setEnabled(x["proje"] is not None)

    def yukleme_metni_ac(self, yol):
        """Baslik, aciklama, etiketler: kopyalanip elle yuklemede yapistirilir. Yoksa yazilir."""
        txt = Path(yol).with_suffix(".txt")
        try:
            if not txt.exists():
                txt.write_text(kb.yukleme_metni(Path(yol).stem), encoding="utf-8")
            metin = txt.read_text(encoding="utf-8")
        except (OSError, ValueError) as h:
            return self.uyar(f"Yükleme metni hazırlanamadı (proje dosyası gerekli): {h}")
        d = QDialog(self)
        d.setWindowTitle("Yükleme metni")
        d.resize(620, 480)
        kutu = QPlainTextEdit(metin)
        v = QVBoxLayout(d)

        def kaydet_():
            txt.write_text(kutu.toPlainText(), encoding="utf-8")
            d.accept()
        ekle(v, etiket("YouTube, TikTok ya da Instagram'a yüklerken kopyalayıp yapıştır. Değiştirip kaydedebilirsin.", "soluk"), kutu,
             satir(dugme("Kopyala", lambda: QApplication.clipboard().setText(kutu.toPlainText())), None,
                   dugme("Kapat", d.reject), dugme("Kaydet", kaydet_, "ana")))
        d.exec()

    def kuyruk_tik(self):
        kuyruk = kb.DURUM.get("kuyruk") or []
        imza = [(x["ad"], x["durum"]) for x in kuyruk]
        if imza == self.imza.get("kuyruk"):
            return
        self.imza["kuyruk"] = imza
        self.e_kuyruk.setVisible(len(kuyruk) > 1 or any(x["durum"] == "hata" for x in kuyruk))
        secili = self.e_kuyruk_liste.currentRow()
        self.e_kuyruk_liste.clear()
        yazi = {"bekliyor": "⏳ Bekliyor", "isleniyor": "▶ Oluşturuluyor", "hazir": "✓ Hazır", "hata": "✕ Hata", "cikarildi": "— Sıradan çıkarıldı"}
        for x in kuyruk:
            o = QListWidgetItem(f"{yazi.get(x['durum'], x['durum'])}   {x['ad']}" + (f"   · {x['hata']}" if x["hata"] else ""))
            o.setToolTip(x["hata"] or x["ad"])
            self.e_kuyruk_liste.addItem(o)
        self.e_kuyruk_liste.setCurrentRow(min(secili, len(kuyruk) - 1))

    def kuyruktan_cikar(self):
        kuyruk, i = kb.DURUM.get("kuyruk") or [], self.e_kuyruk_liste.currentRow()
        if not 0 <= i < len(kuyruk):
            return self.uyar("Listeden bir edit seç.")
        if kuyruk[i]["durum"] != "bekliyor":
            return self.uyar("Yalnız sırada bekleyen edit çıkarılabilir.")
        kuyruk[i]["durum"] = "cikarildi"  # motor bu adimi atlar
        self.kuyruk_tik()

    def kuyruk_yeniden(self):
        hatali = [x["ad"] for x in kb.DURUM.get("kuyruk") or [] if x["durum"] == "hata"]
        if not hatali:
            return self.uyar("Hatalı edit yok.")
        if kb.DURUM["aktif"]:
            return self.uyar("Şu an bir iş sürüyor; bitince yeniden dene.")
        secenek = dict(kb.DURUM.get("kuyruk_secenek") or {})
        secenek["sira"] = hatali[1:]
        self.baslat(hatali[0], secenek, is_=kb.olustur, git=None)
        self.bildir(f"{len(hatali)} edit yeniden oluşturuluyor.", "bilgi")

    def kuyruk_temizle(self):
        if kb.DURUM["aktif"]:
            return self.uyar("Sıra çalışırken temizlenemez; bekleyenleri tek tek çıkarabilirsin.")
        kb.DURUM["kuyruk"] = []
        self.kuyruk_tik()

    def e_secilenler(self):
        return [k.yol for k in self.edit_kartlari if k.secim.isChecked()]

    def e_toplu_boya(self):
        n = len(self.e_secilenler())
        self.e_toplu.setVisible(n > 0)
        self.e_toplu_yazi.setText(f"{n} edit seçili")

    def secilenleri_sil(self):
        yollar = self.e_secilenler()
        if yollar and self.sor(f"{len(yollar)} edit kalıcı olarak silinsin mi?"):
            for p in yollar:
                self.edit_sil(p, sor=False)
            self.y_editler()

    def edit_sec(self, ad):
        for k in self.edit_kartlari:
            if k.yol.stem == ad:
                self.oynat_penceresi(k.yol)

    def oynat_penceresi(self, yol):
        d = QDialog(self)
        d.setWindowTitle(Path(yol).stem)
        d.resize(420, min(760, self.height() - 40))
        o = d.oynatici = Oynatici(360)
        QVBoxLayout(d).addWidget(o)
        d.finished.connect(lambda _: (o.birak(), d.deleteLater()))
        self._oynatma = d
        d.open()
        o.ac(yol)

    def birak(self):
        """Dosyayi tutan oynaticilar kapanir (Windows'ta acik dosya silinemez)."""
        d = getattr(self, "_oynatma", None)
        if d:
            try:
                d.close()
            except RuntimeError:  # pencere zaten silinmis
                pass
        self.g_oynat.birak()

    def edit_menusu(self, p, dugme_):
        m = QMenu(self)
        for ad, f in (("Dışa aktar", lambda: self.disa_aktar(p)), ("Klasörde göster", lambda: klasor_ac(kb.VIDEOLAR)),
                      ("Sil", lambda: self.edit_sil(p))):
            m.addAction(ad, f)
        m.exec(dugme_.mapToGlobal(dugme_.rect().bottomLeft()))

    def disa_aktar(self, p):
        hedef, _ = QFileDialog.getSaveFileName(self, "Dışa aktar", str(Path.home() / "Desktop" / p.name), "MP4 video (*.mp4)")
        if hedef and Path(hedef).resolve() != p.resolve():
            try:
                shutil.copy(p, hedef)
                self.e_bilgi.setText(f"Kaydedildi: {hedef}")
            except OSError as h:
                self.uyar(f"Kaydedilemedi: {h}")

    def kurguda_ac(self, p):
        self.kurgu_adi = p.stem
        self.git("kurgu")
        self.kurgu_ac(p.stem)

    def edit_sil(self, p, sor=True):
        if not sor or self.sor(f"'{p.stem}' kalıcı olarak silinsin mi?"):
            self.birak()
            self.g_bitmis_yer = None
            self.g_bitmis.birak()
            try:
                for dosya in (p, p.with_suffix(".txt"), kb.KOK / "editler" / f"{p.stem}.json", self.otokayit_yolu(p.stem)):
                    dosya.unlink(missing_ok=True)
            except OSError as h:
                self.uyar(f"Silinemedi: {h}")
            self.y_editler()

    def ucunu_gonder(self):
        videolar = [x["video"] for x in editler() if x["video"]][:3]
        if not videolar:
            return self.uyar("Gönderilecek video yok.")
        self.gonder(*videolar)

    def gonder(self, *videolar):
        a = kb.ayarlar()
        if not (a["discord_token"] and a["hedef_kanal"].isdigit()):
            return self.uyar("Discord ayarlı değil. Ayarlar > Discord'dan bot anahtarını ve hedef kanalı gir.")
        adlar = ", ".join(f"'{p.stem}'" for p in videolar)
        if not self.sor(f"{adlar} Discord kanalına gönderilsin mi?"):
            return
        self.e_bilgi.setText("Gönderiliyor…")
        def bitti(ok, h):
            yazi = "Discord'a gönderildi." if ok else "Gönderilemedi: bot anahtarını, kanal ID'sini ve dosya boyutunu kontrol et."
            self.e_bilgi.setText(yazi)
            self.bildir(yazi, "tamam" if ok else "hata")
            self.imza["editler"] = None  # kartlardaki "gonderildi" yazisi tazelensin
            if SAYFALAR[self.yigin.currentIndex()][0] == "editler":
                self.y_editler()
        self.isci(lambda: all([kb.discorda_gonder(a, p, "Edit hazır") for p in videolar]), bitti)

    # ---------- zeka ----------
    def kademe(self):
        secim = kb.ayarlar()["seviye"]
        if secim in yz.SEVIYELER:
            return yz.SEVIYELER[secim]
        if not hasattr(self, "_kademe"):
            vram = 0
            try:
                import subprocess
                r = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                                   capture_output=True, text=True, timeout=10, creationflags=kb.BAYRAK)
                vram = int(r.stdout.split()[0])
            except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
                pass
            self._kademe = yz.kademe(vram, yz.ram_gb()[0])
        return self._kademe

    HAZIR_KURALLAR = (("Aksiyon ağırlıklı", "Aksiyon ve clutch anlarını öne al; sakin anları kısa tut."),
                      ("Fail ağırlıklı", "Düşme, ölme ve başarısız anları öne al; komik ses efekti ekle."),
                      ("Sohbet atışmaları", "Sohbetin ve yayıncının tepki verdiği anları seç; konuşmayı kesme."),
                      ("Kısa ve hızlı", "Her parça kısa olsun, hızlı geçişler kullan, toplam süre 45 saniyeyi geçmesin."))

    def s_zeka(self):
        s, v = sayfa("Zeka", "")
        sira = QGridLayout()
        sira.setSpacing(8)
        self.z_kartlar, grup = {}, QButtonGroup(self)
        for n, (anahtar, ad, alt) in enumerate((("otomatik", "Otomatik", "Bilgisayarına göre seçer"), ("hafif", "Hafif", "Zayıf bilgisayarlar için"),
                                                ("dengeli", "Dengeli", "8 GB ekran kartı"), ("guclu", "Güçlü", "Yavaş ama daha isabetli"))):
            gb = f" · {yz.SEVIYELER[anahtar][2]} GB" if anahtar in yz.SEVIYELER else " · önerilen"
            d = dugme(f"{ad}\n{alt}{gb}", lambda a=anahtar: self.seviye_sec(a))
            d.setCheckable(True)
            d.setMinimumHeight(64)
            d.setStyleSheet("QPushButton{text-align:left;padding:10px 14px;border-radius:10px;font-weight:600}"
                            "QPushButton:checked{border:1.5px solid @accent;background:rgba(182,242,74,.08)}")
            grup.addButton(d)
            sira.addWidget(d, n // 2, n % 2)
            self.z_kartlar[anahtar] = d
        self.z_secim = etiket("", "soluk")
        self.z_durum = etiket("", "soluk")
        self.z_bar = QProgressBar()
        self.z_egitim = etiket("", "soluk")
        model = kart("Model", self.z_secim, sira, self.z_durum, self.z_bar,
                     satir(dugme("Eksik dosyaları indir", self.model_indir, "ana"), None,
                           dugme("Eğitilmiş modeli yükle", self.egitilmis_yukle, ipucu="egit.py'nin ürettiği model.gguf (bilgi.json yanında)"),
                           dugme("Kaldır", self.egitilmis_kaldir, ipucu="Eğitilmiş modeli sil, hazır modele dön")),
                     self.z_egitim)
        self.seviye_yaz()
        akis = QVBoxLayout()
        akis.setSpacing(8)
        for i, (ad, alt) in enumerate((("Dinle", "Konuşma yazıya dökülür (Whisper)."), ("Duy", "Gülme ve bağırma bulunur (YAMNet)."),
                                       ("İzle", "Kareler ve yüz tepkisi okunur."), ("Karar ver", "Klipler karşılaştırılıp sıralanır, editlere bölünür."),
                                       ("Kurgula", "Efekt, geçiş ve ses yerleştirilir."))):
            no = etiket(str(i + 1), "", False)
            no.setFixedSize(24, 24)
            no.setAlignment(Qt.AlignCenter)
            no.setStyleSheet("background:rgba(182,242,74,.14);color:@accent;border-radius:12px;font-weight:800")
            adi = etiket(ad, "", False)
            adi.setStyleSheet("font-weight:700")
            adi.setFixedWidth(80)
            ekle(akis, satir(no, adi, etiket(alt, "soluk", False), None, bosluk=10))
        sol = QVBoxLayout()
        sol.setSpacing(14)
        ekle(sol, model, kart("Modeller birlikte nasıl çalışıyor", akis), None)
        # sag: kurallar ve teslim
        self.z_kural = QPlainTextEdit(kb.ayarlar()["kurallar"] or KURAL_SABLONU)
        self.z_kural.setMinimumHeight(220)
        self.z_kural_zaman = QTimer(self, singleShot=True, interval=800)
        self.z_kural_zaman.timeout.connect(lambda: self.ayar_yaz(kurallar=self.z_kural.toPlainText().strip()))
        self.z_kural.textChanged.connect(self.z_kural_zaman.start)
        hazir = satir(bosluk=6)
        for ad, kural in self.HAZIR_KURALLAR:
            hazir.addWidget(dugme(f"+ {ad}", lambda _=False, k=kural: self.z_kural.appendPlainText(k), ad="cip"))
        hazir.addStretch(1)
        kurallar = kart("Yapay zekâya kurallar", etiket("Her edit için okunur; kendiliğinden kaydedilir.", "soluk"), self.z_kural,
                        etiket("Hazır kurallar", "soluk", False), hazir, satir(dugme("Zevkini anlat", lambda: self.git("kurgu")), None))
        self.z_oto = Anahtar()
        self.z_oto.setChecked(kb.ayarlar()["oto_gonder"])
        self.z_oto.toggled.connect(lambda x: self.ayar_yaz(oto_gonder=x))
        self.z_teslim = etiket("", "soluk")
        teslim = kart("Teslim · Discord", self.z_teslim, satir(etiket("Editleri otomatik gönder", "", False), None, self.z_oto),
                      satir(dugme("Bağlantıyı sına", self.sina), dugme("Ayarlar'da düzenle", lambda: (self.git("ayarlar"), self.sekmeler.setCurrentIndex(2))), None))
        sag = QVBoxLayout()
        sag.setSpacing(14)
        ekle(sag, kurallar, teslim, None)
        govde = QHBoxLayout()
        govde.setSpacing(14)
        govde.addLayout(sol, 1)
        govde.addLayout(sag, 1)
        v.addLayout(govde)
        v.addStretch(1)
        return s

    def egitilmis_yukle(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Eğitilmiş model", str(Path.home()), "Model (model.gguf *.gguf)")
        if not yol:
            return
        bilgi = Path(yol).with_name("bilgi.json")
        if not bilgi.exists():
            return self.uyar("Modelin yanında bilgi.json yok. egit.py'nin ürettiği egitilmis klasöründeki model.gguf'u seç.")
        hedef = kb.KOK / "yapay_zeka" / "egitilmis"
        try:
            json.loads(bilgi.read_text(encoding="utf-8"))["taban"]
            hedef.mkdir(parents=True, exist_ok=True)
            shutil.copy2(bilgi, hedef / "bilgi.json")
            shutil.copy2(yol, hedef / "model.gguf.yeni")
            (hedef / "model.gguf.yeni").replace(hedef / "model.gguf")
        except (OSError, ValueError, KeyError) as h:
            return self.uyar(f"Model yüklenemedi: {h}")
        self.y_zeka()
        self.bildir("Eğitilmiş model yüklendi; sonraki editte kullanılır.", "tamam")

    def egitilmis_kaldir(self):
        hedef = kb.KOK / "yapay_zeka" / "egitilmis"
        if hedef.exists() and self.sor("Eğitilmiş model silinsin mi? Hazır modele dönülür."):
            shutil.rmtree(hedef, ignore_errors=True)
            self.y_zeka()

    def y_zeka(self):
        a = kb.ayarlar()
        self.seviye_yaz()
        bilgi = kb.KOK / "yapay_zeka" / "egitilmis" / "bilgi.json"
        try:
            b = json.loads(bilgi.read_text(encoding="utf-8"))
            sonra, once = b.get("sonra") or {}, b.get("once") or {}
            self.z_egitim.setText(f"✓ Ragnar verisiyle eğitilmiş model ({b['taban'].split('-GGUF')[0]}, {b.get('ornek', '?')} örnek, {b.get('tarih', '')})"
                                  + (f" · sınav: tepki {once.get('tepki_mi_dogru')} → {sonra.get('tepki_mi_dogru')}, "
                                     f"patlama hatası {once.get('patlama_hatasi_sn')} → {sonra.get('patlama_hatasi_sn')} sn" if sonra else "")
                                  + ("" if a.get("egitilmis_model", True) else " · Ayarlar'da kapalı"))
        except (OSError, ValueError, KeyError):
            self.z_egitim.setText("Eğitilmiş model yok: hazır model kullanılıyor.")
        self.z_oto.blockSignals(True)
        self.z_oto.setChecked(a["oto_gonder"])
        self.z_oto.blockSignals(False)
        gonderilen = kb.gonderilenler()
        son = max(gonderilen.items(), key=lambda t: t[1]) if gonderilen else None
        self.z_teslim.setText(("Bot anahtarı kayıtlı" if a["discord_token"] else "Bot anahtarı girilmedi") + " · "
                              + (f"kanal {a['hedef_kanal']}" if a["hedef_kanal"].isdigit() else "kanal ID boş") + f" · sınır {a['boyut_mb']} MB"
                              + (f"\nSon gönderim: {son[0]}, {time.strftime('%d.%m %H:%M', time.localtime(son[1]))}" if son else ""))

    def seviye_yaz(self):
        secim = kb.ayarlar()["seviye"]
        self.z_kartlar.get(secim, self.z_kartlar["otomatik"]).setChecked(True)
        _, model, gb = self.kademe()[:3]
        self.z_secim.setText(f"{'Otomatik seçilen' if secim not in yz.SEVIYELER else 'Senin seçtiğin'} model: {model}, yaklaşık {gb} GB. "
                             "İnmemişse ilk editte ya da 'Eksik dosyaları indir' ile iner.")

    def seviye_sec(self, anahtar):
        k = yz.SEVIYELER.get(anahtar)
        buyuk = k and k[2] > yz.VARSAYILAN[2] and not (kb.KOK / "yapay_zeka" / k[1]).exists()
        if not buyuk or self.sor(f"Güçlü model yaklaşık {k[2]} GB indirir ve güçlü bir bilgisayar ister. Seçilsin mi?"):
            self.ayar_yaz(seviye=anahtar)
        self.seviye_yaz()

    def model_indir(self):
        if not getattr(self, "_iniyor", False):
            self._iniyor = True

            def bitti(ok, h):
                self._iniyor = False
                if not ok:
                    self.uyar("İndirme tamamlanamadı. İnternetini kontrol edip tekrar dene; kaldığı yerden sürer.")
            self.isci(kb.model_indir, bitti)

    # ---------- ayarlar ----------
    AYARLAR = (
        ("Genel", (("tema", "Tema (program yeniden açılınca görünür)"), ("saat", "Kaç saat geriye taransın"), ("en_uzun", "En uzun video (sn)"), ("klip_parca", "Bir klipten en çok (sn)"),
                   ("otomatik", "Yayın bitince kendiliğinden edit"), ("egitilmis_model", "Ragnar verisiyle eğitilmiş modeli kullan (varsa)"), ("animasyon", "Arayüz animasyonları (yavaş bilgisayarda kapat)"),
                   ("kurallar", "Yapay zekaya kurallar"))),
        ("Kanal ve marka", (("kanal_adi", "Kanal adı"), ("twitch", "Twitch kullanıcı adı"), ("kick", "Kick kullanıcı adı"),
                            ("kamera", "Kamera kutusu (x,y,en,boy)"), ("rozet_yeri", "Logo yeri"), ("hareketli_banner", "Video sonunda hareketli banner"))),
        ("Discord", (("discord_token", "Bot anahtarı (kendin yapıştır, kimseyle paylaşma)"), ("kaynak_kanal", "Klip kanalı ID"),
                     ("hedef_kanal", "Editlerin gideceği kanal ID"), ("oto_gonder", "Editleri otomatik gönder"), ("boyut_mb", "Dosya sınırı (MB)"))),
        ("Video çıktısı", (("kurgu_tarzi", "Otomatik kurgu tarzı (ragnar: Ragnar videolarından öğrenilen; karisik: eski 100 kalıp)"), ("bicim", "Biçim"), ("yazi_tipi", "Videodaki yazı tipi"), ("muzik", "Müzik"), ("muzik_ses", "Müzik düzeyi"), ("gecis", "Geçişler"),
                           ("gecis_sesi", "Geçiş sesi"), ("vurus_sesi", "Vuruş sesi"), ("fragman", "Başta kısa fragman"),
                           ("sohbet_goster", "Sohbet mesajlarını göster"))),
    )

    def s_ayarlar(self):
        s = QWidget()
        s.setObjectName("sayfa")
        v = QVBoxLayout(s)
        v.setContentsMargins(20, 16, 20, 16)
        sekmeler = self.sekmeler = Sekmeler(yan=True)
        self.ay = {}
        a = kb.ayarlar()
        for baslik, alanlar in self.AYARLAR:
            w = QWidget()
            f = QVBoxLayout(w)
            f.setContentsMargins(0, 0, 8, 0)
            f.setSpacing(8)
            for ad, yazi in alanlar:
                eski = kb.VARSAYILAN[ad]
                if ad == "tema":
                    g = QComboBox()
                    g.addItems(list(TEMALAR))
                    g.setCurrentText(TEMA)
                elif ad == "yazi_tipi":
                    g = QComboBox()
                    g.addItem("Varsayılan")
                    for baslik_, adlar in (("Başlık", ("Anton", "Bebas Neue", "Archivo Black")), ("Eğlenceli", ("Bangers", "Bungee")),
                                           ("El yazısı", ("Pacifico",)), ("Oyun", ("Press Start 2P", "VT323")),
                                           ("Korku ve glitch", ("Nosifer", "Rubik Glitch")), ("Sade", ("Poppins",))):
                        g.addItem(f"— {baslik_} —")
                        g.model().item(g.count() - 1).setEnabled(False)
                        g.addItems(adlar)
                    g.setCurrentText(a[ad] or "Varsayılan")
                elif ad in ("rozet_yeri", "bicim", "kurgu_tarzi"):
                    g = QComboBox()
                    g.addItems(list(kb.ROZET_YERLERI) if ad == "rozet_yeri" else ["ragnar", "karisik"] if ad == "kurgu_tarzi" else ["dikey", "yatay"])
                    g.setCurrentText(a[ad])
                elif isinstance(eski, bool):
                    g = Anahtar()
                    g.setChecked(a[ad])
                elif isinstance(eski, int):
                    g = QSpinBox()
                    g.setRange(1, 100000)
                    g.setValue(a[ad])
                elif ad == "kurallar":
                    g = QPlainTextEdit(a[ad])
                    g.setFixedHeight(160)
                else:
                    g = QLineEdit("" if ad == "discord_token" else a[ad])
                    if ad == "discord_token":
                        g.setEchoMode(QLineEdit.Password)
                self.ay[ad] = g
                cerceve = QFrame()
                cerceve.setObjectName("satir")
                h = QHBoxLayout(cerceve)
                h.setContentsMargins(16, 10, 16, 10)
                h.addWidget(etiket(yazi), 1)
                if not isinstance(g, Anahtar):
                    g.setFixedWidth(320)
                h.addWidget(g)
                if ad == "kamera":
                    h.addWidget(dugme("Kareden seç", self.kamera_sec))
                f.addWidget(cerceve)
            f.addStretch(1)
            sekmeler.addTab(self.kaydirmali(w), baslik)
        sekmeler.addTab(self.kaydirmali(self.s_efektler(a)), "Efektler")
        marka = QWidget()
        mv = QVBoxLayout(marka)
        for ad, yazi in (("logo", "Logo yükle"), ("yazi", "Yazı tasarımı yükle")):
            mv.addWidget(dugme(yazi, lambda ad=ad: self.marka_yukle(ad)))
        mv.addStretch(1)
        sekmeler.addTab(marka, "Logo")
        sekmeler.addTab(self.kaydirmali(self.s_guncelleme()), "Güncelleme")
        self.anahtar_yazisi()
        self.ay_zaman = QTimer(self, singleShot=True, interval=700)  # yazarken her harfte kaydetmesin
        self.ay_zaman.timeout.connect(lambda: self.ayar_formu_kaydet(oto=True))
        for ad, g in self.ay.items():
            if ad == "discord_token":  # yarim anahtar kaydedilmesin: kutudan cikinca
                g.editingFinished.connect(lambda: self.ay["discord_token"].text() and self.ayar_formu_kaydet(oto=True))
                continue
            sinyal = (g.toggled if isinstance(g, QCheckBox) else g.valueChanged if isinstance(g, QSpinBox)
                      else g.currentTextChanged if isinstance(g, QComboBox) else g.textChanged)
            sinyal.connect(lambda *_: self.ay_zaman.start())
        self.ay_durum = etiket("Değişiklikler kendiliğinden kaydedilir.", "soluk", False)
        self.ay_sablon = QComboBox()
        self.ay_sablon.setMinimumWidth(170)
        self.ay_sablon.setToolTip("Kanal şablonu: kanal, marka, video ve yapay zeka ayarlarını adıyla saklar")
        self.sablon_listesi()
        ekle(v, sekmeler, esneme=1)
        ekle(v, satir(self.ay_durum, None, etiket("Şablon", "soluk", False), self.ay_sablon,
                      dugme("Uygula", self.sablon_uygula), dugme("Şimdikini sakla", self.sablon_sakla), dugme("Sil", self.sablon_sil),
                      dugme("Discord bağlantısını sına", self.sina)))
        return s

    SABLON_DISI = ("discord_token", "sablonlar", "asistan_goruldu", "arayuz_v2", "tema", "oto_guncelle")

    def sablon_listesi(self):
        self.ay_sablon.clear()
        adlar = sorted(kb.ayarlar().get("sablonlar") or {})
        self.ay_sablon.addItems(adlar or ["(şablon yok)"])
        self.ay_sablon.setEnabled(bool(adlar))

    def sablon_sakla(self):
        ad, ok = QInputDialog.getText(self, "Şablonu sakla", "Şablon adı (örnek: Twitch kanalı, Kick ikinci kanal):")
        ad = ad.strip()[:40]
        if not (ok and ad):
            return
        a = kb.ayarlar()
        sablonlar = dict(a.get("sablonlar") or {})
        if ad in sablonlar and not self.sor(f"'{ad}' şablonunun üstüne yazılsın mı?"):
            return
        sablonlar[ad] = {k: v for k, v in a.items() if k not in self.SABLON_DISI}
        self.ayar_yaz(sablonlar=sablonlar)
        self.sablon_listesi()
        self.ay_sablon.setCurrentText(ad)
        self.bildir(f"'{ad}' şablonu saklandı.", "tamam")

    def sablon_uygula(self):
        ad = self.ay_sablon.currentText()
        sablon = (kb.ayarlar().get("sablonlar") or {}).get(ad)
        if not sablon or not self.sor(f"'{ad}' şablonu uygulansın mı? Şimdiki ayarların yerine geçer (Discord anahtarı ve tema değişmez)."):
            return
        self.ay_zaman.stop()
        self.ayar_yaz(**{k: v for k, v in sablon.items() if k in kb.VARSAYILAN and k not in self.SABLON_DISI})
        self.y_ayarlar()
        self.ay_zaman.stop()  # forma yazmak kaydi tetikledi; zaten kayitli
        self.bildir(f"'{ad}' şablonu uygulandı.", "tamam")

    def sablon_sil(self):
        ad = self.ay_sablon.currentText()
        sablonlar = dict(kb.ayarlar().get("sablonlar") or {})
        if ad in sablonlar and self.sor(f"'{ad}' şablonu silinsin mi?"):
            del sablonlar[ad]
            self.ayar_yaz(sablonlar=sablonlar)
            self.sablon_listesi()

    def s_efektler(self, a):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setSpacing(12)

        def cip(ad, yazi):
            g = self.ay[ad] = Cip(yazi)
            g.setChecked(a[ad])
            return g

        def grup(baslik, adlar):
            kutular = [cip(ad, yazi) for ad, yazi in adlar]
            say = etiket("", "soluk", False)
            guncelle_say = lambda *_: say.setText(f"{sum(k.isChecked() for k in kutular)} / {len(kutular)} açık")
            for k in kutular:
                k.toggled.connect(guncelle_say)
            guncelle_say()
            izgara = QWidget()
            gl = QGridLayout(izgara)
            gl.setContentsMargins(0, 0, 0, 0)
            for i, k in enumerate(kutular):
                gl.addWidget(k, i // 4, i % 4)
            for i in range(4):
                gl.setColumnStretch(i, 1)
            tumu = lambda x: [k.setChecked(x) for k in kutular]
            ekle(v, kart(baslik, satir(say, None, dugme("Hepsini aç", lambda: tumu(True)),
                                       dugme("Hepsini kapat", lambda: tumu(False))), izgara))

        ana = QWidget()
        h = satir(cip("efekt", "Efektler açık"), cip("kamera_zoom", "Yayıncıya yakınlaşma"), cip("yuz_tepkisi", "Yüz tepkisi"), None)
        h.setContentsMargins(0, 0, 0, 0)
        ana.setLayout(h)
        ekle(v, kart("Genel", ana, etiket("Mor ve ✓ işaretli olanlar açık. Değişiklik 'Kaydet' ile geçerli olur.", "soluk")))
        temel = [(k, TEMEL_EFEKTLER.get(k[3:], k[3:].capitalize())) for k in kb.VARSAYILAN
                 if k.startswith("fx_") and k[3:] not in kb.EFEKTLER]
        grup("Vuruş efektleri", temel)
        for baslik, liste in kb.KATALOG.items():
            grup(baslik, [("fx_" + e[0], e[1]) for e in liste])
        v.addStretch(1)
        return w

    def kaydirmali(self, w):
        k = QScrollArea()
        k.setWidgetResizable(True)
        w.setObjectName("sayfa")
        k.setWidget(w)
        return k

    def s_guncelleme(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 16, 0, 0)
        v.setSpacing(12)
        oto = Anahtar("Açılışta güncellemeleri kendiliğinden al")
        oto.setChecked(kb.ayarlar().get("oto_guncelle", True))
        oto.toggled.connect(lambda x: self.ayar_yaz(oto_guncelle=x))
        self.u_durum = etiket("Henüz denetlenmedi.", "bilgi")
        self.u_geri = dugme("Önceki sürüme dön", self.surum_geri, ipucu="Son güncellemeden önceki dosyaları geri yazar")
        self.u_geri.setEnabled(bool(guncelle.yedekler()))
        k = kart("KlipBot 2.0", etiket(f"Açık olan sürüm: {SURUM}", "soluk", False), oto,
                 satir(dugme("Güncellemeleri denetle", self.guncelleme_denetle, "ana"), dugme("Yenilikler", self.yenilikler_penceresi),
                       self.u_geri, None), self.u_durum)
        k.setMaximumWidth(640)
        ekle(v, k, None)
        return w

    def guncelleme_denetle(self, sessiz=False):
        self.u_durum.setText("Denetleniyor…")

        def bitti(yeni, hata):
            # acilista sessizce inmis surum de "bekliyor" sayilir: diskte yeni, calisan eski
            yeni = yeni or [a for a in guncelle.DOSYALAR
                            if (guncelle.HEDEF / a).is_file() and (guncelle.HEDEF / a).stat().st_mtime > BASLADI]
            if hata:
                self.u_durum.setText(f"Güncelleme alınamadı: {hata}")
            elif yeni and not sessiz and not kb.DURUM["aktif"] and not getattr(self, "_iniyor", False):
                self.u_durum.setText("Güncelleme indi, KlipBot yeniden açılıyor…")
                self.yeniden = True
                QTimer.singleShot(1200, self.close)
            elif yeni:
                self.u_durum.setText("Güncelleme indi. Programı kapatıp açınca geçerli olur.")
                self.bildir("Güncelleme indi.", "bilgi", self.yeniden_ac, "Yeniden aç")
            else:
                self.u_durum.setText("Yeni güncelleme yok.")
            if not sessiz and not yeni:
                self.uyar(self.u_durum.text())
        self.isci(guncelle.denetle, bitti)

    def surum_geri(self):
        if not self.sor("Son güncellemeden önceki sürüme dönülsün mü? Program yeniden açılır."):
            return
        try:
            yazilan = guncelle.geri_don()
        except (OSError, SyntaxError) as h:
            return self.uyar(f"Geri dönülemedi: {h}")
        if not yazilan:
            return self.uyar("Saklanmış önceki sürüm yok.")
        kb.kaydet({**kb.ayarlar(), "oto_guncelle": False})  # acilista yine yeni surum inmesin
        self.uyar("Önceki sürüm yazıldı. Açılışta kendiliğinden güncelleme kapatıldı; istersen Ayarlar > Güncelleme'den açarsın.")
        self.yeniden_ac()

    def yeniden_ac(self):
        if kb.DURUM["aktif"]:
            return self.uyar("Şu an bir iş sürüyor; bitince yeniden aç.")
        self.yeniden = True
        self.close()

    def anahtar_yazisi(self):
        self.ay["discord_token"].setPlaceholderText("✓ Kayıtlı (değiştirmek için yenisini yapıştır)" if kb.ayarlar()["discord_token"]
                                                    else "Henüz girilmedi (yapıştır, sonra Kaydet'e bas)")

    def y_ayarlar(self):
        self.anahtar_yazisi()
        a = kb.ayarlar()  # baska sayfalarin degistirdikleri forma yansisin
        for ad, g in self.ay.items():
            g.blockSignals(True)
            if isinstance(g, QCheckBox):
                g.setChecked(a[ad])
            elif isinstance(g, QSpinBox):
                g.setValue(a[ad])
            elif isinstance(g, QComboBox):
                g.setCurrentText(a[ad])
            else:
                (g.setPlainText if isinstance(g, QPlainTextEdit) else g.setText)("" if ad == "discord_token" else a[ad])
            g.blockSignals(False)
            if isinstance(g, Anahtar):
                g.update()

    def kamera_sec(self):
        klasor = kb.KOK / "editler" / "klipler"
        klipler = sorted(klasor.glob("*.mp4"), key=lambda p: p.stat().st_mtime) if klasor.exists() else []
        yol = str(klipler[-1]) if klipler else QFileDialog.getOpenFileName(self, "Bir yayın klibi seç", "", "Video (*.mp4 *.mkv *.mov *.webm)")[0]
        if not yol:
            return
        try:
            sure = kb.bilgi(Path(yol))[0]
            veri = kb.calistir(["ffmpeg", "-v", "error", "-ss", f"{sure / 2:.2f}", "-i", yol, "-frames:v", "1",
                                "-f", "image2pipe", "-c:v", "mjpeg", "-"])
        except (RuntimeError, OSError) as h:
            return self.uyar(f"Kare alınamadı: {h}")
        resim = QPixmap()
        resim.loadFromData(veri)
        pencere = KameraSec(resim, self)
        if pencere.exec() and pencere.deger:
            self.ay["kamera"].setText(pencere.deger)

    def ayar_yaz(self, **k):
        try:
            kb.kaydet({**kb.ayarlar(), **k})
        except OSError as h:
            self.uyar(f"Ayar kaydedilemedi: {h}")
        if "animasyon" in k:
            sys.modules["ui"].ANIM = bool(k["animasyon"])
        if "kurallar" in k:  # istegin gorundugu iki kutu da guncel kalsin, biri digerini ezmesin
            for kutu_ in (getattr(self, "g_kural", None), getattr(self, "ay", {}).get("kurallar"), getattr(self, "z_kural", None)):
                if kutu_ is not None and kutu_.toPlainText().strip() != k["kurallar"]:
                    kutu_.setPlainText(k["kurallar"])

    def ayar_formu_kaydet(self, sessiz=False, oto=False):
        yeni = {}
        for ad, g in self.ay.items():
            yeni[ad] = (g.isChecked() if isinstance(g, QCheckBox) else g.value() if isinstance(g, QSpinBox)
                        else g.currentText() if isinstance(g, QComboBox)
                        else g.toPlainText().strip() if isinstance(g, QPlainTextEdit) else g.text().strip())
        hatalar = []
        anahtar = yeni.pop("discord_token")
        if anahtar and anahtar.count(".") != 2:
            hatalar.append("Bot anahtarı kaydedilmedi: yapıştırdığın değer bir bot anahtarına benzemiyor.")
        elif anahtar:
            yeni["discord_token"] = anahtar
        for ad in ("twitch", "kick"):
            if not yeni[ad].replace("_", "").replace("-", "").isalnum():
                hatalar.append(f"{ad} kullanıcı adı geçersiz.")
                del yeni[ad]
        if yeni["kamera"]:
            try:
                if len([float(x) for x in yeni["kamera"].split(",")]) != 4:
                    raise ValueError
            except ValueError:
                hatalar.append("Kamera kutusu 4 sayı olmalı (örnek: 0.75,0.57,0.22,0.29).")
                del yeni["kamera"]
        tema_degisti = yeni.get("tema", TEMA) != kb.ayarlar().get("tema", TEMA)
        self.ayar_yaz(**yeni)
        if oto:  # kendiliginden kayit: pencere acmadan alttaki yaziya
            self.ay_durum.setText("⚠ " + " ".join(hatalar) if hatalar else f"✓ Kaydedildi · {time.strftime('%H:%M:%S')}")
            self.ay_durum.setStyleSheet("color:#ffb86b" if hatalar else "")
            if anahtar and not hatalar:
                self.ay["discord_token"].clear()
                self.anahtar_yazisi()
            if tema_degisti:
                self.bildir("Yeni tema program yeniden açılınca görünür.", "bilgi", self.yeniden_ac, "Yeniden aç")
            return
        if yeni.get("tema", TEMA) != TEMA and not sessiz and not kb.DURUM["aktif"] and not getattr(self, "_iniyor", False):
            self.yeniden = True  # renkler acilista uygulanir
            return self.close()
        self.ay["discord_token"].clear()
        self.anahtar_yazisi()
        if not sessiz or hatalar:
            self.uyar("\n".join(hatalar) or "Ayarlar kaydedildi.")

    def sina(self):
        self.ayar_formu_kaydet(sessiz=True)

        def is_():
            a = kb.ayarlar()
            if not a["discord_token"]:
                return "Bot anahtarı kayıtlı değil."
            if kb.discord(a, "/users/@me").status_code != 200:
                return "Discord bot anahtarını kabul etmedi."
            sonuc = ["Bot anahtarı doğru"]
            for ad, yazi in (("kaynak_kanal", "klip kanalı"), ("hedef_kanal", "hedef kanal")):
                if a[ad].isdigit():
                    ok = kb.discord(a, f"/channels/{a[ad]}/messages?limit=1").status_code == 200
                    sonuc.append(f"{yazi} {'okunuyor' if ok else 'OKUNAMIYOR'}")
                else:
                    sonuc.append(f"{yazi} boş")
            return " · ".join(sonuc)
        self.isci(is_, lambda s, h: self.uyar(s or f"Discord'a ulaşılamadı: {h}"))

    def marka_yukle(self, ad):
        yol, _ = QFileDialog.getOpenFileName(self, "Resim seç", "", "Resim (*.png *.jpg *.jpeg *.webp)")
        if not yol:
            return
        try:
            from PIL import Image
            g = Image.open(yol)
            if max(g.size) > 6000:
                raise ValueError("Resim çok büyük")
            kb.marka_klasoru().mkdir(exist_ok=True)
            g.convert("RGBA").save(kb.marka_klasoru() / f"{ad}.png")
            self.uyar("Yüklendi; sonraki videolarda görünecek.")
        except Exception as h:
            self.uyar(f"Resim açılamadı: {h}")

    # ---------- gecmis ----------
    def s_gecmis(self):
        s, v = sayfa("Geçmiş", "")
        self.h_kartlar = [self.sayac_karti(*x) for x in (("İncelenen klip", MOR, "gecmis"), ("Edite giren", MINT, "editler"),
                                                        ("Ortalama puan", MAVI, "zeka"), ("Oyun", SARI, "kaynak"))]
        self.h_suz = QComboBox()
        for yazi, veri in (("Tüm klipler", ""), ("Edite girenler", "evet"), ("Elenenler", "hayir")):
            self.h_suz.addItem(yazi, veri)
        self.h_suz.activated.connect(lambda _: self.y_gecmis())
        self.h_ara = QLineEdit()
        self.h_ara.setPlaceholderText("🔍  Klip, oyun ya da gerekçe ara")
        self.h_ara.setClearButtonEnabled(True)
        self.h_ara.setFixedWidth(260)
        self.h_ara.textChanged.connect(lambda _: self.y_gecmis())
        self.h_tablo = QTableWidget(0, 6)
        self.h_tablo.setHorizontalHeaderLabels(["Klip", "Oyun", "Tür", "Puan", "Seçildi", "Gerekçe"])
        self.h_tablo.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.h_tablo.setColumnWidth(0, 240)
        self.h_tablo.setColumnWidth(1, 150)
        self.h_tablo.setColumnWidth(3, 60)
        self.h_tablo.setColumnWidth(4, 70)
        self.h_tablo.verticalHeader().hide()
        self.h_tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.h_tablo.setSortingEnabled(True)
        self.h_tablo.setMinimumHeight(460)
        self.h_bos = BosDurum("Geçmiş boş", "Bir edit hazırlandığında yapay zekanın incelediği her klip, puanı ve neden seçtiği ya da elediği burada listelenir.",
                              "Otomatik başlat", self.otomatik_edit, "gecmis")
        self.h_say = etiket("", "soluk", False)
        tablo = kart("", satir(etiket("Son çalıştırma", "altbaslik", False), self.h_say, None, self.h_ara, self.h_suz,
                               dugme("Günlük dosyasını aç", self.gunluk_ac), dugme("Sorunlar", self.sorunlar_penceresi), bosluk=8), self.h_tablo)
        self.h_icerik = tablo
        ekle(v, satir(*self.h_kartlar, bosluk=10), self.h_bos, tablo, None)
        return s

    def y_gecmis(self):
        tum = self.klip_raporu()
        self.h_bos.setVisible(not tum)
        self.h_icerik.setVisible(bool(tum))
        puanlar = [k["puan"] for k in tum if isinstance(k.get("puan"), (int, float))]
        for k, (sayi, alt) in zip(self.h_kartlar, ((len(tum), "son çalıştırma"), (sum(1 for k in tum if k.get("secildi")), "klip"),
                                                  (f"{sum(puanlar) / len(puanlar):.1f}".replace(".", ",") if puanlar else "–", "10 üzerinden"),
                                                  (len({k.get("oyun") for k in tum if k.get("oyun")}), "farklı oyun"))):
            k.sayi.setText(str(sayi))
            k.alt.setText(alt)
        aranan, suz = self.h_ara.text().strip().casefold(), self.h_suz.currentData()
        r = [k for k in tum if (not suz or bool(k.get("secildi")) == (suz == "evet"))
             and aranan in " ".join(str(k.get(x) or "") for x in ("baslik", "oyun", "tur", "neden")).casefold()]
        self.h_say.setText(f"{len(r)} / {len(tum)}" if len(r) != len(tum) else f"{len(tum)} klip")
        self.h_tablo.setSortingEnabled(False)
        self.h_tablo.setRowCount(len(r))
        for i, k in enumerate(r):
            for j, t in enumerate((k.get("baslik"), k.get("oyun"), k.get("tur"), k.get("puan"),
                                   "✓" if k.get("secildi") else "", k.get("neden"))):
                o = QTableWidgetItem()
                o.setData(Qt.DisplayRole, t if isinstance(t, (int, float)) else "" if t is None else str(t))
                o.setToolTip("" if t is None else str(t))
                self.h_tablo.setItem(i, j, o)
        self.h_tablo.setSortingEnabled(True)

    # ---------- kurulum ----------
    def s_kurulum(self):
        s, v = sayfa("Kütüphane", "")
        self.q_kartlar = [self.sayac_karti(*x) for x in (("Toplam", MOR, "kurulum"), ("Ses dosyası", MINT, "kurgu"),
                                                        ("Animasyon ve katman", MAVI, "editler"), ("Yapay zeka", SARI, "zeka"))]
        self.q_liste = QListWidget()
        self.q_liste.setFixedHeight(92)
        bilesen = kart("Temel bileşenler", self.q_liste, etiket("Konuşma tanıma modeli ilk editte kendiliğinden iner.", "soluk"),
                       satir(dugme("Eksikleri indir", self.model_indir, "ana"), dugme("Kurulum asistanını aç", self.asistan), None))
        paketler = kart("Hazır paketler", self.k_paketler())
        klasor = kart("Bağlı klasörler",
                      etiket("Kopyalanmaz, yerinden okunur. Kurgu > Ses aramasında çıkar ve yapay zekâ da seçer.", "soluk"),
                      etiket("Türkçe meme sesleri telifli olabildiği için programla gelmez; kendi klasörünü bir kerede ekleyebilirsin.", "soluk"),
                      satir(dugme("+ Meme sesi klasörü", self.meme_klasoru), dugme("+ Ses klasörü", self.ses_klasoru),
                            dugme("Kaldır", self.ses_klasoru_sil, ipucu="Ses klasörü bağlantısını kaldır"), None, bosluk=6), None)
        giris = kart("Giriş ve çıkış videosu",
                     etiket("Seçtiğin video her editin başına ya da sonuna eklenir. Çıkış videosu hazır kapanış kartının yerine geçer.", "soluk"),
                     satir(dugme("Giriş videosu seç", lambda: self.marka_video("intro")), dugme("Çıkış videosu seç", lambda: self.marka_video("outro")),
                           dugme("Kaldır", self.marka_video_sil, ipucu="Giriş ve çıkış videolarını kaldır"), None, bosluk=6), None)
        ekle(v, satir(*self.q_kartlar, bosluk=10), satir(bilesen, klasor, giris, bosluk=14), paketler, None)
        return s

    # (klasor, ad, kaynak, lisans, dosya deseni)
    PAKET_SATIRLARI = (("efektler/paket", "Ses efektleri", "sat0oshi/free-sound-effects", "CC0", "*.mp3"),
                       ("efektler/paket_katman", "Geçiş ve ışık katmanları", "aiboom light leaks", "CC0", "*.mp4"),
                       ("efektler/paket_patlama", "Patlama ve duman", "OpenGameArt", "CC0", "*.mov"),
                       ("efektler/paket_animasyon", "Animasyonlar", "OpenGameArt", "CC0", "*.mov"),
                       ("efektler/genis", "Büyük ses kütüphanesi (2 GB)", "Robj1925/free-sfx-library", "CC0", "*.*"),
                       ("efektler/sonniss", "Sonniss 2026 sesleri (7,5 GB)", "sonniss.com", "Telifsiz", "*.*"),
                       ("efektler/paket_renk", "Renk paletleri", "ANVEAI/motion-pack", "CC0", "*.cube"),
                       ("efektler/yazi", "Yazı tipleri", "Google Fonts", "OFL", "*.ttf"))

    def k_paketler(self):
        k = QFrame()
        k.setObjectName("kart")
        g = QGridLayout(k)
        g.setHorizontalSpacing(14)
        kapali = kb.ayarlar()["paket_kapali"].split(",")
        self.k_secim, self.k_durum = {}, {}
        for n, (klasor, ad, kaynak, lisans, _) in enumerate(self.PAKET_SATIRLARI):
            c = self.k_secim[klasor] = dugme("", ad="cip")
            c.setCheckable(True)
            c.setChecked(klasor not in kapali)
            c.setText("✓ Seçili" if c.isChecked() else "Seç")
            c.setAccessibleName(ad)
            c.toggled.connect(lambda a, c=c: (c.setText("✓ Seçili" if a else "Seç"), self.paket_secimi()))
            self.k_durum[klasor] = etiket("", "soluk", False)
            for i, w in enumerate((c, etiket(ad, "altbaslik", False), etiket(kaynak, "soluk", False), etiket(lisans, "", False), self.k_durum[klasor])):
                g.addWidget(w, n, i)
        g.setColumnStretch(2, 1)
        self.k_bar = QProgressBar()
        self.k_bar.setRange(0, len(self.PAKET_SATIRLARI))
        self.k_tusu = dugme("Seçilenleri indir", self.paketleri_indir, "ana")
        g.addWidget(self.k_tusu, len(self.PAKET_SATIRLARI), 0, 1, 2)
        g.addWidget(self.k_bar, len(self.PAKET_SATIRLARI), 2, 1, 3)
        return k

    def paket_secimi(self):
        self.ayar_yaz(paket_kapali=",".join(k for k, c in self.k_secim.items() if not c.isChecked()))
        self.paket_durumu()

    def paket_durumu(self):
        """Her paketin inen dosya sayisi ve boyutu; alt cubukta secili paketlerden kaci hazir."""
        hazir, toplam = 0, [0.0, 0, 0]
        for klasor, *_, desen in self.PAKET_SATIRLARI:
            dosyalar = [f for f in (kb.KOK / klasor).rglob(desen) if f.is_file()]
            boyut = sum(f.stat().st_size for f in dosyalar) / 1e6
            secili = self.k_secim[klasor].isChecked()
            self.k_durum[klasor].setText(f"{len(dosyalar)} dosya · {boyut:.0f} MB" if dosyalar else "henüz inmedi" if secili else "indirilmeyecek")
            hazir += bool(dosyalar)
            toplam[0] += boyut
            ses = [f for f in dosyalar if f.suffix.lower() in (".mp3", ".wav", ".ogg", ".flac")]
            toplam[1] += len(ses)
            toplam[2] += sum(1 for f in dosyalar if f.suffix.lower() in (".mov", ".mp4", ".webm", ".gif"))
        self.k_bar.setValue(hazir)
        if hasattr(self, "q_kartlar"):
            for k, (sayi, alt) in zip(self.q_kartlar[:3], ((f"{toplam[0] / 1000:.1f} GB".replace(".", ",") if toplam[0] >= 1000 else f"{toplam[0]:.0f} MB",
                                                            f"{hazir} / {len(self.PAKET_SATIRLARI)} paket indi"),
                                                           (f"{toplam[1]:,}".replace(",", "."), "efekt, geçiş, tepki"), (toplam[2], "patlama, ışık, animasyon"))):
                k.sayi.setText(str(sayi))
                k.alt.setText(alt)

    def paketleri_indir(self):
        self.k_tusu.setEnabled(False)

        def bitti(_, hata):
            self.k_tusu.setEnabled(True)
            self.paket_durumu()
            if hata:
                self.uyar("Paketler inemedi: " + hata)
        self.isci(kb.paket_indir, bitti)

    def y_kurulum(self):
        self.paket_durumu()
        yapay = kb.KOK / "yapay_zeka"
        self.q_liste.clear()
        for ad, var in (("FFmpeg (video işleme)", bool(shutil.which("ffmpeg"))),
                        ("Yapay zeka çalıştırıcısı", any(yapay.rglob("llama-server.exe"))),
                        ("Karar veren model", (yapay / self.kademe()[1]).exists())):
            self.q_liste.addItem(f"{'✓ hazır' if var else '… eksik'}   {ad}")
        var = sum(1 for i in range(self.q_liste.count()) if self.q_liste.item(i).text().startswith("✓"))
        self.q_kartlar[3].sayi.setText(f"{var} / 3")
        self.q_kartlar[3].alt.setText("bileşen hazır")

    def asistan(self):
        d = QDialog(self)
        d.setWindowTitle("KlipBot Kurulum")
        d.resize(940, 560)
        adimlar = [
            ("KlipBot'a hoş geldin", "KlipBot yayınlarını ve kliplerini izler, en iyi anları seçer, dikey kısa videolar hazırlar."),
            ("Nasıl çalışır", "1. Topla: Twitch ve Kick klipleri, geçmiş yayınlar, elle linkler.\n2. Anla: sesi dinler, kareleri ve sohbeti inceler.\n"
                              "3. Kurgula: klip sayısına göre 1-3 farklı edit hazırlar.\n4. Teslim: Discord'a gönderir ya da masaüstündeki KlipBot klasörüne koyar."),
            ("Kanallar", "Twitch ve Kick kullanıcı adların."),
            ("İndirme", "Yapay zeka dosyaları büyüktür (birkaç GB). Arka planda iner; pencereyi kapatma."),
            ("Yapay zeka", "Bilgisayarına uygun model boyutunu seç. Emin değilsen 'Otomatik' kalsın."),
            ("Discord (isteğe bağlı)", "Editleri Discord'a göndermek istersen bot anahtarını ve kanal ID'sini gir. Sonra Ayarlar > Discord'dan da değiştirebilirsin."),
            ("Hazır", "Panel'den 'Otomatik başlat' ile ilk editini hazırlayabilirsin."),
        ]
        yigin = QStackedWidget()
        a = kb.ayarlar()
        tw, kk = QLineEdit(a["twitch"]), QLineEdit(a["kick"])
        anahtar, hedef = QLineEdit(), QLineEdit(a["hedef_kanal"])
        anahtar.setEchoMode(QLineEdit.Password)
        anahtar.setPlaceholderText("✓ Kayıtlı" if a["discord_token"] else "Boş bırakabilirsin")
        seviye = QComboBox()
        for kod_, yazi_ in (("otomatik", "Otomatik (bilgisayarına göre)"), ("hafif", "Hafif (az bellek)"), ("dengeli", "Dengeli"), ("guclu", "Güçlü (iyi ekran kartı)")):
            seviye.addItem(yazi_, kod_)
        seviye.setCurrentIndex(max(0, seviye.findData(a["seviye"])))
        for i, (baslik, metin) in enumerate(adimlar):
            w = QWidget()
            v = QVBoxLayout(w)
            lg = QLabel()
            lg.setPixmap(logo(96 if i == 0 else 48))
            ekle(v, lg, etiket(baslik, "baslik"), etiket(metin, "soluk"))
            if baslik == "Kanallar":
                f = QFormLayout()
                f.addRow("Twitch", tw)
                f.addRow("Kick", kk)
                v.addLayout(f)
            if baslik == "Yapay zeka":
                v.addWidget(seviye)
            if baslik.startswith("Discord"):
                f = QFormLayout()
                f.addRow("Bot anahtarı", anahtar)
                f.addRow("Kanal ID", hedef)
                v.addLayout(f)
            if baslik == "İndirme":
                ekle(v, dugme("İndirmeyi başlat", self.model_indir, "ana"), self.z_kopya())
            v.addStretch(1)
            yigin.addWidget(w)
        say = etiket("", "soluk", False)

        adim_yazilari = []
        yan_ = QVBoxLayout()
        yan_.setSpacing(4)
        ekle(yan_, etiket("KlipBot Kurulum", "altbaslik"))
        for i, (baslik, _) in enumerate(adimlar):
            e = etiket(f"{i + 1}   {baslik}", "", False)
            yan_.addWidget(e)
            adim_yazilari.append(e)
        yan_.addStretch(1)

        def git(yon):
            i = yigin.currentIndex() + yon
            if i >= yigin.count():
                if not all(x.text().strip().replace("_", "").replace("-", "").isalnum() for x in (tw, kk) if x.text().strip()):
                    return self.uyar("Kanal adları yalnız harf, rakam, _ ve - içerebilir.")
                if anahtar.text().strip() and anahtar.text().strip().count(".") != 2:
                    return self.uyar("Bot anahtarı bir Discord bot anahtarına benzemiyor. Boş bırakıp sonra da girebilirsin.")
                if hedef.text().strip() and not hedef.text().strip().isdigit():
                    return self.uyar("Kanal ID yalnız rakamlardan oluşur.")
                ek = {"discord_token": anahtar.text().strip()} if anahtar.text().strip() else {}
                ek.update({ad: x.text().strip() for ad, x in (("twitch", tw), ("kick", kk)) if x.text().strip()})  # bos birakilan eskisi kalir
                self.ayar_yaz(hedef_kanal=hedef.text().strip(),
                              seviye=seviye.currentData(), asistan_goruldu=True, **ek)
                if "ay" in self.__dict__:
                    self.y_ayarlar()
                return d.accept()
            yigin.setCurrentIndex(max(0, i))
            for n, e in enumerate(adim_yazilari):
                e.setStyleSheet("padding:9px 12px;border-radius:9px;font-weight:700;"
                                + ("background:#2c2556;color:#ffffff" if n == yigin.currentIndex() else "color:#c3c9e6"))
            say.setText(f"{yigin.currentIndex() + 1} / {yigin.count()}")
            ileri.setText("Bitir" if yigin.currentIndex() == yigin.count() - 1 else "İleri →")
        ileri = dugme("İleri →", lambda: git(1), "ana")
        dis = QHBoxLayout(d)
        dis.setContentsMargins(20, 20, 24, 20)
        dis.setSpacing(24)
        dis.addLayout(yan_)
        v = QVBoxLayout()
        dis.addLayout(v, 1)
        v.addWidget(yigin, 1)
        ekle(v, satir(dugme("Geri", lambda: git(-1)), say, None, ileri))
        git(0)
        self._asistan = d
        d.open()

    def z_kopya(self):
        """Asistandaki indirme durumu (ana zamanlayici gunceller)."""
        self.w_indirme = etiket("", "bilgi")
        return self.w_indirme

    # ---------- zamanlayici ----------
    def tik(self):
        self.isci.dagit()
        d = kb.DURUM
        aktif = d["aktif"]
        if not aktif:
            durum, renk = "●  Boşta", "#3ddc97"
        elif d.get("duraklat"):
            durum, renk = "●  Duraklatıldı", "#ff8a5c"
        else:
            durum, renk = f"●  Çalışıyor: {kb.ADIMLAR[d['adim']][0]}", "#ffcf4d"
        self.hat_boya(d["adim"], aktif)
        if durum != self.asama.text():
            self.asama.setText(durum)
            self.asama.setStyleSheet(f"color:{renk};font-weight:700")
            self.asama.setToolTip("Programın şu an ne yaptığını gösterir; tıklanacak bir düğme değildir.")
        self.detay.setText(d["detay"] if aktif else d.get("sonuc") or d.get("model", ""))
        self.ilerleme.setValue(d["yuzde"])
        for w in (self.ilerleme, self.dur_tusu, self.iptal_tusu):
            w.setVisible(aktif)
        self.akis_boya()
        self.dur_tusu.setText("Devam et" if d.get("duraklat") else "Duraklat")
        model = d.get("model") or "Yapay zeka dosyaları için indirme yok."
        self.z_durum.setText(model)
        self.z_bar.setValue(d.get("model_yuzde", 0))
        self.z_bar.setVisible(bool(d.get("model")))
        try:
            self.w_indirme.setText(model)
        except (AttributeError, RuntimeError):
            pass
        self.kaynak_tik()
        self.analiz_tik()
        self.kurgu_tik()
        self.kuyruk_tik()
        if SAYFALAR[self.yigin.currentIndex()][0] == "panel":
            self.panel_tik()
        if not self.k_tusu.isEnabled():
            self.paket_durumu()
        sonuc = d.get("sonuc") or ""
        if sonuc and sonuc != self.imza.get("sonuc") and self.imza.get("sonuc") is not None:
            tur = "hata" if re.search(r"hata|iptal|başarısız|bulunamadı|yok", sonuc, re.I) else "tamam"
            self.bildir(sonuc, tur, (lambda: self.git("editler")) if tur == "tamam" else self.sorunlar_penceresi,
                        "Editler" if tur == "tamam" else "Sorunlar")
        self.imza["sonuc"] = sonuc
        if self.imza.get("sorun_zaman", 0) < time.time() - 5:  # gunluk 5 sn'de bir okunur
            self.imza["sorun_zaman"] = time.time()
            yeni = len(self.sorunlar()) - self.imza.setdefault("sorun_gorulen", len(self.sorunlar()))
            self.sorun_tusu.setText(f"⚠ {yeni} sorun")
            self.sorun_tusu.setVisible(yeni > 0)
        if self.imza.get("aktif") and not aktif:  # is bitti: acik sayfa tazelensin
            if d.get("son_edit") and not self.g_gecmis:  # yeni edit Kurgu'da acilir; kaydedilmemis is ezilmez
                self.kurgu_ac(d["son_edit"])
            else:
                self.bitmis_yukle()
            yenile = getattr(self, "y_" + SAYFALAR[self.yigin.currentIndex()][0], None)
            if yenile:
                yenile()
        self.imza["aktif"] = aktif

    def resizeEvent(self, olay):
        if olay is not None:
            super().resizeEvent(olay)
        self.menu_olcekle()
        self.e_dizilim()
        self.bildirim_diz()
        kisa = self.height() < 900
        if hasattr(self, "g_zaman"):
            self.g_zaman.boyla(kisa)
            self.g_kaydirma.setFixedHeight(self.g_zaman.height() + 14)
        for w in getattr(self, "g_paneller", ()):  # zaman cizgisi ekranda kalsin
            w.setFixedHeight(max(250, self.height() - (30 if getattr(self, "g_tam", False) else 330 if kisa else 420)))

    def menu_olcekle(self):
        dar = self.width() < 1400
        for w in getattr(self, "gostergeler", ()):
            w.gizli = dar
            w.koy(w.deger)
        for e in getattr(self, "adimlar", ()):  # dar pencerede yalniz su anki adim yazisi kalsin
            e.setText(f"●  {e.toolTip()}" if not dar or e.property("durum") == "simdi" else "●")
        if dar != self.imza.get("dar") and hasattr(self, "g_sol_kart"):  # %150 olcekli 1080p gibi dar ekranlar: yan tasma olmasin
            self.imza["dar"] = dar
            self.g_sol_kart.setVisible(not dar)  # Ctrl+[ ile geri acilir
            self.g_saat.setVisible(not dar)
            self.g_edit.setMinimumWidth(110 if dar else 150)
            for w in getattr(self, "klasor_kutulari", ()):
                w.setVisible(not dar)

    def closeEvent(self, olay):
        if kb.DURUM["aktif"] and not self.sor("Bir iş sürüyor. Yine de kapatılsın mı?"):
            return olay.ignore()
        self.otokayit_yaz()  # kapanirken kaydedilmemis kurgu diske
        kb.DURUM["iptal"] = True
        olay.accept()


def yeniden_baslat(kilit):
    """Tek kopya kilidini birakip programi yeniden acar."""
    if kilit:
        import ctypes
        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(kilit))
    subprocess.Popen([sys.executable, str(Path(__file__).resolve())])


def main():
    if sys.stdout is None:  # pythonw: kutuphanelerin yazdiklari patlamasin
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    uygulama = QApplication(sys.argv)
    uygulama.setStyle("Fusion")
    uygulama.setStyleSheet(STIL)
    for efekt in (Qt.UI_AnimateMenu, Qt.UI_FadeMenu, Qt.UI_AnimateCombo, Qt.UI_AnimateTooltip, Qt.UI_FadeTooltip):
        uygulama.setEffectEnabled(efekt, sys.modules["ui"].ANIM)  # menuler ve acilir listeler kayarak acilir
    kilit = None
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("KlipBot.Studyo")  # gorev cubugu ikonu
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = ctypes.c_void_p
        kilit = k32.CreateMutexW(None, False, "KlipBotTekKopya")
        if ctypes.get_last_error() == 183:
            QMessageBox.information(None, "KlipBot", "KlipBot zaten açık.")
            return
    shutil.rmtree(kb.KOK / "efektler" / "gecici", ignore_errors=True)
    p = Pencere()
    p.showMaximized()
    threading.Thread(target=otomatik_dongu, daemon=True).start()
    if kb.ayarlar().get("oto_guncelle", True):
        p.guncelleme_denetle(sessiz=True)
    threading.Thread(target=lambda: kb.hareketli_banner(kb.ayarlar()), daemon=True).start()
    if os.name == "nt":  # eksik dosyalar (ffmpeg, yapay zeka) acilir acilmaz inmeye baslar
        p.model_indir()
    if not kb.ayarlar().get("asistan_goruldu"):
        p.asistan()
    kod = uygulama.exec()
    if getattr(p, "yeniden", False):
        yeniden_baslat(kilit)
    sys.exit(kod)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        kb.log(traceback.format_exc())
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, traceback.format_exc()[-900:], "KlipBot açılamadı", 0x10)
        raise
