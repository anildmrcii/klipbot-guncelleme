"""KlipBot: yerel Windows penceresi (Qt). Motor klipbot.py'de."""
import json, os, shutil, subprocess, sys, threading, time, traceback
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize, Signal, QAbstractNativeEventFilter, QRectF, QUrl, QEvent, QRect, QPropertyAnimation
from PySide6.QtGui import QShortcut, QKeySequence, QAction, QIcon, QPixmap, QPainter, QPainterPath, QColor, QPen
from PySide6.QtWidgets import *

import klipbot as kb
import yz
import guncelle
from ui import *

KILIT = threading.Lock()
BASLADI = time.time()
# calisan kodun tarihi: guncelleme inse de yeniden acilana kadar degismez
SURUM = time.strftime("%d.%m.%Y %H:%M", time.localtime(Path(__file__).stat().st_mtime))
SAYFALAR = [("panel", "Panel"), ("kaynak", "Kaynak"), ("analiz", "Analiz"), ("kurgu", "Kurgu"),
            ("editler", "Editler"), ("zeka", "Zeka"), ("ayarlar", "Ayarlar"), ("gecmis", "Geçmiş"), ("kurulum", "Kurulum")]
ALT = {"panel": "Genel durum ve gece modu", "kaynak": "Yayın ve klip seçimi", "analiz": "Yapay zekanın o an ne yaptığı",
       "kurgu": "Efekt, yazı ve zaman çizelgesi", "editler": "Hazır videolar ve teslim", "zeka": "Modeller ve performans",
       "ayarlar": "Discord, teslim, görünüm", "gecmis": "Son işlenen klipler ve puanları", "kurulum": "Gerekli parçalar"}
ADIM_KISA = ["Ara", "İndir", "Ses çöz", "Konuşma", "Görüntü", "Kurgu", "Birleştir", "Teslim"]
KURAL_SABLONU = """Klip seçimi: gülme, bağırma, şaşırma, ani ölüm, son saniye kurtuluş ve yayıncının sohbetle atışması öncelikli. Sessiz yürüme, menü, envanter ve bekleme anlarına düşük puan ver.
Kesim: olayın hemen öncesinden başla (2-3 sn hazırlık), tepki bitince kes. Cümleyi ortasından bölme.
Sıra: en güçlü an ilk 3 saniyede; en komik an sona. Aynı tür iki klibi arka arkaya koyma.
Tekrar: her edit farklı klipler ve farklı sıra kullansın.
Yayıncı: yüzü kadrajda tam görünsün. Yakınlaşmayı yalnız bağırma, gülme ve şaşırmada yap; her klipte yapma.
Efekt: klip başına en fazla bir vurgu efekti; sakin anda efekt koyma.
Geçiş: çoğunlukla düz kesme; konu değişince kısa geçiş ve hafif geçiş sesi.
Ses: konuşma her zaman müzik ve efekt sesinden önde olsun.
Yazı: duyulanı tahmin edip yazıya dökme; emin olmadığın cümleyi yazma."""

REHBER = {
    "panel": "Genel durum: işlenen klipler ve hazır editler.\nBaşlamak için Kaynak sayfasına geç.",
    "kaynak": "Kanalını tara, klipleri seç ve edit hazırlat.\nHer edit farklı klipler kullanır.",
    "analiz": "Yapay zeka klipleri dinler, izler ve puanlar.\nBurada hangi adımda olduğunu görürsün.",
    "kurgu": "1. Üstten edit seç.\n2. Zaman çizgisinde parçayı seç.\n3. Soldan efekt, geçiş, ses, filtre uygula.\n4. Sağdan yazıyı ve zamanını düzelt.\n5. Videoyu oluştur.\n\nKısayollar: Space oynat · S böl · Delete sil · Ctrl+Z geri al",
    "editler": "Hazır videolar. İzle, Discord'a gönder ya da sil.",
    "zeka": "Bilgisayarına uygun yapay zeka modelini seç.",
    "ayarlar": "Kanal, Discord, video biçimi, yazı tipi ve tema.\nYayıncı kamerası için: Kanal ve marka > Kareden seç.\nDeğişiklikler Kaydet ile geçerli olur.",
    "gecmis": "Daha önce yapılan işler.",
    "kurulum": "Eksik dosyaları buradan indir.",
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
                    oyunlar=None, yayinlar=None, bolumler=None, iptal=False, duraklat=False)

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
                  "siyahbeyaz": "Siyah beyaz", "cizgi": "Çizgi film", "kademe": "Kademeli zum"}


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

        orta = QWidget()
        h = QHBoxLayout(orta)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        yan = QFrame()
        yan.setObjectName("yan")
        yan.setFixedWidth(104)
        yan.setMinimumHeight(1)  # buyuk ikonlar pencerenin kucultulmesini engellemesin
        yv = QVBoxLayout(yan)
        yv.setContentsMargins(6, 10, 6, 8)
        yv.setSpacing(3)
        lg = QLabel()
        lg.setPixmap(logo(38))
        lg.setAlignment(Qt.AlignCenter)
        yv.addWidget(lg)
        yv.addSpacing(8)
        self.yigin = QStackedWidget()
        self.navlar = {}
        grup = QButtonGroup(self)
        for ad, baslik in SAYFALAR:
            d = QToolButton()
            d.setText(baslik)
            d.setIcon(menu_ikonu(ad, MENU_RENK[ad]))
            d.setIconSize(QSize(30, 30))
            d.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            d.setCheckable(True)
            d.setCursor(Qt.PointingHandCursor)
            d.setFixedWidth(92)
            r = QColor(MENU_RENK[ad])
            ton = f"rgba({r.red()},{r.green()},{r.blue()}"
            d.setStyleSheet("QToolButton{background:transparent;border:2px solid transparent;border-radius:12px;padding:2px 0;"
                            "font-size:13px;font-weight:700;color:#eef0fb}"
                            f"QToolButton:hover{{background:{ton},45)}}QToolButton:focus{{border-color:{ton},140)}}"
                            f"QToolButton:checked{{background:{ton},70);color:#eef0fb}}")
            d.clicked.connect(lambda _=False, a=ad: self.git(a))
            grup.addButton(d)
            if ad == "ayarlar":
                yv.addStretch(1)
            yv.addWidget(d)
            self.navlar[ad] = d
        h.addWidget(yan)
        sag = QVBoxLayout()
        sag.setSpacing(0)
        sag.addWidget(self.ust_cubuk())
        for ad, _ in SAYFALAR:
            self.yigin.addWidget(getattr(self, "s_" + ad)())
        sag.addWidget(self.yigin, 1)
        h.addLayout(sag, 1)
        self.setCentralWidget(orta)
        self.menuler()

        self.saat = QTimer(self)
        self.saat.timeout.connect(self.tik)
        self.saat.start(300)
        self.olcer = QTimer(self)
        self.olcer.timeout.connect(self.olc)
        self.olcer.start(2000)
        self.olc()
        self.git("panel")

    # ---------- cerceve ----------
    def git(self, ad):
        self.navlar[ad].setChecked(True)
        self.u_baslik.setText(dict(SAYFALAR)[ad])
        self.u_alt.setText(ALT[ad])
        self.u_ikon.setPixmap(ikon(ad, MENU_RENK[ad], 72).pixmap(32, 32))
        self.yigin.setCurrentIndex([a for a, _ in SAYFALAR].index(ad))
        yenile = getattr(self, "y_" + ad, None)
        if yenile:
            yenile()

    def rehber(self):
        """Acik sayfanin kisa kullanim bilgisi; yumusakca belirir, disari tiklayinca kapanir."""
        ad = SAYFALAR[self.yigin.currentIndex()][0]
        k = self.rehber_penceresi = QFrame(self, Qt.Popup)
        k.setObjectName("kart")
        k.setFixedWidth(340)
        v = QVBoxLayout(k)
        v.addWidget(etiket(dict(SAYFALAR)[ad], "altbaslik"))
        v.addWidget(etiket(REHBER[ad], "soluk"))
        k.adjustSize()
        alt = self.rehber_tusu.mapToGlobal(self.rehber_tusu.rect().bottomRight())
        k.move(alt.x() - k.width(), alt.y() + 6)
        k.setWindowOpacity(0)
        k.show()
        anim = QPropertyAnimation(k, b"windowOpacity", k)
        anim.setDuration(180)
        anim.setEndValue(1.0)
        anim.start()

    def ust_cubuk(self):
        u = QFrame()
        u.setObjectName("ust")
        self.u_ikon = QLabel()
        self.u_baslik = etiket("", "altbaslik", False)
        self.u_alt = etiket("", "soluk", False)
        self.asama = etiket("", "", False)
        self.detay = etiket("", "soluk", False)
        self.detay.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.detay.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.ilerleme = QProgressBar()
        self.ilerleme.setFixedWidth(120)
        self.gostergeler = [Gosterge("GPU", MOR), Gosterge("CPU", MAVI), Gosterge("RAM", MINT)]
        self.dur_tusu = dugme("Duraklat", self.duraklat, "ana")
        self.iptal_tusu = dugme("İptal et", self.iptal, "tehlike")
        h = QHBoxLayout(u)
        h.setContentsMargins(20, 8, 16, 8)
        h.setSpacing(12)
        h.addWidget(self.u_ikon)
        sol = QVBoxLayout()
        sol.setSpacing(0)
        ekle(sol, self.u_baslik, self.u_alt)
        h.addLayout(sol)
        h.addWidget(self.detay, 1)
        self.rehber_tusu = dugme("Rehber", self.rehber, ipucu="Bu sayfa nasıl kullanılır?")
        for w in (self.asama, self.ilerleme, *self.gostergeler, self.rehber_tusu, self.dur_tusu, self.iptal_tusu):
            h.addWidget(w)
        u.setMinimumHeight(56)
        self.sayac, self.gpu = None, None
        threading.Thread(target=self.gpu_izle, daemon=True).start()
        return u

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
            menu = self.menuBar().addMenu(ad)
            for o in ogeler:
                if not o:
                    menu.addSeparator()
                    continue
                a = QAction(o[0], self)
                a.triggered.connect(lambda _=False, f=o[1]: f())
                if len(o) > 2:
                    a.setShortcut(o[2])
                menu.addAction(a)
        m("Dosya", ("Yeni tarama", lambda: self.git("kaynak"), "Ctrl+N"), ("Editler klasörünü aç", lambda: klasor_ac(kb.VIDEOLAR)),
          ("Klipler klasörünü aç", lambda: klasor_ac(kb.KLIPLER)), None, ("Çıkış", self.close, "Ctrl+Q"))
        m("Düzenle", ("Ayarlar", lambda: self.git("ayarlar"), "Ctrl+,"), ("Kurgu", lambda: self.git("kurgu")))
        m("Görünüm", *[(b, lambda a=a: self.git(a), f"Ctrl+{(i + 1) % 10}") for i, (a, b) in enumerate(SAYFALAR)],
          None, ("Tam ekran", lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen(), "F11"))
        m("Yapay zeka", ("Otomatik başlat", self.otomatik_edit), ("Duraklat / devam et", self.duraklat),
          ("İptal et", self.iptal), None, ("Modeller", lambda: self.git("zeka")))
        m("Araçlar", ("Günlük dosyasını aç", self.gunluk_ac),
          ("Geçici dosyaları temizle", self.temizle))
        m("Yardım", ("Kurulum asistanı", self.asistan), ("Güncellemeleri denetle", lambda: (self.git("ayarlar"), self.sekmeler.setCurrentIndex(self.sekmeler.count() - 1), self.guncelleme_denetle())), ("Hakkında", lambda: QMessageBox.about(
            self, "KlipBot", "KlipBot 2.0\nYayın kliplerinden dikey edit hazırlar. Her şey bu bilgisayarda çalışır.")))

    def uyar(self, metin):
        QMessageBox.information(self, "KlipBot", metin)

    def sor(self, metin):
        return QMessageBox.question(self, "KlipBot", metin) == QMessageBox.Yes

    def baslat(self, *a, is_=None, git="analiz"):
        if not arka_planda(*a, is_=is_):
            return self.uyar("Şu an başka bir iş sürüyor. Bitmesini bekle ya da iptal et.")
        if git:
            self.git(git)

    def otomatik_edit(self):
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
        sayi.setStyleSheet(f"font-size:30px;font-weight:800;color:{renk}")
        k = kart("", satir(kutu, etiket(ad, "soluk", False), None), sayi, alt)
        k.sayi, k.alt = sayi, alt
        k.setStyleSheet(f"#kart{{border:1px solid {renk};border-top:4px solid {renk}}}")
        return k

    def s_panel(self):
        s, v = sayfa("Panel", "")
        self.p_kartlar = [self.sayac_karti(*x) for x in (("İşlenen klip", MOR, "editler"), ("Hazır edit", MINT, "kurulum"),
                                                        ("Seçilen an", MAVI, "kurgu"), ("Ortalama süre", SARI, "gecmis"))]
        ekle(v, satir(*self.p_kartlar, bosluk=14))
        self.p_gece = dugme("", self.gece_modu, "mint")
        self.p_gece_yazi = etiket("", "soluk")
        metin = QVBoxLayout()
        baslik = etiket("Gece modu", "altbaslik")
        ekle(metin, baslik, self.p_gece_yazi)
        gece = satir()
        gece.addLayout(metin, 1)
        gece.addWidget(self.p_gece)
        gk = kart("", gece)
        gk.setStyleSheet("#kart{background:#10281f;border:1px solid #3ddc97}")
        baslik.setStyleSheet("color:#3ddc97")
        ekle(v, gk)
        akis = satir(bosluk=8)
        self.p_akis = []
        ADIM_RENK = (MAVI, "#b9a8ff", "#ff8a5c", SARI, "#ff6b9d", "#7c5cff", MINT, MAVI)
        for ad in ADIM_KISA:
            cubuk, yazi = QFrame(), etiket(ad, "soluk", False)
            cubuk.setFixedHeight(5)
            yazi.setAlignment(Qt.AlignCenter)
            sutun = QVBoxLayout()
            ekle(sutun, cubuk, yazi)
            akis.addLayout(sutun, 1)
            self.p_akis.append((cubuk, yazi, ADIM_RENK[len(self.p_akis)]))
        ekle(v, kart("İş akışı", akis))
        self.p_sonuc = etiket("", "bilgi")
        ekle(v, kart("Hızlı başlat", satir(dugme("Otomatik başlat", self.otomatik_edit, "ana"),
                                           dugme("Klip ve yayın seçerek başlat", lambda: self.git("kaynak")), None),
                     self.p_sonuc, self.klasor_dugmeleri()))
        self.p_son = QListWidget()
        self.p_son.setMinimumHeight(140)
        self.p_son.itemDoubleClicked.connect(lambda o: (self.git("editler"), self.edit_sec(o.text())))
        ekle(v, kart("Son editler", self.p_son), None)
        return s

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
            k.sayi.setText(str(sayi))
            k.alt.setText(alt)
        acik = kb.ayarlar()["otomatik"]
        self.p_gece.setText("Gece modu açık · durdur" if acik else "Gece modunu başlat")
        self.p_gece.setObjectName("tehlike" if acik else "mint")
        self.p_gece.style().unpolish(self.p_gece)
        self.p_gece.style().polish(self.p_gece)
        self.p_gece_yazi.setText("Açık: KlipBot yayını izliyor. Yayın bitince editleri kendisi hazırlar. Program açık kalmalı."
                                 if acik else "Açınca KlipBot yayını izler; yayın bitince editleri kendisi hazırlar ve masaüstündeki KlipBot klasörüne koyar.")
        self.akis_boya()
        self.p_son.clear()
        self.p_son.addItems([x["ad"] for x in e[:8]])
        self.p_sonuc.setText(kb.DURUM.get("sonuc") or f"Henüz bir iş çalışmadı. 'Otomatik başlat' son {kb.ayarlar()['saat']} saatin kliplerini işler.")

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
        ekle(v, satir(etiket("Zaman", "soluk", False), self.k_saat, dugme("Klipleri tara", lambda: self.tara("klip"), "ana"),
                      dugme("Geçmiş yayınları tara", lambda: self.tara("yayin"), "ana"), None))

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
        self.k_bos = etiket("'Klipleri tara'ya basınca kliplerin burada görselleriyle listelenir.", "bilgi")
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
        if self.sor(f"'{secim[1]}' bölümünden edit hazırlansın mı?"):
            self.baslat(None, "", None, None, secim)

    # ---------- analiz ----------
    def s_analiz(self):
        s, v = sayfa("Analiz", "Yapay zekanın o an ne yaptığı: aşama, izlediği klip, her klibin durumu ve canlı günlük.")
        self.a_adimlar = [etiket(a, "rozet", True) for a, _ in kb.ADIMLAR]
        for e in self.a_adimlar:
            e.setAlignment(Qt.AlignCenter)
        self.a_bar = QProgressBar()
        self.a_dur = dugme("Duraklat", self.duraklat)
        ekle(v, satir(*self.a_adimlar, bosluk=6), self.a_bar,
             satir(self.a_dur, dugme("İptal et", self.iptal, "tehlike"), dugme("Yeniden başlat", self.otomatik_edit), None),
             etiket("Duraklatma adımlar arasında devreye girer: o an işlenen klip bitince bekler.", "soluk"))
        self.a_oynat = Oynatici(300)
        self.a_liste = QTableWidget(0, 3)
        self.a_liste.setHorizontalHeaderLabels(["Klip", "Kaynak", "Durum"])
        self.a_liste.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.a_liste.setColumnWidth(2, 170)
        self.a_liste.verticalHeader().hide()
        self.a_liste.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.a_liste.setMinimumHeight(300)
        ekle(v, satir(kart("Şu an izlenen klip", self.a_oynat), kart("Klip sırası", self.a_liste)))
        self.a_gunluk = QPlainTextEdit()
        self.a_gunluk.setReadOnly(True)
        self.a_gunluk.setMinimumHeight(220)
        ekle(v, kart("Canlı günlük", self.a_gunluk))
        return s

    def analiz_tik(self):
        d = kb.DURUM
        for i, e in enumerate(self.a_adimlar):
            renk = "#6d3fe0" if d["aktif"] and i == d["adim"] else "#0f7a55" if d["aktif"] and i < d["adim"] else "#272150"
            e.setStyleSheet(f"background:{renk}")
        self.a_bar.setValue(d["yuzde"])
        self.a_dur.setText("Devam et" if d.get("duraklat") else "Duraklat")
        self.a_dur.setEnabled(d["aktif"])
        if self.yigin.currentWidget() is not self.yigin.widget(3):
            self.a_oynat.oynat.pause()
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
                self.a_oynat.ac(bulunan[su_an]["yol"])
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
        self.g_edit = QComboBox()
        self.g_edit.setMinimumWidth(320)
        self.g_edit.activated.connect(lambda _: self.kurgu_ac(self.g_edit.currentText()))
        ekle(v, satir(etiket("Edit", "soluk", False), self.g_edit, None, dugme("Yeni sürüm olarak kaydet", self.kurgu_kaydet),
                      dugme("Videoyu oluştur", self.kurgu_olustur, "ana")))
        self.g_bos = etiket("Henüz düzenlenecek edit yok. Kaynak sayfasından bir edit hazırla; parçaları aşağıdaki zaman çizgisinde sıralanır.", "bilgi")
        ekle(v, self.g_bos)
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

        sol = self.g_sekme = Sekmeler()
        for ad, baslik in (("vurus", "Efekt"), ("gecis", "Geçiş"), ("vses", "Ses"), ("filtre", "Filtre")):
            k = QScrollArea()
            k.setWidgetResizable(True)
            ic = QWidget()
            ic.setObjectName("sayfa")
            g = QGridLayout(ic)
            g.setContentsMargins(0, 0, 4, 0)
            g.setSpacing(6)
            g.setAlignment(Qt.AlignTop)
            k.setWidget(ic)
            self.g_doseme[ad] = g
            sol.addTab(k, baslik)
        ayar = QWidget()
        f = QFormLayout(ayar)
        f.setContentsMargins(0, 0, 0, 0)
        for x in (("bas", "Başlangıç (sn)", "sayi"), ("son", "Bitiş (sn)", "sayi"), ("hiz", "Hız", "sec"), ("gses", "Geçiş sesi", "sec"),
                  ("ses", "Ses düzeyi %", "sayi"), ("tepki", "Yüz tepkisi", "kutu")):
            alan(f, *x)
        sol.addTab(ayar, "Süre")
        sol_kart = kart("", sol)

        self.g_oynat = Oynatici(160)
        self.g_oynat.cubuk.setMinimumWidth(30)
        self.g_oynat.ses_cubugu.setFixedWidth(60)
        self.g_buyuk = BuyukOrnek()
        self.g_ekran = QStackedWidget()
        self.g_ekran.addWidget(self.g_oynat)
        self.g_ekran.addWidget(self.g_buyuk)
        orta = kart("", self.g_ekran)
        orta.setFixedWidth(320)

        self.g_yazi = QLineEdit()
        self.g_yazi.setMaxLength(60)
        self.g_yazi.setPlaceholderText("Ekrandaki yazı")
        self.g_yazi.textEdited.connect(lambda x: self.parca_yaz("yazi", x))
        self.g_alan["yazi"] = self.g_yazi
        zaman_satiri = QHBoxLayout()
        for ad, baslik in (("yazi_bas", "Başlar (sn)"), ("yazi_sure", "Sürer (sn)")):
            w = self.g_alan[ad] = QDoubleSpinBox()
            w.setRange(0, 600)
            w.setDecimals(1)
            w.setSingleStep(0.1)
            w.valueChanged.connect(lambda x, a=ad: self.parca_yaz(a, round(x, 1)))
            zaman_satiri.addWidget(etiket(baslik, "soluk", False))
            zaman_satiri.addWidget(w, 1)
        self.g_alan["yazi_sure"].setSpecialValueText("otomatik")
        kaydir = satir(etiket("Tüm yazılar", "soluk", False), dugme("−0,1 sn", lambda: self.yazilari_kaydir(-0.1)),
                       dugme("+0,1 sn", lambda: self.yazilari_kaydir(0.1)), dugme("Yazıyı sil", lambda: (self.parca_yaz("yazi", ""), self.parca_sec(self.secili))))
        self.g_kural = QPlainTextEdit(kb.ayarlar()["kurallar"])
        self.g_kural.setPlaceholderText('Kendi cümlenle yaz: "sonunda gülme anı olsun"')
        self.g_kural.setMinimumHeight(40)
        cipler = QGridLayout()
        cipler.setSpacing(6)
        for n, (ad, cumle) in enumerate(TARZLAR):
            c = dugme(ad, ad="cip", ipucu=cumle)
            c.setMinimumHeight(32)  # dar pencerede ezilmesin
            c.clicked.connect(lambda _=False, t=cumle: self.g_kural.appendPlainText(t))
            cipler.addWidget(c, n // 3, n % 3)
        sag = kart("Seçili yazı", self.g_yazi, zaman_satiri, kaydir, etiket("Yapay zekaya söyle", "altbaslik"), cipler, self.g_kural,
                   dugme("Hazır talimatı yükle", lambda: self.g_kural.setPlainText(KURAL_SABLONU)),
                   satir(dugme("Kaydet", self.kural_kaydet), dugme("Bu isteğe göre edit yap", self.istekle_edit, "ana")))
        sag.setMinimumWidth(270)
        ust = satir(bosluk=14)
        ust.addWidget(sol_kart, 1)
        ust.addWidget(orta)
        sag_kaydir = QScrollArea()  # kisa pencerede kart sikismasin, kaysin
        sag_kaydir.setWidgetResizable(True)
        sag_kaydir.setFrameShape(QFrame.NoFrame)
        sag.setMinimumHeight(520)  # pencere kisaysa ezilmek yerine kayar
        sag_kaydir.setWidget(sag)
        sag_kaydir.setMinimumWidth(290)
        self.g_paneller = (sol_kart, orta, sag_kaydir)  # yukseklik pencereye gore verilir
        ust.addWidget(sag_kaydir, 1)
        self.g_form = QWidget()
        self.g_form.setLayout(ust)
        ust.setContentsMargins(0, 0, 0, 0)
        v.addWidget(self.g_form)
        self.g_zaman = Zaman()
        self.g_zaman.secildi.connect(self.parca_sec)
        self.g_zaman.degisecek.connect(self.gecmise_yaz)
        self.g_zaman.degisti.connect(lambda: self.parca_sec(self.secili))
        self.g_zaman.konumlandi.connect(self.konuma_git)
        self.g_zaman.gecis_secildi.connect(lambda i: (self.parca_sec(i), self.g_sekme.setCurrentIndex(1)))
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
                e = QShortcut(QKeySequence(kisayol), self.g_zaman)
                e.setContext(Qt.WidgetShortcut)
                e.activated.connect(is_)
            return d

        self.g_oynat_tusu = arac("▶ Oynat", self.cizgi_oynat, "Zaman çizgisini oynat", "Space")
        self.g_saat = etiket("00:00.0 / 00:00.0", "soluk", False)
        self.g_olcek = QSlider(Qt.Horizontal)
        self.g_olcek.setRange(6, 200)
        self.g_olcek.setValue(int(self.g_zaman.px))
        self.g_olcek.setFixedWidth(130)
        self.g_olcek.setToolTip("Yakınlaştır  (Ctrl + fare tekeri)")
        self.g_olcek.valueChanged.connect(self.g_zaman.yakinlastir)
        for tus, is_ in (("Left", lambda: self.g_zaman.git(self.g_zaman.konum - 0.1)), ("Right", lambda: self.g_zaman.git(self.g_zaman.konum + 0.1)),
                         ("Ctrl+Shift+Z", self.ileri_al)):
            e = QShortcut(QKeySequence(tus), self.g_zaman)
            e.setContext(Qt.WidgetShortcut)
            e.activated.connect(is_)
        cubuk = satir(arac("↶", self.geri_al, "Geri al", "Ctrl+Z"), arac("↷", self.ileri_al, "İleri al", "Ctrl+Y"),
                      arac("✂ Böl", self.parca_bol, "Oynatma çizgisinden böl", "S"), arac("Çoğalt", self.parca_cogalt, "Seçili parçayı çoğalt", "Ctrl+D"),
                      arac("Sil", self.parca_sil, "Seçili parçayı sil", "Delete"), arac("◀", lambda: self.parca_tasi(-1), "Parçayı öne al"),
                      arac("▶", lambda: self.parca_tasi(1), "Parçayı geriye al"), arac("♪ Ses ekle", self.ses_ekle, "Kendi ses efektini ekle"),
                      None, self.g_oynat_tusu, self.g_saat, None, etiket("Yakınlık", "soluk", False), self.g_olcek, bosluk=6)
        ekle(v, kart("", cubuk, self.g_kaydirma), None)
        self.g_oynat.cubuk.hide()  # konum zaman cizgisinden
        self.g_oynat.zaman.hide()
        self.g_oynat.tus.clicked.disconnect()
        self.g_oynat.tus.clicked.connect(self.cizgi_oynat)
        oynatici = self.g_oynat.oynat
        oynatici.positionChanged.connect(self.kaynak_konumu)
        oynatici.mediaStatusChanged.connect(self.kaynak_hazir)
        self.g_bekleyen, self.g_calan = None, 0
        return s

    def istekle_edit(self):
        self.ayar_yaz(kurallar=self.g_kural.toPlainText().strip())
        if self.sor("Bu isteğe göre yeni bir edit hazırlansın mı?"):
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
                    d.clicked.connect(lambda _=False, a=alan, v=veri: (self.parca_yaz(a, v), self.doseme_doldur()))
                    d.ustunde.connect(lambda ac, a=alan, d=d: self.ornek_goster(a, d, ac))
                    g.addWidget(d, n // 4, n % 4)
                    self.g_kutular[alan, veri] = d
                    if alan == "vses" and veri in ("oto", "yok"):
                        d.bos = "Akıllı" if veri == "oto" else "Ses yok"
                    else:
                        self.ornekci.iste(alan, veri)
                for i in range(4):
                    g.setColumnStretch(i, 1)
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
        self.g_bos.setVisible(not adlar)
        self.g_form.setEnabled(bool(adlar and self.parcalar))
        var = kb.ayarlar()["muzik"] and any(f.is_file() for f in (kb.KOK / "muzik").rglob("*"))
        self.g_zaman.muzik = "kendi müziğin" if var else ""
        self.g_zaman.adlar = {**{k: e[1] for k, e in kb.EFEKTLER.items()}, **TEMEL_EFEKTLER}
        self.doseme_doldur()
        if self.kurgu_adi in adlar:
            self.g_edit.setCurrentText(self.kurgu_adi)
        elif adlar:
            self.kurgu_ac(adlar[0])

    def kural_kaydet(self):
        self.ayar_yaz(kurallar=self.g_kural.toPlainText().strip())
        self.uyar("Kaydedildi. Sonraki editte yapay zeka bunu dikkate alacak.")

    def kurgu_ac(self, ad):
        self.kurgu_adi, self.secili = ad, 0
        proje = kb.proje_oku(ad)
        self.parcalar = [dict(p) for p in proje["parcalar"]]
        self.g_edit.setCurrentText(ad)
        self.g_oynat.birak()
        self.g_bekleyen = None
        self.g_gecmis.clear()
        self.g_ileri.clear()
        self.g_zaman.kaynak = proje.get("havuz", {})
        self.g_zaman.konum = 0.0
        for klip in {p.get("klip") for p in self.parcalar}:
            if klip and (kb.KOK / "editler" / "klipler" / klip).is_file():
                self.ornekci.iste("serit", klip, once=True)
                self.ornekci.iste("dalga", klip, once=True)
        self.parca_sec(0)
        en = self.g_kaydirma.viewport().width() - Zaman.SOL - 30  # proje cizgiye sigsin
        self.g_olcek.setValue(int(en / max(1.0, self.g_zaman.toplam())))
        self.konuma_git(0.0, cal=False)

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
        sesler = [(f"{Path(x).parent.name}: {Path(x).stem}", x) for x in kb.ses_listesi("gecis" if ad == "gses" else "vurus")]
        return [("Otomatik", "oto"), ("Sessiz", "yok")] + hazir_ses + sesler

    def parca_sec(self, i):
        self.secili = i
        self.g_form.setEnabled(bool(self.parcalar))
        if self.parcalar:
            p = self.parcalar[i]
            varsayilan = {"hiz": 1.0, "filtre": "", "gecis": "oto", "gses": "oto", "vses": "oto", "yazi": "", "tepki": False, "ses": 100, "yazi_bas": 0.0, "yazi_sure": 0.0}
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

    def parca_yaz(self, ad, deger):
        if self.parcalar:
            if self.parcalar[self.secili].get(ad) != deger:
                self.gecmise_yaz((self.secili, ad) if ad == "yazi" else None)
            self.parcalar[self.secili][ad] = deger
            if ad in ("bas", "son", "yazi", "yazi_bas", "yazi_sure", "vurus", "vses", "hiz", "gecis"):
                self.g_zaman.doldur(self.parcalar, self.secili)
                self.saati_yaz()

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
        i, j = self.secili, self.secili + yon
        if 0 <= j < len(self.parcalar):
            self.gecmise_yaz()
            self.parcalar[i], self.parcalar[j] = self.parcalar[j], self.parcalar[i]
            self.parca_sec(j)

    def parca_sil(self):
        if len(self.parcalar) > 1:
            self.gecmise_yaz()
            del self.parcalar[self.secili]
            self.parca_sec(min(self.secili, len(self.parcalar) - 1))

    def parca_cogalt(self):
        if self.parcalar:
            self.gecmise_yaz()
            self.parcalar.insert(self.secili + 1, dict(self.parcalar[self.secili]))
            self.parca_sec(self.secili + 1)

    def parca_bol(self):
        """Oynatma cizgisinin altindaki parcayi ikiye ayirir."""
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
                          ("Efekti kaldır", lambda: self.parca_yaz("vurus", "sade")), ("Yazıyı kaldır", lambda: (self.parca_yaz("yazi", ""), self.parca_sec(self.secili)))):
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
        cal = o.playbackState() == QMediaPlayer.PlayingState if cal is None else cal
        self.g_calan = i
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
        o = self.g_oynat.oynat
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
        x = int(z.x(z.konum))
        self.g_kaydirma.ensureVisible(x, 0, 60, 0)

    def kurgu_kaydet(self, sessiz=False):
        if not self.kurgu_adi:
            self.uyar("Düzenlenecek edit yok. Önce bir edit hazırla.")
            return None
        try:
            ad = kb.yeni_surum(self.kurgu_adi, self.parcalar)
        except (ValueError, OSError) as h:
            self.uyar(str(h))
            return None
        self.kurgu_adi = ad
        self.y_kurgu()
        self.kurgu_ac(ad)
        if not sessiz:
            self.uyar(f"Kaydedildi: {ad}")
        return ad

    def kurgu_olustur(self):
        if kb.DURUM["aktif"]:
            return self.uyar("Şu an başka bir iş sürüyor.")
        ad = self.kurgu_kaydet(sessiz=True)
        if ad:
            self.g_oynat.birak()
            self.baslat(ad, is_=kb.olustur)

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
        ekle(v, satir(self.e_bilgi, None, etiket("Sırala", "soluk", False), self.e_sirala, self.klasor_dugmeleri(),
                      dugme("Son 3'ü Discord'a gönder", self.ucunu_gonder, "ana")))
        self.e_bos = etiket("Henüz hazır video yok. Kaynak sayfasından klip seçip edit hazırla.", "bilgi")
        izgara = QWidget()
        self.e_izgara = QGridLayout(izgara)
        self.e_izgara.setContentsMargins(0, 0, 0, 0)
        self.e_izgara.setSpacing(14)
        for i in range(3):
            self.e_izgara.setColumnStretch(i, 1)
        self.edit_kartlari = []
        ekle(v, self.e_bos, izgara, None)
        return s

    def y_editler(self):
        bosalt(self.e_izgara)
        liste = [(x, *edit_bilgisi(x)) for x in editler() if x["video"]]
        if self.e_sirala.currentData() == "puan":
            liste.sort(key=lambda t: -(t[1] or 0))
        self.edit_kartlari = []
        for n, (x, puan, sure, adet) in enumerate(liste):
            yol = x["video"]
            k = QFrame()
            k.setObjectName("kart")
            v = QVBoxLayout(k)
            v.setContentsMargins(10, 10, 10, 12)
            v.setSpacing(8)
            k.yol = yol
            k.resim = Resim(330, n, sag=f"{int(sure) // 60:02d}:{int(sure) % 60:02d}" if sure else "", oynat=True)
            k.resim.koy(kapak(yol))
            k.resim.tiklandi.connect(lambda p=yol: self.oynat_penceresi(p))
            ad = etiket(x["ad"], "altbaslik", False)
            ad.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            ad.setToolTip(x["ad"])
            p_yazi = etiket(f"{puan:.1f}".replace(".", ",") if puan is not None else "", "", False)
            p_yazi.setStyleSheet("color:#3ddc97;font-weight:800")
            bas = satir()
            bas.addWidget(ad, 1)
            bas.addWidget(p_yazi)
            diger = dugme("⋯", ipucu="Dışa aktar, klasör, sil")
            diger.clicked.connect(lambda _=False, p=yol, d=diger: self.edit_menusu(p, d))
            duzenle = dugme("Düzenle", lambda p=yol: self.kurguda_ac(p))
            duzenle.setEnabled(x["proje"] is not None)
            ekle(v, k.resim, bas, etiket(f"{adet} parça" if adet else "Proje dosyası yok", "soluk"),
                 satir(duzenle, dugme("Discord'a gönder", lambda p=yol: self.gonder(p), "ana"), diger, bosluk=8))
            self.edit_kartlari.append(k)
            self.e_izgara.addWidget(k, n // 3, n % 3)
        self.e_bos.setVisible(not liste)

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

    def edit_sil(self, p):
        if self.sor(f"'{p.stem}' kalıcı olarak silinsin mi?"):
            self.birak()
            try:
                for dosya in (p, kb.KOK / "editler" / f"{p.stem}.json"):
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
        self.isci(lambda: all([kb.discorda_gonder(a, p, "Edit hazır") for p in videolar]), lambda ok, h: self.e_bilgi.setText(
            "Discord'a gönderildi." if ok else "Gönderilemedi: bot anahtarını, kanal ID'sini ve dosya boyutunu kontrol et."))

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

    def s_zeka(self):
        s, v = sayfa("Zeka", "")
        sira = satir(bosluk=10)
        self.z_kartlar, grup = {}, QButtonGroup(self)
        for anahtar, ad, alt, renk in (("otomatik", "Otomatik", "Bilgisayarına göre seçer", MOR), ("hafif", "Hafif", "Zayıf bilgisayarlar için", MINT),
                                       ("dengeli", "Dengeli", "8 GB ekran kartı", MAVI), ("guclu", "Güçlü", "Yavaş ama daha isabetli", SARI)):
            gb = f"\n{yz.SEVIYELER[anahtar][2]} GB indirme" if anahtar in yz.SEVIYELER else "\nönerilen"
            d = dugme(f"{ad}\n{alt}{gb}", lambda a=anahtar: self.seviye_sec(a))
            d.setCheckable(True)
            d.setMinimumHeight(92)
            d.setStyleSheet(f"QPushButton{{text-align:left;padding:10px 14px;border:2px solid #3a4268;border-top:5px solid {renk};border-radius:12px}}"
                            f"QPushButton:checked{{border-color:{renk};background:#2c2f55}}")
            grup.addButton(d)
            sira.addWidget(d, 1)
            self.z_kartlar[anahtar] = d
        self.z_secim = etiket("", "soluk")
        ekle(v, kart("Model seç", self.z_secim, sira))
        self.seviye_yaz()
        akis = satir(bosluk=10)
        for i, (ad, alt, renk) in enumerate((("Dinle", "Konuşma yazıya dökülür (Whisper)", MAVI), ("Duy", "Gülme ve bağırma bulunur (YAMNet)", SARI),
                                             ("İzle", "Kareler ve yüz tepkisi okunur", KIRMIZI), ("Karar ver", "Klipler karşılaştırılıp sıralanır", MOR),
                                             ("Kurgula", "Efekt, yazı, ses yerleştirilir", MINT))):
            no = etiket(str(i + 1), "", False)
            no.setFixedSize(28, 28)
            no.setAlignment(Qt.AlignCenter)
            no.setStyleSheet(f"background:{renk};color:#090a11;border-radius:14px;font-weight:800")
            adi = etiket(ad, "altbaslik")
            adi.setStyleSheet(f"color:{renk}")
            k = kart("", satir(no, None), adi, etiket(alt, "soluk"), None)
            k.setStyleSheet(f"#kart{{border:1px solid {renk};border-top:4px solid {renk}}}")
            akis.addWidget(k, 1)
        ekle(v, kart("Modeller birlikte nasıl çalışıyor", akis))
        self.z_durum = etiket("", "bilgi")
        self.z_bar = QProgressBar()
        ekle(v, self.z_durum, self.z_bar, satir(dugme("Eksik dosyaları indir", self.model_indir, "ana"),
                                               dugme("Zevkini anlat", lambda: self.git("kurgu")), None), None)
        return s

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
        ("Genel", (("tema", "Tema (renkler; kaydedince program yeniden açılır)"), ("saat", "Kaç saat geriye taransın"), ("en_uzun", "En uzun video (sn)"), ("klip_parca", "Bir klipten en çok (sn)"),
                   ("otomatik", "Yayın bitince kendiliğinden edit"), ("kurallar", "Yapay zekaya kurallar"))),
        ("Kanal ve marka", (("kanal_adi", "Kanal adı"), ("twitch", "Twitch kullanıcı adı"), ("kick", "Kick kullanıcı adı"),
                            ("kamera", "Kamera kutusu (x,y,en,boy)"), ("rozet_yeri", "Logo yeri"), ("hareketli_banner", "Video sonunda hareketli banner"))),
        ("Discord", (("discord_token", "Bot anahtarı (kendin yapıştır, kimseyle paylaşma)"), ("kaynak_kanal", "Klip kanalı ID"),
                     ("hedef_kanal", "Editlerin gideceği kanal ID"), ("oto_gonder", "Editleri otomatik gönder"), ("boyut_mb", "Dosya sınırı (MB)"))),
        ("Video çıktısı", (("bicim", "Biçim"), ("yazi_tipi", "Videodaki yazı tipi"), ("muzik", "Müzik"), ("muzik_ses", "Müzik düzeyi"), ("gecis", "Geçişler"),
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
                elif ad in ("rozet_yeri", "bicim"):
                    g = QComboBox()
                    g.addItems(list(kb.ROZET_YERLERI) if ad == "rozet_yeri" else ["dikey", "yatay"])
                    g.setCurrentText(a[ad])
                elif isinstance(eski, bool):
                    g = Anahtar()
                    g.setChecked(a[ad])
                elif isinstance(eski, int):
                    g = QSpinBox()
                    g.setRange(1, 100000)
                    g.setValue(a[ad])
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
        ekle(v, sekmeler, esneme=1)
        ekle(v, satir(etiket("Değişiklikler 'Kaydet' ile geçerli olur.", "soluk", False), None, dugme("Discord bağlantısını sına", self.sina),
                      dugme("Kaydet", self.ayar_formu_kaydet, "ana")))
        return s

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
        k = kart("KlipBot 2.0", etiket(f"Açık olan sürüm: {SURUM}", "soluk", False), oto,
                 satir(dugme("Güncellemeleri denetle", self.guncelleme_denetle, "ana"), None), self.u_durum)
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
                self.uyar(self.u_durum.text())
            else:
                self.u_durum.setText("Yeni güncelleme yok.")
            if not sessiz and not yeni:
                self.uyar(self.u_durum.text())
        self.isci(guncelle.denetle, bitti)

    def anahtar_yazisi(self):
        self.ay["discord_token"].setPlaceholderText("✓ Kayıtlı (değiştirmek için yenisini yapıştır)" if kb.ayarlar()["discord_token"]
                                                    else "Henüz girilmedi (yapıştır, sonra Kaydet'e bas)")

    def y_ayarlar(self):
        self.anahtar_yazisi()
        a = kb.ayarlar()  # baska sayfalarin degistirdikleri forma yansisin
        for ad, g in self.ay.items():
            if isinstance(g, QCheckBox):
                g.setChecked(a[ad])
            elif isinstance(g, QSpinBox):
                g.setValue(a[ad])
            elif isinstance(g, QComboBox):
                g.setCurrentText(a[ad])
            else:
                g.setText("" if ad == "discord_token" else a[ad])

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

    def ayar_formu_kaydet(self, sessiz=False):
        yeni = {}
        for ad, g in self.ay.items():
            yeni[ad] = (g.isChecked() if isinstance(g, QCheckBox) else g.value() if isinstance(g, QSpinBox)
                        else g.currentText() if isinstance(g, QComboBox) else g.text().strip())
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
        self.ayar_yaz(**yeni)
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
        s, v = sayfa("Geçmiş", "Son işlenen klipler, yapay zekanın puanı ve gerekçesi.")
        self.h_tablo = QTableWidget(0, 6)
        self.h_tablo.setHorizontalHeaderLabels(["Klip", "Oyun", "Tür", "Puan", "Seçildi", "Gerekçe"])
        self.h_tablo.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.h_tablo.setColumnWidth(0, 220)
        self.h_tablo.verticalHeader().hide()
        self.h_tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.h_tablo.setMinimumHeight(460)
        ekle(v, self.h_tablo, satir(dugme("Günlük dosyasını aç", self.gunluk_ac), None), None)
        return s

    def y_gecmis(self):
        r = self.klip_raporu()
        self.h_tablo.setRowCount(len(r))
        for i, k in enumerate(r):
            for j, t in enumerate((k.get("baslik"), k.get("oyun"), k.get("tur"), k.get("puan"),
                                   "✓" if k.get("secildi") else "", k.get("neden"))):
                o = QTableWidgetItem("" if t is None else str(t))
                o.setToolTip(o.text())
                self.h_tablo.setItem(i, j, o)

    # ---------- kurulum ----------
    def s_kurulum(self):
        s, v = sayfa("Kurulum", "Programın ihtiyaç duyduğu parçalar. Eksikler internetten bir kez iner.")
        self.q_liste = QListWidget()
        self.q_liste.setMinimumHeight(150)
        ekle(v, self.q_liste, satir(dugme("Eksikleri indir", self.model_indir, "ana"),
                                    dugme("Kurulum asistanını aç", self.asistan), None),
             etiket("Konuşma tanıma modeli ilk editte kendiliğinden iner.", "bilgi"), None)
        return s

    def y_kurulum(self):
        yapay = kb.KOK / "yapay_zeka"
        self.q_liste.clear()
        for ad, var in (("FFmpeg (video işleme)", bool(shutil.which("ffmpeg"))),
                        ("Yapay zeka çalıştırıcısı", any(yapay.rglob("llama-server.exe"))),
                        ("Karar veren model", (yapay / self.kademe()[1]).exists())):
            self.q_liste.addItem(f"{'✓ hazır' if var else '… eksik'}   {ad}")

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
            ("Discord (isteğe bağlı)", "Editleri Discord'a göndermek istersen bot anahtarını Ayarlar > Discord'dan kendin gir."),
            ("Hazır", "Panel'den 'Otomatik başlat' ile ilk editini hazırlayabilirsin."),
        ]
        yigin = QStackedWidget()
        a = kb.ayarlar()
        tw, kk = QLineEdit(a["twitch"]), QLineEdit(a["kick"])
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
                if all(x.text().strip().replace("_", "").replace("-", "").isalnum() for x in (tw, kk)):
                    self.ayar_yaz(twitch=tw.text().strip(), kick=kk.text().strip(), asistan_goruldu=True)
                    return d.accept()
                return self.uyar("Kanal adları yalnız harf, rakam, _ ve - içerebilir.")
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
        if durum != self.asama.text():
            self.asama.setText(durum)
            self.asama.setStyleSheet(f"color:{renk};font-weight:800")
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
        if self.imza.get("aktif") and not aktif:  # is bitti: acik sayfa tazelensin
            yenile = getattr(self, "y_" + SAYFALAR[self.yigin.currentIndex()][0], None)
            if yenile:
                yenile()
        self.imza["aktif"] = aktif

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        self.menu_olcekle()
        kisa = self.height() < 900
        if hasattr(self, "g_zaman"):
            self.g_zaman.boyla(kisa)
            self.g_kaydirma.setFixedHeight(self.g_zaman.height() + 14)
        for w in getattr(self, "g_paneller", ()):  # zaman cizgisi ekranda kalsin
            w.setFixedHeight(max(250, min(470, self.height() - (440 if kisa else 530))))

    def menu_olcekle(self):
        boy = max(38, min(84, (self.height() - 150) // len(SAYFALAR)))  # pencere buyudukce ikonlar buyur
        for d in getattr(self, "navlar", {}).values():
            yazili = boy >= 50
            d.setFixedHeight(boy)
            d.setIconSize(QSize(*[max(28, min(50, boy - (28 if yazili else 6)))] * 2))
            d.setToolButtonStyle(Qt.ToolButtonTextUnderIcon if yazili else Qt.ToolButtonIconOnly)
            d.setToolTip(d.text())

    def closeEvent(self, olay):
        if kb.DURUM["aktif"] and not self.sor("Bir iş sürüyor. Yine de kapatılsın mı?"):
            return olay.ignore()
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
