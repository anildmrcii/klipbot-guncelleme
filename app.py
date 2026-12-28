"""KlipBot: yerel Windows penceresi (Qt). Motor klipbot.py'de."""
import json, os, shutil, subprocess, sys, threading, time, traceback
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize, Signal, QAbstractNativeEventFilter, QRectF
from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QPainterPath, QColor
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


MENU_RENK = {"panel": "#b9a8ff", "kaynak": MAVI, "analiz": MINT, "kurgu": "#ff8a5c", "editler": "#ff6b9d",
             "zeka": SARI, "ayarlar": "#b9a8ff", "gecmis": MAVI, "kurulum": MINT}


YAYIN_RENK = ("#8f6bff", "#53c7ff", "#ffcf4d", "#3ddc97", "#ff6b9d", "#ff8a5c")


class Gorsel(QLabel):
    """Yayin karti gorseli; resim() liste satiri gibi setIcon ile doldurur."""

    def __init__(self):
        super().__init__("görsel yok")
        self.setFixedSize(192, 108)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("background:#0d0b1c;border-radius:12px;color:#6f6b96")

    def setIcon(self, _, simge):
        self.setPixmap(simge.pixmap(self.size()))


class Serit(QWidget):
    """Yayinin zaman seridi: hangi oyun ne zaman oynandi, renk renk."""

    def __init__(self, sure, parcalar):
        super().__init__()
        self.sure, self.parcalar = sure, parcalar  # [(bas_sn, son_sn, renk)]
        self.setFixedHeight(14)

    def paintEvent(self, olay):
        r = QPainter(self)
        r.setRenderHint(QPainter.Antialiasing)
        yol = QPainterPath()
        yol.addRoundedRect(QRectF(self.rect()), 7, 7)
        r.setClipPath(yol)
        r.fillRect(self.rect(), QColor("#0d0b1c"))
        for bas, son, renk in self.parcalar:
            x = self.width() * bas / self.sure
            r.fillRect(QRectF(x, 0, max(2, self.width() * (son - bas) / self.sure - 2), self.height()), QColor(renk))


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
    k.gorsel = Gorsel()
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


class Zaman(QWidget):
    """Kurgu zaman cizgisi: parcalar sureleriyle orantili, yazilari ustunde."""
    secildi = Signal(int)

    def __init__(self):
        super().__init__()
        self.h = QHBoxLayout(self)
        self.h.setContentsMargins(0, 0, 0, 0)
        self.h.setSpacing(3)
        self.setMinimumHeight(64)

    def doldur(self, parcalar, secili):
        while self.h.count():
            self.h.takeAt(0).widget().deleteLater()
        renk = {"komik": SARI, "fail": KIRMIZI, "aksiyon": MOR, "gergin": MAVI, "kanca": MINT}
        for i, p in enumerate(parcalar):
            sure = (p["son"] - p["bas"]) / p.get("hiz", 1.0)
            d = dugme(f"{i + 1} · {sure:.0f} sn\n{p.get('yazi') or p['vurus']}"[:40], lambda i=i: self.secildi.emit(i))
            d.setStyleSheet(f"QPushButton{{text-align:left;border:2px solid {'#eef0f8' if i == secili else 'transparent'};"
                            f"border-top:4px solid {renk.get(p['tur'], '#5d6478')};min-width:20px;padding:6px}}")
            d.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            self.h.addWidget(d, max(1, int(sure * 10)))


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
        yan.setFixedWidth(232)
        yv = QVBoxLayout(yan)
        yv.setContentsMargins(14, 14, 14, 12)
        yv.setSpacing(4)
        lg = QLabel()
        lg.setPixmap(logo(36))
        ad_yazisi = QLabel("KlipBot")
        ad_yazisi.setStyleSheet("font-size:20px;font-weight:700")
        bas = satir(lg, ad_yazisi, None, bosluk=12)
        bas.setContentsMargins(8, 0, 0, 10)
        yv.addLayout(bas)
        self.yigin = QStackedWidget()
        self.navlar = {}
        grup = QButtonGroup(self)
        for ad, baslik in SAYFALAR:
            if ad == "ayarlar":  # ayar sayfalari altta ayri grup
                yv.addStretch(1)
                cizgi = QFrame()
                cizgi.setFixedHeight(1)
                cizgi.setStyleSheet("background:#3a3275")
                yv.addWidget(cizgi)
            d = QPushButton("   " + baslik)
            d.setIcon(kutu_ikon(ad, MENU_RENK[ad]))
            d.setIconSize(QSize(32, 32))
            d.setCheckable(True)
            d.setCursor(Qt.PointingHandCursor)
            d.clicked.connect(lambda _=False, a=ad: self.git(a))
            grup.addButton(d)
            yv.addWidget(d)
            self.navlar[ad] = d
        yan.setStyleSheet("QPushButton{background:transparent;border:0;border-radius:12px;padding:0 10px;text-align:left;font-size:17px;font-weight:600;color:#f4f2ff}"
                          "QPushButton:hover{background:#231d4a}QPushButton:focus{border:2px solid #b9a8ff}QPushButton:checked{background:#3b2a8c;color:#ffffff}")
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
        self.git("panel")

    # ---------- cerceve ----------
    def git(self, ad):
        self.navlar[ad].setChecked(True)
        self.yigin.setCurrentIndex([a for a, _ in SAYFALAR].index(ad))
        yenile = getattr(self, "y_" + ad, None)
        if yenile:
            yenile()

    def ust_cubuk(self):
        u = QFrame()
        u.setObjectName("ust")
        self.asama = etiket("Hazır", "rozet", False)
        self.detay = etiket("", "soluk", False)
        self.detay.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.ilerleme = QProgressBar()
        self.ilerleme.setFixedWidth(180)
        self.dur_tusu = dugme("Duraklat", self.duraklat)
        self.iptal_tusu = dugme("İptal et", self.iptal, "tehlike")
        h = QHBoxLayout(u)
        h.setContentsMargins(16, 9, 16, 9)
        h.addWidget(self.asama)
        h.addWidget(self.detay, 1)
        for w in (self.ilerleme, self.dur_tusu, self.iptal_tusu):
            h.addWidget(w)
        return u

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
    def s_panel(self):
        s, v = sayfa("Panel", "Tek tuşla: klipleri topla, en iyileri seç, 3 farklı edit hazırla.")
        self.p_sayilar = [etiket("0", "baslik") for _ in range(3)]
        kartlar = [kart("", n, etiket(a)) for n, a in zip(self.p_sayilar,
                   ("hazır video", "son işlenen klip", "yapay zeka kademesi (GB indirme)"))]
        for k, n, (r1, r2) in zip(kartlar, self.p_sayilar, (("#5b3be0", "#31215e"), ("#12735a", "#123f37"), ("#1f6fa8", "#24406b"))):
            k.setStyleSheet(f"#kart{{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {r1},stop:1 {r2});border:0}}")
            n.setStyleSheet("font-size:36px;font-weight:800")
        ekle(v, satir(*kartlar, bosluk=16))
        self.p_sonuc = etiket("", "bilgi")
        self.p_otomatik = Anahtar("Yayın bitince kendiliğinden edit hazırla")
        self.p_otomatik.setChecked(kb.ayarlar()["otomatik"])
        self.p_otomatik.toggled.connect(lambda x: self.ayar_yaz(otomatik=x))
        ekle(v, kart("Hızlı başlat", satir(dugme("Otomatik başlat", self.otomatik_edit, "ana"),
                                          dugme("Klip ve yayın seçerek başlat", lambda: self.git("kaynak")), None), self.p_otomatik))
        self.p_son = QListWidget()
        self.p_son.itemDoubleClicked.connect(lambda o: (self.git("editler"), self.edit_sec(o.text())))
        ekle(v, kart("Çıktı klasörleri", self.klasor_dugmeleri()), self.p_sonuc, kart("Son editler", self.p_son), None)
        return s

    def klasor_dugmeleri(self):
        w = QWidget()
        h = satir(*[dugme(f"📂  {ad}", lambda y=y: klasor_ac(y), renk, str(y)) for ad, y, renk in
                    (("Editler", kb.VIDEOLAR, "sari"), ("Klipler", kb.KLIPLER, "mint"), ("Tüm çıktılar", kb.CIKTI, "mavi"))], None)
        h.setContentsMargins(0, 0, 0, 0)
        w.setLayout(h)
        return w

    def y_panel(self):
        e = editler()
        for n, deger in zip(self.p_sayilar, (sum(1 for x in e if x["video"]), len(self.klip_raporu()), self.kademe()[2])):
            n.setText(str(deger))
        self.p_son.clear()
        self.p_son.addItems([x["ad"] for x in e[:8]])
        self.p_sonuc.setText(kb.DURUM.get("sonuc") or "Henüz bir iş çalışmadı. 'Otomatik başlat' son "
                             f"{kb.ayarlar()['saat']} saatin kliplerini işler.")

    def klip_raporu(self):
        try:
            return json.loads((kb.KOK / "son_klipler.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    # ---------- kaynak ----------
    def s_kaynak(self):
        s, v = sayfa("Kaynak", "Kanalları tara, oyunu ya da yayın kategorisini seç; istersen link yapıştır.")
        self.k_saat = QComboBox()
        secenekler = {24: "Son 24 saat", 72: "Son 3 gün", 168: "Son 7 gün", 720: "Son 30 gün"}
        kayitli = kb.ayarlar()["saat"]
        secenekler.setdefault(kayitli, f"Son {kayitli} saat")  # Ayarlar'dan girilen ozel deger
        for saat, yazi in sorted(secenekler.items()):
            self.k_saat.addItem(yazi, saat)
        self.k_saat.setCurrentIndex(self.k_saat.findData(kayitli))
        ekle(v, satir(etiket("Geriye dönük", "soluk", False), self.k_saat,
                      dugme("Klipleri tara", lambda: self.tara("klip"), "ana"),
                      dugme("Geçmiş yayınları tara", lambda: self.tara("yayin"), "ana"), None))
        self.k_oyunlar = QTreeWidget()
        self.k_oyunlar.setHeaderLabels(["Oyun / klip (işaretlileri işler)", "Kim", "İzlenme"])
        self.k_oyunlar.setColumnWidth(0, 380)
        self.k_oyunlar.setMinimumHeight(360)
        self.k_oyunlar.setIconSize(QSize(96, 54))
        kutu = QWidget()
        self.k_yayinlar = QVBoxLayout(kutu)
        self.k_yayinlar.setContentsMargins(0, 0, 0, 0)
        self.k_yayinlar.setSpacing(14)
        self.yayin_kartlari = []
        self.k_yayin_bos = etiket("'Geçmiş yayınları tara'ya basınca yayınların burada listelenir.", "soluk")
        ekle(v, kart("Klipler", self.k_oyunlar, satir(None, dugme("Seçili oyundan edit hazırla", self.oyun_isle, "ana"))),
             kart("Geçmiş yayınlar", etiket("Bir oyuna tıkla, o bölümden edit hazırlansın.", "soluk"), self.k_yayin_bos, kutu))
        self.k_link = QPlainTextEdit()
        self.k_link.setPlaceholderText("Twitch / Kick klip linkleri, her satıra bir tane")
        self.k_link.setFixedHeight(80)
        ekle(v, kart("Elle link ekle", self.k_link, satir(None, dugme("Ekle ve edit hazırla", self.link_isle, "ana"))), None)
        return s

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
            self.k_oyunlar.clear()
            for oyun, adet, gorseller, bilgi in oyunlar:
                ust = QTreeWidgetItem([f"{oyun or 'Bilinmeyen oyun'} ({adet} klip)"])
                ust.setData(0, Qt.UserRole, oyun)
                for b in bilgi:
                    c = QTreeWidgetItem([b["baslik"], b["kim"], str(b["izlenme"] or "")])
                    c.setCheckState(0, Qt.Checked)
                    ust.addChild(c)
                    self.resim(c, b["gorsel"])
                self.k_oyunlar.addTopLevelItem(ust)
                self.resim(ust, (gorseller or [""])[0])
        if yayinlar is not None and self.imza.get("yayin") is not yayinlar:
            self.imza["yayin"] = yayinlar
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

    def oyun_isle(self):
        o = self.k_oyunlar.currentItem()
        if not o:
            return self.uyar("Önce listeden bir oyun seç.")
        ust = o.parent() or o
        secili = {i for i in range(ust.childCount()) if ust.child(i).checkState(0) == Qt.Checked}
        if not secili:
            return self.uyar("En az bir klip işaretli olmalı.")
        self.baslat(None, "", None, ust.data(0, Qt.UserRole), None, secili)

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
        s, v = sayfa("Kurgu", "Yapay zekanın kurgusunu düzenle: sıra, süre, efekt, geçiş, ekrandaki yazı ve sesler.")
        self.g_edit = QComboBox()
        self.g_edit.setMinimumWidth(360)
        self.g_edit.activated.connect(lambda _: self.kurgu_ac(self.g_edit.currentText()))
        ekle(v, satir(etiket("Edit", "soluk", False), self.g_edit, None, dugme("Yeni sürüm olarak kaydet", self.kurgu_kaydet),
                      dugme("Videoyu oluştur", self.kurgu_olustur, "ana")))
        self.g_zaman = Zaman()
        self.g_zaman.secildi.connect(self.parca_sec)
        self.g_bos = etiket("Henüz düzenlenecek edit yok. Kaynak sayfasından bir edit hazırla; parçaları burada sıralanır.", "bilgi")
        ekle(v, kart("Zaman çizgisi · düzenlemek istediğin parçaya tıkla", self.g_bos, self.g_zaman, satir(dugme("◀ Öne al", lambda: self.parca_tasi(-1)),
                                                        dugme("Geriye al ▶", lambda: self.parca_tasi(1)),
                                                        dugme("Parçayı sil", self.parca_sil, "tehlike"), None)))
        self.g_oynat = Oynatici(340)
        self.g_form = QWidget()
        f = QFormLayout(self.g_form)
        f.setContentsMargins(0, 0, 0, 0)
        self.g_alan = {}
        for ad, baslik, tur in (("bas", "Başlangıç (sn)", "sayi"), ("son", "Bitiş (sn)", "sayi"), ("yazi", "Ekrandaki yazı", "metin"),
                                ("vurus", "Efekt", "sec"), ("gecis", "Geçiş", "sec"), ("gses", "Geçiş sesi", "sec"),
                                ("vses", "Ses efekti", "sec"), ("filtre", "Filtre", "sec"), ("hiz", "Hız", "sec"),
                                ("ses", "Ses düzeyi %", "sayi"), ("tepki", "Yüz tepkisi", "kutu")):
            if tur == "sayi":
                w = QDoubleSpinBox()
                w.setRange(0, 3600)
                w.setDecimals(1)
                w.valueChanged.connect(lambda x, a=ad: self.parca_yaz(a, x))
            elif tur == "metin":
                w = QLineEdit()
                w.setMaxLength(60)
                w.textEdited.connect(lambda x, a=ad: self.parca_yaz(a, x))
            elif tur == "kutu":
                w = Anahtar()
                w.toggled.connect(lambda x, a=ad: self.parca_yaz(a, x))
            else:
                w = QComboBox()
                w.activated.connect(lambda _, a=ad, w=w: self.parca_yaz(a, w.currentData()))
            self.g_alan[ad] = w
            f.addRow(baslik, w)
        ekle(v, satir(kart("Önizleme", self.g_oynat), kart("Seçili parça", self.g_form,
                      dugme("♪ + Manuel ses efekti ekle", self.ses_ekle, "tehlike"))))
        self.g_kural = QPlainTextEdit(kb.ayarlar()["kurallar"])
        self.g_kural.setPlaceholderText("Yapay zekaya kendi sözlerinle yaz: neyi beğenirsin, neyi istemezsin?")
        self.g_kural.setFixedHeight(80)
        cipler = []
        for ad, cumle in TARZLAR:
            c = dugme(ad, ad="cip", ipucu=cumle)
            c.clicked.connect(lambda _=False, t=cumle: self.g_kural.appendPlainText(t))
            cipler.append(c)
        ekle(v, kart("Yapay zekadan ne istiyorsun? (sonraki edit bunu uygular)", satir(*cipler, None, bosluk=6), self.g_kural,
                     satir(None, dugme("İsteği kaydet", self.kural_kaydet, "ana"))), None)
        return s

    def y_kurgu(self):
        adlar = [x["ad"] for x in editler() if x["proje"]]
        self.g_edit.clear()
        self.g_edit.addItems(adlar)
        self.g_bos.setVisible(not adlar)
        self.g_form.setEnabled(bool(adlar and self.parcalar))
        if self.kurgu_adi in adlar:
            self.g_edit.setCurrentText(self.kurgu_adi)
        elif adlar:
            self.kurgu_ac(adlar[0])

    def kural_kaydet(self):
        self.ayar_yaz(kurallar=self.g_kural.toPlainText().strip())
        self.uyar("Kaydedildi. Sonraki editte yapay zeka bunu dikkate alacak.")

    def kurgu_ac(self, ad):
        self.kurgu_adi, self.secili = ad, 0
        self.parcalar = [dict(p) for p in kb.proje_oku(ad)["parcalar"]]
        self.g_edit.setCurrentText(ad)
        video = kb.VIDEOLAR / f"{ad}.mp4"
        self.g_oynat.birak()
        self.g_oynat.ac(video if video.exists() else None, basla=False)
        self.parca_sec(0)

    def secenekler(self, ad):
        if ad == "hiz":
            return [(f"{x}x", x) for x in kb.HIZLAR]
        if ad == "vurus":
            liste = [(x, x) for x in kb.VURUS_ADLARI if x not in kb.EFEKTLER] + [(e[1], k) for k, e in kb.EFEKTLER.items()]
            return liste + [(Path(x).stem, x) for x in kb.efekt_listesi()]
        if ad == "gecis":
            return [(x, x) for x in kb.GECISLER]
        if ad == "filtre":
            return [("yok", "")] + [(x, x) for x in (*kb.FILTRELER, *kb.efekt_listesi())]
        sesler = [(Path(x).stem, x) for x in kb.ses_listesi("gecis" if ad == "gses" else "vurus")]
        return [("otomatik", "oto"), ("yok", "yok")] + ([(x, x) for x in kb.GECIS_SESLERI] if ad == "gses" else []) + sesler

    def parca_sec(self, i):
        self.secili = i
        self.g_form.setEnabled(bool(self.parcalar))
        if self.parcalar:
            p = self.parcalar[i]
            varsayilan = {"hiz": 1.0, "filtre": "", "gecis": "oto", "gses": "oto", "vses": "oto", "yazi": "", "tepki": False, "ses": 100}
            for ad, w in self.g_alan.items():
                deger = p.get(ad, varsayilan.get(ad))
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

    def parca_yaz(self, ad, deger):
        if self.parcalar:
            self.parcalar[self.secili][ad] = deger
            if ad in ("bas", "son", "yazi", "vurus"):
                self.g_zaman.doldur(self.parcalar, self.secili)

    def parca_tasi(self, yon):
        i, j = self.secili, self.secili + yon
        if 0 <= j < len(self.parcalar):
            self.parcalar[i], self.parcalar[j] = self.parcalar[j], self.parcalar[i]
            self.parca_sec(j)

    def parca_sil(self):
        if len(self.parcalar) > 1:
            del self.parcalar[self.secili]
            self.parca_sec(min(self.secili, len(self.parcalar) - 1))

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
        self.parcalar[self.secili]["vses"] = goreli
        self.parca_sec(self.secili)

    # ---------- editler ----------
    def s_editler(self):
        s, v = sayfa("Editler", "Hazır videolar. Tıkla izle; dışa aktar ya da Discord'a gönder.")
        self.e_liste = QListWidget()
        self.e_liste.setViewMode(QListWidget.IconMode)
        self.e_liste.setIconSize(QSize(120, 190))
        self.e_liste.setGridSize(QSize(170, 250))
        self.e_liste.setResizeMode(QListWidget.Adjust)
        self.e_liste.setMovement(QListWidget.Static)
        self.e_liste.setWordWrap(True)
        self.e_liste.setMinimumHeight(520)
        self.e_liste.currentItemChanged.connect(lambda o, _: o and self.e_oynat.ac(o.data(Qt.UserRole)))
        self.e_liste.setContextMenuPolicy(Qt.CustomContextMenu)
        self.e_liste.customContextMenuRequested.connect(self.edit_menusu)
        self.e_oynat = Oynatici(440)
        self.e_bilgi = etiket("", "soluk")
        ekle(v, satir(kart("Videolar", self.e_liste), kart("İzle", self.e_oynat,
                      satir(dugme("Dışa aktar", self.disa_aktar), dugme("Kurguda aç", self.kurguda_ac),
                            dugme("Sil", self.edit_sil, "tehlike")), dugme("Discord'a gönder", self.gonder, "ana"), self.e_bilgi)))
        ekle(v, self.klasor_dugmeleri(), None)
        return s

    def y_editler(self):
        self.e_liste.clear()
        for x in editler():
            if x["video"]:
                o = QListWidgetItem(QIcon(kapak(x["video"])), x["ad"])
                o.setData(Qt.UserRole, str(x["video"]))
                self.e_liste.addItem(o)

    def edit_sec(self, ad):
        for o in self.e_liste.findItems(ad, Qt.MatchExactly):
            self.e_liste.setCurrentItem(o)

    def secili_video(self):
        o = self.e_liste.currentItem()
        if not o:
            self.uyar("Önce bir video seç.")
            return None
        return Path(o.data(Qt.UserRole))

    def edit_menusu(self, yer):
        m = QMenu(self)
        for ad, f in (("Kurguda aç", self.kurguda_ac), ("Dışa aktar", self.disa_aktar), ("Discord'a gönder", self.gonder),
                      ("Klasörde göster", lambda: klasor_ac(kb.VIDEOLAR)), ("Sil", self.edit_sil)):
            m.addAction(ad, f)
        m.exec(self.e_liste.mapToGlobal(yer))

    def disa_aktar(self):
        p = self.secili_video()
        if p:
            hedef, _ = QFileDialog.getSaveFileName(self, "Dışa aktar", str(Path.home() / "Desktop" / p.name), "MP4 video (*.mp4)")
            if hedef and Path(hedef).resolve() != p.resolve():
                try:
                    shutil.copy(p, hedef)
                    self.e_bilgi.setText(f"Kaydedildi: {hedef}")
                except OSError as h:
                    self.uyar(f"Kaydedilemedi: {h}")

    def kurguda_ac(self):
        p = self.secili_video()
        if p:
            self.kurgu_adi = p.stem
            self.git("kurgu")
            self.kurgu_ac(p.stem)

    def edit_sil(self):
        p = self.secili_video()
        if p and self.sor(f"'{p.stem}' kalıcı olarak silinsin mi?"):
            self.e_oynat.birak()
            self.g_oynat.birak()
            try:
                for dosya in (p, kb.KOK / "editler" / f"{p.stem}.json"):
                    dosya.unlink(missing_ok=True)
            except OSError as h:
                self.uyar(f"Silinemedi: {h}")
            self.y_editler()

    def gonder(self):
        p = self.secili_video()
        if not p:
            return
        a = kb.ayarlar()
        if not (a["discord_token"] and a["hedef_kanal"].isdigit()):
            return self.uyar("Discord ayarlı değil. Ayarlar > Discord'dan bot anahtarını ve hedef kanalı gir.")
        if not self.sor(f"'{p.stem}' Discord kanalına gönderilsin mi?"):
            return
        self.e_bilgi.setText("Gönderiliyor…")
        self.isci(lambda: kb.discorda_gonder(a, p, "Edit hazır"), lambda ok, h: self.e_bilgi.setText(
            "Discord'a gönderildi." if ok else "Gönderilemedi: bot anahtarını, kanal ID'sini ve dosya boyutunu kontrol et."))

    # ---------- zeka ----------
    def kademe(self):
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
        s, v = sayfa("Zeka", "Hangi modeller çalışıyor ve bu bilgisayara hangisi uyuyor.")
        ram = yz.ram_gb()[0]
        for baslik, metin in (("Konuşma tanıma", "Whisper large-v3-turbo (NVIDIA) ya da small (işlemci). Türkçe konuşmayı yazıya döker."),
                              ("Ses olayları", "YAMNet: gülme ve bağırma anlarını bulur."),
                              ("Karar veren model", f"{self.kademe()[1]} · yaklaşık {self.kademe()[2]} GB. Kareleri, konuşmayı ve sohbeti "
                                                    f"birlikte değerlendirir. Bilgisayar belleği: {ram:.0f} GB.")):
            ekle(v, kart(baslik, etiket(metin, "soluk")))
        self.z_durum = etiket("", "bilgi")
        self.z_bar = QProgressBar()
        ekle(v, self.z_durum, self.z_bar, satir(dugme("Eksik dosyaları indir", self.model_indir, "ana"),
                                               dugme("Zevkini anlat", lambda: self.git("kurgu")), None), None)
        return s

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
        ("Genel", (("saat", "Kaç saat geriye taransın"), ("en_uzun", "En uzun video (sn)"), ("klip_parca", "Bir klipten en çok (sn)"),
                   ("otomatik", "Yayın bitince kendiliğinden edit"), ("kurallar", "Yapay zekaya kurallar"))),
        ("Kanal ve marka", (("kanal_adi", "Kanal adı"), ("twitch", "Twitch kullanıcı adı"), ("kick", "Kick kullanıcı adı"),
                            ("kamera", "Kamera kutusu (x,y,en,boy)"), ("rozet_yeri", "Logo yeri"), ("hareketli_banner", "Video sonunda hareketli banner"))),
        ("Discord", (("discord_token", "Bot anahtarı (kendin yapıştır, kimseyle paylaşma)"), ("kaynak_kanal", "Klip kanalı ID"),
                     ("hedef_kanal", "Editlerin gideceği kanal ID"), ("oto_gonder", "Editleri otomatik gönder"), ("boyut_mb", "Dosya sınırı (MB)"))),
        ("Video çıktısı", (("bicim", "Biçim"), ("muzik", "Müzik"), ("muzik_ses", "Müzik düzeyi"), ("gecis", "Geçişler"),
                           ("gecis_sesi", "Geçiş sesi"), ("vurus_sesi", "Vuruş sesi"), ("fragman", "Başta kısa fragman"),
                           ("sohbet_goster", "Sohbet mesajlarını göster"), ("kanca_yazi", "Açılış yazısı"))),
    )

    def s_ayarlar(self):
        s = QWidget()
        s.setObjectName("sayfa")
        v = QVBoxLayout(s)
        v.setContentsMargins(24, 16, 24, 16)
        ekle(v, etiket("Ayarlar", "baslik"), etiket("Değişiklikler 'Kaydet' ile geçerli olur.", "soluk"))
        sekmeler = self.sekmeler = QTabWidget()
        self.ay = {}
        a = kb.ayarlar()
        for baslik, alanlar in self.AYARLAR:
            w = QWidget()
            f = QFormLayout(w)
            f.setVerticalSpacing(12)
            f.setRowWrapPolicy(QFormLayout.WrapLongRows)
            for ad, yazi in alanlar:
                eski = kb.VARSAYILAN[ad]
                if ad in ("rozet_yeri", "bicim"):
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
                f.addRow(yazi, g)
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
        ekle(v, satir(None, dugme("Discord bağlantısını sına", self.sina), dugme("Kaydet", self.ayar_formu_kaydet, "ana")))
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
        d.resize(720, 500)
        adimlar = [
            ("KlipBot'a hoş geldin", "KlipBot yayınlarını ve kliplerini izler, en iyi anları seçer, dikey kısa videolar hazırlar."),
            ("Nasıl çalışır", "1. Topla: Twitch ve Kick klipleri, geçmiş yayınlar, elle linkler.\n2. Anla: sesi dinler, kareleri ve sohbeti inceler.\n"
                              "3. Kurgula: 3 farklı edit hazırlar.\n4. Teslim: Discord'a gönderir ya da masaüstündeki KlipBot klasörüne koyar."),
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

        def git(yon):
            i = yigin.currentIndex() + yon
            if i >= yigin.count():
                if all(x.text().strip().replace("_", "").replace("-", "").isalnum() for x in (tw, kk)):
                    self.ayar_yaz(twitch=tw.text().strip(), kick=kk.text().strip(), asistan_goruldu=True)
                    return d.accept()
                return self.uyar("Kanal adları yalnız harf, rakam, _ ve - içerebilir.")
            yigin.setCurrentIndex(max(0, i))
            say.setText(f"{yigin.currentIndex() + 1} / {yigin.count()}")
            ileri.setText("Bitir" if yigin.currentIndex() == yigin.count() - 1 else "İleri →")
        ileri = dugme("İleri →", lambda: git(1), "ana")
        v = QVBoxLayout(d)
        v.setContentsMargins(28, 24, 28, 20)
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
        self.asama.setText(("Duraklatıldı" if d.get("duraklat") else kb.ADIMLAR[d["adim"]][0]) if aktif else "Hazır")
        self.detay.setText(d["detay"] if aktif else d.get("sonuc") or d.get("model", ""))
        self.ilerleme.setValue(d["yuzde"])
        for w in (self.ilerleme, self.dur_tusu, self.iptal_tusu):
            w.setVisible(aktif)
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

    def menu_olcekle(self):
        boy = 52 if self.height() >= 640 else 38
        for d in getattr(self, "navlar", {}).values():
            d.setFixedHeight(boy)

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
