"""KlipBot: yerel Windows penceresi (Qt). Motor klipbot.py'de."""
import json, os, shutil, sys, threading, time, traceback
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize, Signal, QAbstractNativeEventFilter
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import *

import klipbot as kb
import yz
import canli
import guncelle
from ui import *

KILIT = threading.Lock()
SAYFALAR = [("canli", "Canlı"), ("panel", "Panel"), ("kaynak", "Kaynak"), ("analiz", "Analiz"), ("kurgu", "Kurgu"),
            ("editler", "Editler"), ("zeka", "Zeka"), ("ayarlar", "Ayarlar"), ("gecmis", "Geçmiş"), ("kurulum", "Kurulum")]
KLIP_KLASORU = kb.CANLI
TARZLAR = [("Komik anlar", "Komik tepkileri ve gülmeleri öne al."), ("Aksiyon", "Çatışma ve gergin anları öne al."),
           ("Fail", "Komik ölümleri ve hataları öne al."), ("Sohbet", "Yayıncının chatle atışmalarını öne al."),
           ("Kısa ve hızlı", "Uzun bekleyişleri at, sadece vuruş anını al."), ("Sakin anları at", "Sessiz ve sıradan anlara düşük puan ver.")]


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


class Kisayol(QAbstractNativeEventFilter):
    """Windows genel kisayolu: oyun ondeyken de calisir."""

    def __init__(self, is_):
        super().__init__()
        self.is_ = is_

    def kur(self, tus):  # tus: "F9"
        if os.name != "nt":
            return False
        import ctypes
        u = ctypes.windll.user32
        u.UnregisterHotKey(None, 1)
        return bool(u.RegisterHotKey(None, 1, 0x4000, 0x6F + int(tus[1:])))  # MOD_NOREPEAT, VK_F1 = 0x70

    def nativeEventFilter(self, tur, ileti):
        if os.name == "nt" and tur == b"windows_generic_MSG":
            from ctypes import wintypes
            m = wintypes.MSG.from_address(int(ileti))
            if m.message == 0x0312 and m.wParam == 1:
                self.is_()
        return False, 0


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
    kisayol_basildi = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("KlipBot")
        self.setWindowIcon(QIcon(str(kb.KOK / "klipbot.ico")))
        ekran = QApplication.primaryScreen().availableGeometry()  # Windows %125-150 olcekte ekran "kucuk"tur
        self.setMinimumSize(min(900, ekran.width() - 40), min(520, ekran.height() - 60))
        self.resize(min(1360, ekran.width() - 80), min(860, ekran.height() - 80))
        self.move(ekran.center() - self.rect().center())
        self.isci = Isci()
        self.kayitci = canli.Kayitci(kb.KOK / "calisma" / "canli")
        self.parcalar, self.secili, self.kurgu_adi = [], 0, None
        self.imza = {}  # degismeyen listeleri yeniden cizmemek icin

        orta = QWidget()
        h = QHBoxLayout(orta)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        yan = QFrame()
        yan.setObjectName("yan")
        yan.setFixedWidth(88)
        yv = QVBoxLayout(yan)
        yv.setContentsMargins(8, 8, 8, 4)
        yv.setSpacing(0)
        lg = QLabel()
        lg.setPixmap(logo(36))
        yv.addWidget(lg, 0, Qt.AlignHCenter)
        self.yigin = QStackedWidget()
        self.navlar = {}
        grup = QButtonGroup(self)
        for ad, baslik in SAYFALAR:
            d = QToolButton()
            d.setText(baslik)
            d.setIcon(ikon(ad, "#b9a8ff"))
            d.setIconSize(QSize(20, 20))
            d.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            d.setCheckable(True)
            d.setCursor(Qt.PointingHandCursor)
            d.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            d.clicked.connect(lambda _=False, a=ad: self.git(a))
            grup.addButton(d)
            yv.addWidget(d)
            self.navlar[ad] = d
        yv.addStretch(1)
        yan.setStyleSheet("QToolButton{background:transparent;border:0;border-radius:10px;padding:2px;font-size:11px;color:#9aa3b8}"
                          "QToolButton:hover{background:#1d2132}QToolButton:checked{background:#2a2350;color:#eef0f8}")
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

        self.kisayol_basildi.connect(self.canli_kaydet)
        self.kisayol = Kisayol(self.kisayol_basildi.emit)
        QApplication.instance().installNativeEventFilter(self.kisayol)
        self.kisayol_kur()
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
          ("Klipler klasörünü aç", lambda: klasor_ac(kb.KLIPLER)), ("Canlı klipler klasörü", lambda: klasor_ac(KLIP_KLASORU)), None, ("Çıkış", self.close, "Ctrl+Q"))
        m("Düzenle", ("Ayarlar", lambda: self.git("ayarlar"), "Ctrl+,"), ("Kurgu", lambda: self.git("kurgu")))
        m("Görünüm", *[(b, lambda a=a: self.git(a), f"Ctrl+{(i + 1) % 10}") for i, (a, b) in enumerate(SAYFALAR)],
          None, ("Tam ekran", lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen(), "F11"))
        m("Yapay zeka", ("Otomatik başlat", self.otomatik_edit), ("Duraklat / devam et", self.duraklat),
          ("İptal et", self.iptal), None, ("Modeller", lambda: self.git("zeka")))
        m("Araçlar", ("Canlı yayını izle", lambda: self.git("canli")), ("Günlük dosyasını aç", self.gunluk_ac),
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
        if kb.DURUM["aktif"] or self.kayitci.durum != "kapali":
            return self.uyar("Önce süren işi ve canlı izlemeyi durdur.")
        if self.sor("İndirilen geçici dosyalar silinsin mi? Editler ve kaydedilen klipler kalır."):
            shutil.rmtree(kb.KOK / "calisma", ignore_errors=True)

    # ---------- canli ----------
    def s_canli(self):
        s, v = sayfa("Canlı yayın", "Yayını arka planda arabelleğe alır; kısayola basınca son saniyeleri bilgisayara kaydeder.")
        a = kb.ayarlar()
        self.c_platform = QComboBox()
        self.c_platform.addItems(["Twitch", "Kick"])
        self.c_izle = dugme("Yayını izlemeye başla", self.canli_izle, "ana")
        self.c_durum = etiket("Kapalı", "rozet", False)
        self.c_sure = QComboBox()
        self.c_sure.addItems(["30 sn", "45 sn", "60 sn", "90 sn"])
        self.c_sure.setCurrentText(f"{a.get('canli_sure', 45)} sn")
        self.c_tus = QComboBox()
        self.c_tus.addItems([f"F{i}" for i in range(1, 13)])
        self.c_tus.setCurrentText(a.get("canli_tus", "F9"))
        self.c_tus.currentTextChanged.connect(lambda t: (self.ayar_yaz(canli_tus=t), self.kisayol_kur()))
        self.c_sure.currentTextChanged.connect(lambda t: self.ayar_yaz(canli_sure=int(t.split()[0])))
        self.c_kaydet = dugme("Son 45 saniyeyi kaydet", self.canli_kaydet, "ana")
        self.c_arabellek = QProgressBar()
        self.c_arabellek.setRange(0, canli.ADET * canli.PARCA)
        self.c_bilgi = etiket("", "soluk")
        self.c_kare = QLabel("Yayın açılınca görüntü burada")
        self.c_kare.setAlignment(Qt.AlignCenter)
        self.c_kare.setMinimumHeight(270)
        self.c_kare.setStyleSheet("background:#0b0d13;border-radius:10px;color:#9aa3b8")
        self.c_liste = QListWidget()
        self.c_liste.itemDoubleClicked.connect(lambda o: self.c_oynat.ac(o.data(Qt.UserRole)))
        self.c_oynat = Oynatici(220)
        ekle(v, satir(self.c_platform, self.c_izle, self.c_durum, None, etiket("Süre", "soluk", False), self.c_sure,
                      etiket("Kısayol", "soluk", False), self.c_tus))
        ekle(v, satir(kart("Önizleme", self.c_kare, self.c_arabellek, self.c_bilgi, self.c_kaydet),
                      kart("Kaydedilen klipler (çift tıkla izle)", self.c_liste, self.c_oynat,
                           dugme("Klasörü aç", lambda: klasor_ac(KLIP_KLASORU)))))
        ekle(v, etiket("Kısayol oyun öndeyken de çalışır, ama yalnız KlipBot'un açık olduğu bu bilgisayarda. "
                       "İnternetten izlenen yayın birkaç saniye geriden gelir.", "bilgi"), None)
        self._kare_an, self._kare_suruyor = 0, False
        return s

    def y_canli(self):
        self.c_liste.clear()
        for p in sorted(KLIP_KLASORU.glob("*.mp4"), reverse=True)[:100]:
            o = QListWidgetItem(p.stem)
            o.setData(Qt.UserRole, str(p))
            self.c_liste.addItem(o)

    def kisayol_kur(self):
        tus = kb.ayarlar().get("canli_tus", "F9")
        if os.name == "nt" and not self.kisayol.kur(tus):
            self.c_bilgi.setText(f"{tus} başka bir programda kullanılıyor; başka bir kısayol seç.")

    def canli_izle(self):
        if self.kayitci.durum != "kapali":
            return self.kayitci.durdur()
        a, p = kb.ayarlar(), self.c_platform.currentText()
        self.kayitci.baslat(lambda: canli.adres(a, p))

    def canli_kaydet(self):
        if self.kayitci.durum == "kapali" and not self.kayitci.parcalar():
            self.c_bilgi.setText("Önce yayını izlemeye başla.")
            return
        sn = int(self.c_sure.currentText().split()[0])

        def bitti(yol, hata):
            self.c_bilgi.setText(f"Kaydedilemedi: {hata}" if hata else f"Kaydedildi: {yol.name}")
            QApplication.beep()
            self.y_canli()
        self.isci(lambda: self.kayitci.kaydet(sn, KLIP_KLASORU), bitti)

    def canli_tik(self):
        d = self.kayitci.yokla()
        self.c_durum.setText({"kapali": "Kapalı", "baglaniyor": "Bağlanıyor…", "izliyor": "● İzleniyor"}[d])
        self.c_durum.setStyleSheet(f"color:{MINT if d == 'izliyor' else SOLUK}")
        self.c_izle.setText("Yayını izlemeye başla" if d == "kapali" else "İzlemeyi durdur")
        parcalar = self.kayitci.parcalar() if d == "izliyor" else []
        self.c_arabellek.setValue(len(parcalar) * canli.PARCA)
        self.c_kaydet.setText(f"Son {self.c_sure.currentText().split()[0]} saniyeyi kaydet ({self.c_tus.currentText()})")
        if self.kayitci.hata:
            self.c_bilgi.setText(self.kayitci.hata)
            self.kayitci.hata = ""
        if parcalar and self.yigin.currentIndex() == 0 and not self._kare_suruyor and time.time() - self._kare_an > 3:
            self._kare_an, self._kare_suruyor = time.time(), True

            def bitti(p, hata):
                self._kare_suruyor = False
                if p and not p.isNull():
                    self.c_kare.setPixmap(p.scaled(self.c_kare.width(), 270, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            # QPixmap arka planda uretilmesin: kare dosyaya yazilir, ana is parcaciginda okunur
            kare = self.kayitci.klasor / "kare.jpg"
            son = parcalar[-1]
            self.isci(lambda: kb.calistir(["ffmpeg", "-v", "error", "-y", "-i", son, "-frames:v", "1", "-vf", "scale=640:-2", kare]),
                      lambda _, h: bitti(None if h else QPixmap(str(kare)), h))

    # ---------- panel ----------
    def s_panel(self):
        s, v = sayfa("Panel", "Tek tuşla: klipleri topla, en iyileri seç, 3 farklı edit hazırla.")
        self.p_sayilar = [etiket("0", "baslik") for _ in range(4)]
        ekle(v, satir(*[kart("", n, etiket(a, "soluk")) for n, a in zip(self.p_sayilar,
                    ("hazır video", "son işlenen klip", "canlı klip", "yapay zeka kademesi (GB indirme)"))]))
        self.p_sonuc = etiket("", "bilgi")
        self.p_otomatik = QCheckBox("Yayın bitince kendiliğinden edit hazırla")
        self.p_otomatik.setChecked(kb.ayarlar()["otomatik"])
        self.p_otomatik.toggled.connect(lambda x: self.ayar_yaz(otomatik=x))
        ekle(v, kart("Hızlı başlat", satir(dugme("Otomatik başlat", self.otomatik_edit, "ana"),
                                          dugme("Klip ve yayın seçerek başlat", lambda: self.git("kaynak")),
                                          dugme("Canlı yayını izle", lambda: self.git("canli")), None), self.p_otomatik))
        self.p_son = QListWidget()
        self.p_son.itemDoubleClicked.connect(lambda o: (self.git("editler"), self.edit_sec(o.text())))
        ekle(v, kart("Çıktı klasörleri", self.klasor_dugmeleri()), self.p_sonuc, kart("Son editler", self.p_son), None)
        return s

    def klasor_dugmeleri(self):
        w = QWidget()
        h = satir(*[dugme(f"📂  {ad}", lambda y=y: klasor_ac(y), ipucu=str(y)) for ad, y in
                    (("Editler", kb.VIDEOLAR), ("Klipler", kb.KLIPLER), ("Canlı klipler", KLIP_KLASORU), ("Tüm çıktılar", kb.CIKTI))], None)
        h.setContentsMargins(0, 0, 0, 0)
        w.setLayout(h)
        return w

    def y_panel(self):
        e = editler()
        for n, deger in zip(self.p_sayilar, (sum(1 for x in e if x["video"]), len(self.klip_raporu()),
                                             len(list(KLIP_KLASORU.glob("*.mp4"))), self.kademe()[2])):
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
        self.k_saat = QSpinBox()
        self.k_saat.setRange(1, 720)
        self.k_saat.setValue(kb.ayarlar()["saat"])
        self.k_saat.setSuffix(" saat")
        ekle(v, satir(etiket("Geriye dönük", "soluk", False), self.k_saat,
                      dugme("Klipleri tara", lambda: self.tara("klip"), "ana"),
                      dugme("Geçmiş yayınları tara", lambda: self.tara("yayin"), "ana"), None))
        self.k_oyunlar = QTreeWidget()
        self.k_oyunlar.setHeaderLabels(["Oyun / klip (işaretlileri işler)", "Kim", "İzlenme"])
        self.k_oyunlar.setColumnWidth(0, 380)
        self.k_oyunlar.setMinimumHeight(360)
        self.k_oyunlar.setIconSize(QSize(96, 54))
        self.k_yayinlar = QTreeWidget()
        self.k_yayinlar.setHeaderLabels(["Yayın / kategori (çift tıkla işle)", "Süre"])
        self.k_yayinlar.setColumnWidth(0, 500)
        self.k_yayinlar.setMinimumHeight(460)
        self.k_yayinlar.setIconSize(QSize(112, 63))
        self.k_yayinlar.itemDoubleClicked.connect(self.yayin_secildi)
        ekle(v, kart("Klipler", self.k_oyunlar, satir(None, dugme("Seçili oyundan edit hazırla", self.oyun_isle, "ana"))),
             kart("Geçmiş yayınlar", self.k_yayinlar))
        self.k_link = QPlainTextEdit()
        self.k_link.setPlaceholderText("Twitch / Kick klip linkleri, her satıra bir tane")
        self.k_link.setFixedHeight(80)
        ekle(v, kart("Elle link ekle", self.k_link, satir(None, dugme("Ekle ve edit hazırla", self.link_isle, "ana"))), None)
        return s

    def tara(self, ne):
        self.ayar_yaz(saat=self.k_saat.value())
        self.baslat(self.k_saat.value(), ne, is_=kb.oyunlari_tara, git=None)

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
            self.k_yayinlar.clear()
            for i, y in enumerate(yayinlar):
                ust = QTreeWidgetItem([f"{y['kaynak']} · {y['baslik']}", f"{y['sure'] // 60} dk"])
                for kat, sn in y["kategoriler"]:
                    c = QTreeWidgetItem([kat, f"{sn // 60} dk"])
                    c.setData(0, Qt.UserRole, (i, kat))
                    ust.addChild(c)
                self.k_yayinlar.addTopLevelItem(ust)
                self.resim(ust, y["gorsel"])
            self.k_yayinlar.expandToDepth(0)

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

    def yayin_secildi(self, o, _=0):
        if o.data(0, Qt.UserRole):
            self.baslat(None, "", None, None, o.data(0, Qt.UserRole))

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
        self.a_oynat = Oynatici(300, sessiz=True)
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
            renk = "#2a2350" if d["aktif"] and i == d["adim"] else "#17352c" if d["aktif"] and i < d["adim"] else "#232738"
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
                w = QCheckBox()
                w.toggled.connect(lambda x, a=ad: self.parca_yaz(a, x))
            else:
                w = QComboBox()
                w.activated.connect(lambda _, a=ad, w=w: self.parca_yaz(a, w.currentData()))
            self.g_alan[ad] = w
            f.addRow(baslik, w)
        ekle(v, satir(kart("Önizleme", self.g_oynat), kart("Seçili parça", self.g_form,
                      dugme("♪ + Manuel ses efekti ekle", self.ses_ekle, "tehlike"))))
        self.g_zaman = Zaman()
        self.g_zaman.secildi.connect(self.parca_sec)
        ekle(v, kart("Zaman çizgisi", self.g_zaman, satir(dugme("◀ Öne al", lambda: self.parca_tasi(-1)),
                                                        dugme("Geriye al ▶", lambda: self.parca_tasi(1)),
                                                        dugme("Parçayı sil", self.parca_sil, "tehlike"), None)))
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
        ("Efektler", (("efekt", "Efektler açık"), ("kamera_zoom", "Yayıncıya yakınlaşma"), ("yuz_tepkisi", "Yüz tepkisi"))),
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
            izgara = QGridLayout() if baslik == "Efektler" else None
            alanlar = list(alanlar)
            if baslik == "Efektler":
                alanlar += [(k, k[3:].capitalize() if k[3:] not in kb.EFEKTLER else kb.EFEKTLER[k[3:]][1])
                            for k in kb.VARSAYILAN if k.startswith("fx_")]
            for ad, yazi in alanlar:
                eski = kb.VARSAYILAN[ad]
                if ad in ("rozet_yeri", "bicim"):
                    g = QComboBox()
                    g.addItems(list(kb.ROZET_YERLERI) if ad == "rozet_yeri" else ["dikey", "yatay"])
                    g.setCurrentText(a[ad])
                elif isinstance(eski, bool):
                    g = QCheckBox()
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
                if izgara and ad.startswith("fx_"):  # onlarca kutu: uc sutun
                    g.setText(yazi)
                    n = izgara.count()
                    izgara.addWidget(g, n // 3, n % 3)
                else:
                    f.addRow(yazi, g)
            if izgara:
                f.addRow(izgara)
            sekmeler.addTab(self.kaydirmali(w), baslik)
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

    def kaydirmali(self, w):
        k = QScrollArea()
        k.setWidgetResizable(True)
        w.setObjectName("sayfa")
        k.setWidget(w)
        return k

    def s_guncelleme(self):
        w = QWidget()
        v = QVBoxLayout(w)
        oto = QCheckBox("Açılışta güncellemeleri kendiliğinden al")
        oto.setChecked(kb.ayarlar().get("oto_guncelle", True))
        oto.toggled.connect(lambda x: self.ayar_yaz(oto_guncelle=x))
        self.u_durum = etiket("Henüz denetlenmedi.", "bilgi")
        ekle(v, etiket("KlipBot 2.0", "altbaslik"), oto,
             satir(dugme("Güncellemeleri denetle", self.guncelleme_denetle, "ana"), None), self.u_durum, None)
        return w

    def guncelleme_denetle(self, sessiz=False):
        self.u_durum.setText("Denetleniyor…")

        def bitti(yeni, hata):
            if hata:
                self.u_durum.setText(f"Güncelleme alınamadı: {hata}")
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
                              "3. Kurgula: 3 farklı edit hazırlar.\n4. Canlı klip: yayındayken kısayolla son saniyeleri kaydeder.\n"
                              "5. Teslim: Discord'a gönderir ya da masaüstündeki KlipBot klasörüne koyar."),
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
        self.canli_tik()
        self.kaynak_tik()
        self.analiz_tik()
        if self.imza.get("aktif") and not aktif:  # is bitti: acik sayfa tazelensin
            yenile = getattr(self, "y_" + SAYFALAR[self.yigin.currentIndex()][0], None)
            if yenile:
                yenile()
        self.imza["aktif"] = aktif

    def closeEvent(self, olay):
        if kb.DURUM["aktif"] and not self.sor("Bir iş sürüyor. Yine de kapatılsın mı?"):
            return olay.ignore()
        kb.DURUM["iptal"] = True
        self.kayitci.durdur()
        olay.accept()


def main():
    if sys.stdout is None:  # pythonw: kutuphanelerin yazdiklari patlamasin
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    uygulama = QApplication(sys.argv)
    uygulama.setStyle("Fusion")
    uygulama.setStyleSheet(STIL)
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("KlipBot.Studyo")  # gorev cubugu ikonu
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW(None, False, "KlipBotTekKopya")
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
    sys.exit(uygulama.exec())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        kb.log(traceback.format_exc())
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, traceback.format_exc()[-900:], "KlipBot açılamadı", 0x10)
        raise
