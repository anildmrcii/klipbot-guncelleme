"""Tema ve ortak parcalar: renkler, ikonlar, kart, video oynatici."""
import time
from pathlib import Path

from PySide6.QtCore import Qt, QByteArray, QUrl, QSize, QRectF
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QFont
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QWidget, QSlider, QScrollArea, QSizePolicy, QCheckBox)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

import klipbot as kb

MOR, MINT, SARI, MAVI, KIRMIZI, SOLUK = "#7c5cff", "#3ddc97", "#ffcf4d", "#53c7ff", "#ff5a6e", "#aeb0d6"

STIL = """
* { font-family: "Segoe UI", "Inter", sans-serif; font-size: 13px; color: #eef0f8; outline: 0; }
QMainWindow, QDialog, QScrollArea, #sayfa { background: #0d0b1c; border: 0; }
QMenuBar { background: #151130; border-bottom: 1px solid #322a6b; padding: 2px; }
QMenuBar::item { padding: 5px 11px; border-radius: 6px; background: transparent; }
QMenuBar::item:selected, QMenu::item:selected { background: #3a3275; }
QMenu { background: #1a163a; border: 1px solid #3a3275; padding: 6px; }
QMenu::item { padding: 7px 28px 7px 14px; border-radius: 6px; }
#yan { background: #151130; border-right: 1px solid #322a6b; }
#yan QPushButton { background: transparent; border: 0; border-radius: 12px; padding: 7px 2px; font-size: 11px; color: #aeb0d6; }
#yan QPushButton:hover { background: #231d4a; }
#yan QPushButton:checked { background: #3b2a8c; color: #eef0f8; }
#ust { background: #151130; border-bottom: 1px solid #322a6b; }
#kart { background: #1a163a; border: 1px solid #322a6b; border-radius: 18px; }
#baslik { font-size: 28px; font-weight: 700; }
#altbaslik { font-size: 17px; font-weight: 600; }
#soluk { color: #aeb0d6; }
#bilgi { background: #151d30; border: 1px solid #24406b; border-radius: 10px; padding: 10px 12px; color: #c3c9db; }
#rozet { background: #272150; border-radius: 10px; padding: 4px 10px; font-weight: 600; }
QPushButton { background: #12233f; border: 2px solid #2f6fa8; border-radius: 12px; padding: 9px 18px; font-weight: 700; color: #bfeaff; }
QPushButton:hover { border-color: #53c7ff; background: #173055; }
QPushButton#ana { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #7c3aed,stop:1 #d6336c); border-color: transparent; color: #ffffff; }
QPushButton#ana:hover { border-color: #ffffff; }
QPushButton#sari { background: #ffcf4d; border-color: #ffcf4d; color: #241a00; }
QPushButton#mint { background: #3ddc97; border-color: #3ddc97; color: #032417; }
QPushButton#mavi { background: #53c7ff; border-color: #53c7ff; color: #04202f; }
QPushButton#sari:hover, QPushButton#mint:hover, QPushButton#mavi:hover { border-color: #ffffff; }
QPushButton#tehlike { background: #4a1c33; border-color: #ff5a6e; color: #ffc2cb; }
QPushButton:disabled { color: #6f6b96; background: #1c1838; border-color: #2d2660; }
QPushButton#cip { border-radius: 16px; padding: 6px 14px; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit { background: #0d0b1c; border: 1px solid #3a3275; border-radius: 8px; padding: 6px 9px; selection-background-color: #7c5cff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus { border-color: #7c5cff; }
QComboBox QAbstractItemView { background: #1a163a; border: 1px solid #3a3275; selection-background-color: #3b2a8c; }
QCheckBox#cip { background: #17132f; border: 2px solid #4a4580; border-radius: 12px; padding: 9px 12px; color: #9a97b8; }
QCheckBox#cip:hover { border-color: #b9a8ff; }
QCheckBox#cip:focus { border-color: #ffcf4d; }
QCheckBox#cip:checked { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #6d3fe0,stop:1 #b0348a); border-color: #b9a8ff; color: #ffffff; font-weight: 700; }
QCheckBox#cip::indicator { width: 0; height: 0; }
QListWidget, QTableWidget, QTreeWidget { background: #151130; border: 1px solid #322a6b; border-radius: 10px; gridline-color: #272150; alternate-background-color: #1a163a; }
QListWidget::item, QTreeWidget::item { padding: 6px; }
QListWidget::item:selected, QTableWidget::item:selected, QTreeWidget::item:selected { background: #3b2a8c; }
QHeaderView::section { background: #151130; color: #aeb0d6; border: 0; border-bottom: 1px solid #322a6b; padding: 7px; }
QTabWidget::pane { border: 0; }
QTabBar::tab { background: #1a163a; border-radius: 12px; padding: 9px 18px; margin-right: 8px; margin-bottom: 8px; color: #aeb0d6; font-weight: 700; }
QTabBar::tab:selected { color: #ffffff; background: #6d3fe0; }
QProgressBar { background: #272150; border: 0; border-radius: 5px; max-height: 10px; text-align: center; color: transparent; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #53c7ff,stop:1 #d6336c); border-radius: 5px; }
QSlider::groove:horizontal { height: 4px; background: #3a3275; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #b9a8ff; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #3a3275; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QToolTip { background: #1a163a; border: 1px solid #3a3275; }
"""

_IKONLAR = {
    "oynat": '<path d="M7 4l13 8-13 8z"/>',
    "duraklat": '<path d="M8 5v14M16 5v14"/>',
    "ses": '<path d="M4 9v6h4l5 4V5L8 9zM16.5 9a4 4 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11"/>',
    "sessiz": '<path d="M4 9v6h4l5 4V5L8 9zM16 9l6 6M22 9l-6 6"/>',
    "panel": '<rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="5" rx="2"/><rect x="13" y="10" width="8" height="11" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/>',
    "kaynak": '<path d="M12 3v11M7 10l5 5 5-5M4 17v3h16v-3"/>',
    "analiz": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
    "kurgu": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M8.5 8 20 19M8.5 16 20 5"/>',
    "editler": '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M10 9l5 3-5 3z"/>',
    "zeka": '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z"/><path d="M19 17v4M17 19h4"/>',
    "ayarlar": '<path d="M4 6h10M18 6h2M4 12h2M10 12h10M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    "gecmis": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>',
    "kurulum": '<path d="M14 4a5 5 0 0 0-6 6l-5 7 4 4 7-5a5 5 0 0 0 6-6l-3 3-4-4z"/>',
}


def ikon(ad, renk=SOLUK, boy=44):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{renk}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{_IKONLAR[ad]}</svg>')
    p = QPixmap(boy, boy)
    p.fill(Qt.transparent)
    r = QPainter(p)
    QSvgRenderer(QByteArray(svg.encode())).render(r)
    r.end()
    return QIcon(p)


def kutu_ikon(ad, renk, boy=64):
    """Renkli yuvarlak kutu icinde koyu ikon (sol menu)."""
    p = QPixmap(boy, boy)
    p.fill(Qt.transparent)
    r = QPainter(p)
    r.setRenderHint(QPainter.Antialiasing)
    r.setPen(Qt.NoPen)
    r.setBrush(QColor(renk))
    r.drawRoundedRect(QRectF(0, 0, boy, boy), boy * .28, boy * .28)
    ic = int(boy * .64)
    r.drawPixmap((boy - ic) // 2, (boy - ic) // 2, ikon(ad, "#0d0b1c", ic).pixmap(ic, ic))
    r.end()
    q = QIcon(p)
    q.addPixmap(p, QIcon.Normal, QIcon.On)
    return q


class Anahtar(QCheckBox):
    """Ac/kapa dugmesi: topuz saga/sola gecer, ustunde ACIK / KAPALI yazar."""
    EN, BOY = 104, 34

    def __init__(self, yazi=""):
        super().__init__(yazi)
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        en = self.EN + (self.fontMetrics().horizontalAdvance(self.text()) + 16 if self.text() else 0)
        return QSize(en, self.BOY + 4)

    minimumSizeHint = sizeHint

    def hitButton(self, nokta):
        return self.rect().contains(nokta)

    def paintEvent(self, olay):
        acik = self.isChecked()
        r = QPainter(self)
        r.setRenderHint(QPainter.Antialiasing)
        y = (self.height() - self.BOY) / 2
        govde = QRectF(1, y + 1, self.EN - 2, self.BOY - 2)
        r.setPen(QPen(QColor("#ffcf4d" if self.hasFocus() else "#3ddc97" if acik else "#6b6890"), 2))
        r.setBrush(QColor("#0f7a55" if acik else "#2a2744"))
        r.drawRoundedRect(govde, govde.height() / 2, govde.height() / 2)
        t = self.BOY - 10
        r.setPen(Qt.NoPen)
        r.setBrush(QColor("#ffffff" if acik else "#9a97b8"))
        r.drawEllipse(QRectF(self.EN - t - 5 if acik else 5, y + 5, t, t))
        f = QFont(self.font())
        f.setBold(True)
        r.setFont(f)
        r.setPen(QColor("#ffffff"))
        r.drawText(QRectF(8 if acik else t + 6, y, self.EN - t - 14, self.BOY), Qt.AlignCenter, "AÇIK" if acik else "KAPALI")
        r.setFont(self.font())
        r.drawText(QRectF(self.EN + 14, 0, self.width() - self.EN - 14, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())


def logo(boy):
    p = QPixmap(boy, boy)
    p.fill(Qt.transparent)
    r = QPainter(p)
    QSvgRenderer(str(Path(__file__).with_name("klipbot.svg"))).render(r)
    r.end()
    return p


def etiket(metin="", ad="", sar=True):
    e = QLabel(metin)
    e.setWordWrap(sar)
    if ad:
        e.setObjectName(ad)
    return e


def dugme(metin, is_=None, ad="", ipucu=""):
    d = QPushButton(metin)
    d.setCursor(Qt.PointingHandCursor)
    if ad:
        d.setObjectName(ad)
    if ipucu:
        d.setToolTip(ipucu)
    if is_:
        d.clicked.connect(lambda *_: is_())
    return d


def satir(*w, bosluk=12):
    h = QHBoxLayout()
    h.setSpacing(bosluk)
    for x in w:
        if x is None:
            h.addStretch(1)
        elif isinstance(x, QWidget):
            h.addWidget(x)
        else:
            h.addLayout(x)
    return h


def ekle(yer, *w, esneme=0):
    for x in w:
        if x is None:
            yer.addStretch(1)
        elif isinstance(x, QWidget):
            yer.addWidget(x, esneme)
        else:
            yer.addLayout(x, esneme)


def kart(baslik="", *w):
    k = QFrame()
    k.setObjectName("kart")
    v = QVBoxLayout(k)
    v.setContentsMargins(20, 18, 20, 20)
    v.setSpacing(14)
    if baslik:
        v.addWidget(etiket(baslik, "altbaslik"))
    ekle(v, *w)
    k.icerik = v
    return k


def sayfa(baslik, aciklama):
    """(kaydirilabilir sayfa, icine eklenecek dikey duzen)"""
    k = QScrollArea()
    k.setWidgetResizable(True)
    ic = QWidget()
    ic.setObjectName("sayfa")
    v = QVBoxLayout(ic)
    v.setContentsMargins(28, 22, 28, 28)
    v.setSpacing(18)
    v.addWidget(etiket(baslik, "baslik"))
    v.addWidget(etiket(aciklama, "soluk"))
    k.setWidget(ic)
    return k, v


def kapak(yol, an=1.0):
    """Videodan bir kare (onbellekli); alinamazsa bos resim."""
    yol = Path(yol)
    try:
        hedef = kb.KOK / "calisma" / "kapak" / f"{yol.stem}_{int(yol.stat().st_mtime)}.jpg"
        if not hedef.exists():
            hedef.parent.mkdir(parents=True, exist_ok=True)
            kb.calistir(["ffmpeg", "-v", "error", "-y", "-ss", str(an), "-i", yol, "-frames:v", "1",
                         "-vf", "scale=320:-2", hedef])
        return QPixmap(str(hedef))
    except (RuntimeError, OSError) as h:
        kb.log("kapak alinamadi:", str(h)[-150:])
        return QPixmap()


class Oynatici(QWidget):
    """Video + oynat/duraklat + zaman cubugu."""

    def __init__(self, boy=380):
        super().__init__()
        self.ekran = QVideoWidget()
        self.ekran.setMinimumHeight(boy)
        self.ekran.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)  # 1080p video sayfayi yana tasirmasin
        self.oynat = QMediaPlayer(self)
        self.ses = QAudioOutput(self)
        self.oynat.setAudioOutput(self.ses)
        self.oynat.setVideoOutput(self.ekran)
        self.cubuk = QSlider(Qt.Horizontal)
        self.zaman = etiket("0:00 / 0:00", "soluk", False)
        self.tus = dugme("", self.degistir, ipucu="Oynat / duraklat")
        self.tus.setIcon(ikon("oynat", "#ffffff"))
        self.tus.setIconSize(QSize(16, 16))
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        ekle(v, self.ekran, esneme=1)
        self.ses_tusu = dugme("", lambda: self.ses.setMuted(not self.ses.isMuted()), ipucu="Sesi aç / kapat")
        self.ses_tusu.setIcon(ikon("ses", "#ffffff"))
        self.ses.mutedChanged.connect(lambda k: self.ses_tusu.setIcon(ikon("sessiz" if k else "ses", "#ffffff")))
        self.ses_cubugu = QSlider(Qt.Horizontal)
        self.ses_cubugu.setRange(0, 100)
        self.ses_cubugu.setValue(100)
        self.ses_cubugu.setFixedWidth(100)
        self.ses_cubugu.setToolTip("Ses düzeyi")
        self.ses_cubugu.valueChanged.connect(self.ses_ayarla)
        ekle(v, satir(self.tus, self.cubuk, self.zaman, self.ses_tusu, self.ses_cubugu))
        self.cubuk.sliderMoved.connect(self.oynat.setPosition)
        self.oynat.durationChanged.connect(lambda s: self.cubuk.setRange(0, s))
        self.oynat.positionChanged.connect(self._konum)
        self.oynat.playbackStateChanged.connect(lambda d: self.tus.setIcon(ikon("duraklat" if d == QMediaPlayer.PlayingState else "oynat", "#ffffff")))
        self.yol = None

    def ses_ayarla(self, yuzde):
        self.ses.setVolume(yuzde / 100)
        self.ses.setMuted(yuzde == 0)

    def _konum(self, ms):
        self.cubuk.blockSignals(True)
        self.cubuk.setValue(ms)
        self.cubuk.blockSignals(False)
        f = lambda s: time.strftime("%M:%S", time.gmtime(s // 1000))
        self.zaman.setText(f"{f(ms)} / {f(self.oynat.duration())}")

    def ac(self, yol, basla=True):
        if yol and str(yol) != self.yol:
            self.yol = str(yol)
            self.oynat.setSource(QUrl.fromLocalFile(self.yol))
            if basla:
                self.oynat.play()

    def degistir(self):
        (self.oynat.pause if self.oynat.playbackState() == QMediaPlayer.PlayingState else self.oynat.play)()

    def birak(self):
        self.oynat.stop()
        self.oynat.setSource(QUrl())
        self.yol = None
