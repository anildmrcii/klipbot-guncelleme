"""Tema ve ortak parcalar: renkler, ikonlar, kart, video oynatici."""
import time
from pathlib import Path

from PySide6.QtCore import Qt, QByteArray, QUrl, QSize
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QWidget, QSlider, QScrollArea, QStyle, QSizePolicy)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

import klipbot as kb

MOR, MINT, SARI, MAVI, KIRMIZI, SOLUK = "#7c5cff", "#3ddc97", "#ffcf4d", "#53c7ff", "#ff5a6e", "#9aa3b8"

STIL = """
* { font-family: "Segoe UI", "Inter", sans-serif; font-size: 13px; color: #eef0f8; outline: 0; }
QMainWindow, QDialog, QScrollArea, #sayfa { background: #10121a; border: 0; }
QMenuBar { background: #141722; border-bottom: 1px solid #262b3d; padding: 2px; }
QMenuBar::item { padding: 5px 11px; border-radius: 6px; background: transparent; }
QMenuBar::item:selected, QMenu::item:selected { background: #2b3044; }
QMenu { background: #171a27; border: 1px solid #2b3044; padding: 6px; }
QMenu::item { padding: 7px 28px 7px 14px; border-radius: 6px; }
#yan { background: #141722; border-right: 1px solid #262b3d; }
#yan QPushButton { background: transparent; border: 0; border-radius: 12px; padding: 7px 2px; font-size: 11px; color: #9aa3b8; }
#yan QPushButton:hover { background: #1d2132; }
#yan QPushButton:checked { background: #2a2350; color: #eef0f8; }
#ust { background: #141722; border-bottom: 1px solid #262b3d; }
#kart { background: #171a27; border: 1px solid #262b3d; border-radius: 14px; }
#baslik { font-size: 22px; font-weight: 700; }
#altbaslik { font-size: 15px; font-weight: 600; }
#soluk { color: #9aa3b8; }
#bilgi { background: #151d30; border: 1px solid #24406b; border-radius: 10px; padding: 10px 12px; color: #c3c9db; }
#rozet { background: #232738; border-radius: 10px; padding: 4px 10px; font-weight: 600; }
QPushButton { background: #232738; border: 1px solid #2b3044; border-radius: 9px; padding: 8px 14px; font-weight: 600; }
QPushButton:hover { border-color: #7c5cff; }
QPushButton:disabled { color: #5d6478; border-color: #232738; }
QPushButton#ana { background: #7c5cff; border-color: #7c5cff; }
QPushButton#tehlike { background: #3a1c28; border-color: #6b2b3c; color: #ff8d9b; }
QPushButton#cip { border-radius: 15px; padding: 5px 12px; }
QPushButton#cip:checked { background: #2a2350; border-color: #7c5cff; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit { background: #10121a; border: 1px solid #2b3044; border-radius: 8px; padding: 6px 9px; selection-background-color: #7c5cff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus { border-color: #7c5cff; }
QComboBox QAbstractItemView { background: #171a27; border: 1px solid #2b3044; selection-background-color: #2a2350; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 34px; height: 18px; border-radius: 9px; background: #2b3044; }
QCheckBox::indicator:checked { background: #3ddc97; }
QCheckBox#cip { background: #161926; border: 1px solid #2b3044; border-radius: 9px; padding: 8px 12px; color: #9aa3b8; }
QCheckBox#cip:hover { border-color: #7c5cff; }
QCheckBox#cip:focus { border-color: #b9a8ff; }
QCheckBox#cip:checked { background: #2a2350; border-color: #7c5cff; color: #eef0f8; }
QCheckBox#cip::indicator { width: 0; height: 0; }
QListWidget, QTableWidget, QTreeWidget { background: #141722; border: 1px solid #262b3d; border-radius: 10px; gridline-color: #232738; alternate-background-color: #171a27; }
QListWidget::item, QTreeWidget::item { padding: 6px; }
QListWidget::item:selected, QTableWidget::item:selected, QTreeWidget::item:selected { background: #2a2350; }
QHeaderView::section { background: #141722; color: #9aa3b8; border: 0; border-bottom: 1px solid #262b3d; padding: 7px; }
QTabWidget::pane { border: 0; }
QTabBar::tab { background: transparent; padding: 8px 14px; color: #9aa3b8; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #eef0f8; border-color: #7c5cff; }
QProgressBar { background: #232738; border: 0; border-radius: 5px; max-height: 10px; text-align: center; color: transparent; }
QProgressBar::chunk { background: #7c5cff; border-radius: 5px; }
QSlider::groove:horizontal { height: 4px; background: #2b3044; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #b9a8ff; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #2b3044; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QToolTip { background: #171a27; border: 1px solid #2b3044; }
"""

_IKONLAR = {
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


def satir(*w, bosluk=10):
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
    v.setContentsMargins(16, 14, 16, 16)
    v.setSpacing(10)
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
    v.setContentsMargins(24, 20, 24, 24)
    v.setSpacing(14)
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
        self.tus.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.tus.setIconSize(QSize(16, 16))
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        ekle(v, self.ekran, esneme=1)
        self.ses_tusu = dugme("", lambda: self.ses.setMuted(not self.ses.isMuted()), ipucu="Sesi aç / kapat")
        self.ses_tusu.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        self.ses.mutedChanged.connect(lambda k: self.ses_tusu.setIcon(self.style().standardIcon(
            QStyle.SP_MediaVolumeMuted if k else QStyle.SP_MediaVolume)))
        ekle(v, satir(self.tus, self.cubuk, self.zaman, self.ses_tusu))
        self.cubuk.sliderMoved.connect(self.oynat.setPosition)
        self.oynat.durationChanged.connect(lambda s: self.cubuk.setRange(0, s))
        self.oynat.positionChanged.connect(self._konum)
        self.oynat.playbackStateChanged.connect(lambda d: self.tus.setIcon(self.style().standardIcon(
            QStyle.SP_MediaPause if d == QMediaPlayer.PlayingState else QStyle.SP_MediaPlay)))
        self.yol = None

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
