"""Tema ve ortak parcalar: renkler, ikonlar, kart, video oynatici."""
import os
import threading
import time
from pathlib import Path

from PySide6.QtCore import Qt, QByteArray, QUrl, QSize, QRectF, QPointF, Signal, QObject, QTimer
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPainterPath, QColor, QPen, QFont, QLinearGradient
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QWidget, QSlider, QScrollArea, QSizePolicy, QCheckBox,
                               QStackedWidget, QButtonGroup, QAbstractButton)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

import klipbot as kb

MOR, MINT, SARI, MAVI, KIRMIZI, SOLUK = "#7c5cff", "#3ddc97", "#ffcf4d", "#53c7ff", "#ff5a6e", "#c3c9e6"

STIL = """
* { font-family: "Segoe UI", "Inter", sans-serif; font-size: 14px; color: #f4f5fc; outline: 0; }
QMainWindow, QDialog, QScrollArea, #sayfa { background: #10121c; border: 0; }
QMenuBar { background: #171a2a; border-bottom: 1px solid #2a3048; padding: 2px; }
QMenuBar::item { padding: 5px 11px; border-radius: 6px; background: transparent; }
QMenuBar::item:selected, QMenu::item:selected { background: #3a4166; }
QMenu { background: #1e2336; border: 1px solid #3a4166; padding: 6px; }
QMenu::item { padding: 7px 28px 7px 14px; border-radius: 6px; }
#yan { background: #171a2a; border-right: 1px solid #2a3048; }
#yan QPushButton { background: transparent; border: 0; border-radius: 12px; padding: 7px 2px; font-size: 11px; color: #c3c9e6; }
#yan QPushButton:hover { background: #242a40; }
#yan QPushButton:checked { background: #343b63; color: #eef0f8; }
#ust { background: #171a2a; border-bottom: 1px solid #2a3048; }
#kart { background: #1e2336; border: 1px solid #2a3048; border-radius: 14px; }
#baslik { font-size: 24px; font-weight: 700; }
#altbaslik { font-size: 16px; font-weight: 700; color: #ffffff; }
#soluk { color: #c3c9e6; }
#bilgi { background: #151d30; border: 1px solid #24406b; border-radius: 10px; padding: 10px 12px; color: #c3c9db; }
#rozet { background: #242a40; border-radius: 10px; padding: 4px 10px; font-weight: 600; }
QPushButton { background: #242a40; border: 1px solid #3a4166; border-radius: 10px; padding: 9px 16px; font-weight: 700; }
QPushButton:hover { border-color: #7c5cff; background: #2b3150; }
QPushButton#ana { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #7357f6,stop:1 #3f6fe8); border-color: #7357f6; color: #ffffff; }
QPushButton#ana:hover { background: #8f73ff; }
QPushButton#mint { background: #1f6f5a; border-color: #2a9477; color: #ffffff; }
QPushButton#sari { background: #7a5a1c; border-color: #a9801f; color: #ffffff; }
QPushButton#mavi { background: #2b5590; border-color: #3b78d8; color: #ffffff; }
QPushButton#tehlike { background: #242a40; border-color: #7a3a4a; color: #ff9aa6; }
QPushButton:disabled { color: #7a82a6; background: #141720; border-color: #222634; }
QPushButton#cip { border-radius: 15px; padding: 6px 13px; }
QPushButton#cip:checked { background: #343b63; border-color: #7c5cff; }
QPushButton#sekme { background: transparent; border: 0; border-bottom: 2px solid transparent; border-radius: 0; color: #c3c9e6; padding: 8px 12px; }
QPushButton#sekme:checked { color: #ffffff; border-bottom-color: #7c5cff; }
QPushButton#yanliste { background: transparent; border: 0; text-align: left; padding: 10px 14px; }
QPushButton#yanliste:checked { background: #343b63; }
#satir { background: #1e2336; border: 1px solid #2a3048; border-radius: 12px; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit { background: #10121c; border: 1px solid #3a4166; border-radius: 8px; padding: 6px 9px; selection-background-color: #7c5cff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus { border-color: #7c5cff; }
QComboBox QAbstractItemView { background: #1e2336; border: 1px solid #3a4166; selection-background-color: #343b63; }
QCheckBox#cip { background: #171a2a; border: 2px solid #4a4580; border-radius: 12px; padding: 9px 12px; color: #9a97b8; }
QCheckBox#cip:hover { border-color: #b9a8ff; }
QCheckBox#cip:focus { border-color: #ffcf4d; }
QCheckBox#cip:checked { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #5b4fd6,stop:1 #3f6fe8); border-color: #8b7cff; color: #ffffff; font-weight: 700; }
QCheckBox#cip::indicator { width: 0; height: 0; }
QListWidget, QTableWidget, QTreeWidget { background: #171a2a; border: 1px solid #2a3048; border-radius: 10px; gridline-color: #242a40; alternate-background-color: #1e2336; }
QListWidget::item, QTreeWidget::item { padding: 6px; }
QListWidget::item:selected, QTableWidget::item:selected, QTreeWidget::item:selected { background: #343b63; }
QHeaderView::section { background: #171a2a; color: #c3c9e6; border: 0; border-bottom: 1px solid #2a3048; padding: 7px; }
QTabWidget::pane { border: 0; }
QTabBar::tab { background: #1e2336; border-radius: 12px; padding: 9px 18px; margin-right: 8px; margin-bottom: 8px; color: #c3c9e6; font-weight: 700; }
QTabBar::tab:selected { color: #ffffff; background: #5b4fd6; }
QProgressBar { background: #242a40; border: 0; border-radius: 5px; max-height: 10px; text-align: center; color: transparent; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #53c7ff,stop:1 #d6336c); border-radius: 5px; }
QSlider::groove:horizontal { height: 4px; background: #3a4166; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #b9a8ff; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #3a4166; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QToolTip { background: #1e2336; border: 1px solid #3a4166; }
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


def kutu_ikon(ad, renk, boy=160):
    """Kabartmali (3 boyutlu gorunen) renkli ikon: yere golge, yan kalinlik, isikli ust yuz, parlama."""
    p = QPixmap(boy, boy)
    p.fill(Qt.transparent)
    r = QPainter(p)
    r.setRenderHint(QPainter.Antialiasing)
    r.setPen(Qt.NoPen)
    c, b = QColor(renk), boy / 100
    yuz = QRectF(8 * b, 3 * b, 84 * b, 80 * b)
    for i in range(6, 0, -1):  # yumusak golge
        r.setBrush(QColor(0, 0, 0, 22))
        r.drawRoundedRect(yuz.adjusted(-i * b * .7, 10 * b, i * b * .7, (10 + i) * b), 24 * b, 24 * b)
    r.setBrush(c.darker(190))  # kalinlik (alt kenar)
    r.drawRoundedRect(yuz.translated(0, 10 * b), 24 * b, 24 * b)
    g = QLinearGradient(yuz.topLeft(), yuz.bottomRight())
    g.setColorAt(0, c.lighter(135))
    g.setColorAt(.5, c)
    g.setColorAt(1, c.darker(135))
    r.setBrush(g)
    r.drawRoundedRect(yuz, 24 * b, 24 * b)
    g = QLinearGradient(0, yuz.top(), 0, yuz.center().y())  # ust parlama
    g.setColorAt(0, QColor(255, 255, 255, 140))
    g.setColorAt(1, QColor(255, 255, 255, 0))
    r.setBrush(g)
    r.drawRoundedRect(yuz.adjusted(5 * b, 3 * b, -5 * b, -38 * b), 19 * b, 19 * b)
    ic = int(52 * b)
    x, y = int(yuz.center().x() - ic / 2), int(yuz.center().y() - ic / 2)
    r.drawPixmap(x, int(y + 3.5 * b), ikon(ad, c.darker(230).name(), ic).pixmap(ic, ic))  # ikonun golgesi
    r.drawPixmap(x, y, ikon(ad, "#ffffff", ic).pixmap(ic, ic))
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
    v.setContentsMargins(16, 14, 16, 16)
    v.setSpacing(12)
    if baslik:
        v.addWidget(etiket(baslik, "altbaslik"))
    ekle(v, *w)
    k.icerik = v
    return k


def sayfa(baslik, aciklama):
    """(kaydirilabilir sayfa, icine eklenecek dikey duzen). Baslik ust cubukta yazar."""
    k = QScrollArea()
    k.setWidgetResizable(True)
    ic = QWidget()
    ic.setObjectName("sayfa")
    v = QVBoxLayout(ic)
    v.setContentsMargins(20, 16, 20, 20)
    v.setSpacing(14)
    k.setWidget(ic)
    return k, v


GECISLI = (("#24406b", "#7c5cff"), ("#5a1f2e", "#ff8a5c"), ("#123f37", "#3ddc97"), ("#31215e", "#53c7ff"),
           ("#4a1942", "#ff6b9d"), ("#4a3a10", "#ffcf4d"))


class Resim(QWidget):
    """Kirpilarak doldurulan gorsel; gorsel yoksa renk gecisi. Ustune rozet, sure ve oynat simgesi."""
    tiklandi = Signal()

    def __init__(self, boy, sira=0, sol="", sag="", oynat=False):
        super().__init__()
        self.setFixedHeight(boy)
        self.setMinimumWidth(40)
        self.setCursor(Qt.PointingHandCursor)
        self.sira, self.sol, self.sag, self.oynat = sira, sol, sag, oynat
        self.resim = QPixmap()

    def setIcon(self, _, simge):  # resim() liste satiri gibi doldurur
        self.koy(simge.pixmap(640, 640))

    def koy(self, p):
        self.resim = p
        self.update()

    def mouseReleaseEvent(self, olay):
        self.tiklandi.emit()

    def paintEvent(self, olay):
        r = QPainter(self)
        r.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        alan = QRectF(self.rect())
        yol = QPainterPath()
        yol.addRoundedRect(alan, 10, 10)
        r.setClipPath(yol)
        g = QLinearGradient(0, 0, self.width(), self.height())
        r1, r2 = GECISLI[self.sira % len(GECISLI)]
        g.setColorAt(0, QColor(r1))
        g.setColorAt(1, QColor(r2))
        r.fillRect(alan, g)
        if not self.resim.isNull():
            p = self.resim.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            r.drawPixmap((self.width() - p.width()) // 2, (self.height() - p.height()) // 2, p)
        f = QFont(self.font())
        f.setBold(True)
        r.setFont(f)
        for yazi, sagda in ((self.sol, False), (self.sag, True)):
            if yazi:
                en = r.fontMetrics().horizontalAdvance(yazi) + 14
                k = QRectF(self.width() - en - 8 if sagda else 8, self.height() - 28 if sagda else 8, en, 20)
                r.setPen(Qt.NoPen)
                r.setBrush(QColor("#3ddc97" if yazi == "Seçili" else "#c0101218"))
                if yazi != "Seçili":
                    r.setBrush(QColor(12, 13, 17, 200))
                r.drawRoundedRect(k, 6, 6)
                r.setPen(QColor("#05261a" if yazi == "Seçili" else "#ffffff"))
                r.drawText(k, Qt.AlignCenter, yazi)
        if self.oynat:
            m = alan.center()
            r.setPen(Qt.NoPen)
            r.setBrush(QColor(12, 13, 17, 210))
            r.drawEllipse(m, 24, 24)
            r.setBrush(QColor("#ffffff"))
            r.drawPolygon([QPointF(m.x() - 7, m.y() - 10), QPointF(m.x() - 7, m.y() + 10), QPointF(m.x() + 11, m.y())])


SEKME_RENK = ("#53c7ff", "#ffcf4d", "#b9a8ff", "#ff6b9d", "#3ddc97", "#ff8a5c", "#7fd8d0")


class Sekmeler(QWidget):
    """Sekme dugmeleri ustte (yatay) ya da solda (yan menu)."""

    def __init__(self, yan=False):
        super().__init__()
        self.yigin = QStackedWidget()
        self.dugmeler = []
        self.grup = QButtonGroup(self)
        self.yan = yan
        kutu = QHBoxLayout(self) if yan else QVBoxLayout(self)
        kutu.setContentsMargins(0, 0, 0, 0)
        kutu.setSpacing(14)
        if yan:
            cerceve = QFrame()
            cerceve.setObjectName("kart")
            cerceve.setFixedWidth(190)
            self.sira = QVBoxLayout(cerceve)
            self.sira.setContentsMargins(8, 8, 8, 8)
            self.sira.setSpacing(2)
            self.sira.addStretch(1)
            kutu.addWidget(cerceve)
        else:
            self.sira = QHBoxLayout()
            self.sira.setSpacing(4)
            self.sira.addStretch(1)
            kutu.addLayout(self.sira)
        kutu.addWidget(self.yigin, 1)

    def addTab(self, w, ad):
        d = dugme(ad, ad="yanliste" if self.yan else "sekme")
        d.setCheckable(True)
        renk = SEKME_RENK[len(self.dugmeler) % len(SEKME_RENK)]
        if self.yan:
            d.setStyleSheet(f"QPushButton{{text-align:left;border:0;border-left:5px solid {renk};border-radius:8px;background:transparent;padding:11px 12px}}"
                            f"QPushButton:hover{{background:#232a47}}QPushButton:checked{{background:{renk};color:#090a11}}")
        else:
            d.setStyleSheet(f"QPushButton{{background:transparent;border:0;border-bottom:3px solid transparent;border-radius:0;color:{renk};padding:8px 14px}}"
                            f"QPushButton:checked{{border-bottom-color:{renk};background:#232a47}}")
        i = len(self.dugmeler)
        d.clicked.connect(lambda _=False: self.setCurrentIndex(i))
        self.grup.addButton(d)
        self.sira.insertWidget(i, d)
        self.dugmeler.append(d)
        self.yigin.addWidget(w)
        if not i:
            d.setChecked(True)

    def setCurrentIndex(self, i):
        self.dugmeler[i].setChecked(True)
        self.yigin.setCurrentIndex(i)

    def count(self):
        return len(self.dugmeler)


def sistem_olc(onceki):
    """(cpu_yuzde | None, ram_yuzde | None, yeni_sayac)."""
    cpu = ram = sayac = None
    try:
        if os.name == "nt":
            import ctypes
            bos, cek, kul = (ctypes.c_ulonglong() for _ in range(3))
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(bos), ctypes.byref(cek), ctypes.byref(kul))
            sayac = (bos.value, cek.value + kul.value)  # cekirdek suresi bos sureyi icerir
            import yz
            toplam, bosta = yz.ram_gb()
            ram = round(100 * (1 - bosta / toplam)) if toplam else None
        else:
            v = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:]]
            sayac = (v[3], sum(v))
            m = dict(x.split(":") for x in Path("/proc/meminfo").read_text().splitlines())
            ram = round(100 * (1 - int(m["MemAvailable"].split()[0]) / int(m["MemTotal"].split()[0])))
        if onceki and sayac[1] > onceki[1]:
            cpu = max(0, min(100, round(100 * (1 - (sayac[0] - onceki[0]) / (sayac[1] - onceki[1])))))
    except (OSError, ValueError, KeyError, AttributeError):
        pass
    return cpu, ram, sayac


class Gosterge(QWidget):
    """Kucuk yuzde cubugu: GPU / CPU / RAM. Deger yoksa gizli."""

    def __init__(self, ad, renk):
        super().__init__()
        self.ad, self.renk, self.deger = ad, renk, None
        self.setFixedSize(70, 30)
        self.hide()

    def koy(self, deger):
        self.deger = deger
        self.setVisible(deger is not None)
        self.update()

    def paintEvent(self, olay):
        r = QPainter(self)
        r.setRenderHint(QPainter.Antialiasing)
        f = QFont(self.font())
        f.setPixelSize(11)
        r.setFont(f)
        r.setPen(QColor("#c3c9e6"))
        r.drawText(QRectF(0, 2, 70, 16), Qt.AlignLeft, self.ad)
        r.drawText(QRectF(0, 2, 70, 16), Qt.AlignRight, f"%{self.deger}")
        r.setPen(Qt.NoPen)
        r.setBrush(QColor("#3a4268"))
        r.drawRoundedRect(QRectF(0, 21, 70, 4), 2, 2)
        r.setBrush(QColor(self.renk))
        r.drawRoundedRect(QRectF(0, 21, 70 * (self.deger or 0) / 100, 4), 2, 2)


class Zaman(QWidget):
    """Kurgu zaman cizgisi: video, efekt, yazi, ses ve muzik katmanlari; parcaya tikla, sec."""
    secildi = Signal(int)
    KATMAN = (("Video", "#3467bb"), ("Efekt", "#6b52d0"), ("Yazı", "#8f6119"), ("Ses FX", "#a3465a"), ("Müzik", "#1b7459"))
    SOL, BOY = 66, 28

    def __init__(self):
        super().__init__()
        self.parcalar, self.secili, self.muzik, self.adlar = [], 0, "", {}
        self.boyla(self.BOY)
        self.setCursor(Qt.PointingHandCursor)

    def boyla(self, satir_boyu):
        self.BOY = satir_boyu
        self.setFixedHeight(len(self.KATMAN) * satir_boyu + 4)
        self.update()

    def doldur(self, parcalar, secili):
        self.parcalar, self.secili = parcalar, secili
        self.update()

    def araliklar(self):
        sureler = [max(0.2, (p["son"] - p["bas"]) / p.get("hiz", 1.0)) for p in self.parcalar]
        x, en, toplam = self.SOL, self.width() - self.SOL, sum(sureler) or 1
        for s in sureler:
            g = en * s / toplam
            yield x, g, s
            x += g

    def mousePressEvent(self, olay):
        for i, (x, g, _) in enumerate(self.araliklar()):
            if x <= olay.position().x() < x + g:
                return self.secildi.emit(i)

    def paintEvent(self, olay):
        r = QPainter(self)
        r.setRenderHint(QPainter.Antialiasing)
        for n, (ad, _) in enumerate(self.KATMAN):
            r.setPen(Qt.NoPen)
            r.setBrush(QColor("#1e2336"))
            r.drawRoundedRect(QRectF(self.SOL, n * self.BOY + 2, self.width() - self.SOL, self.BOY - 6), 5, 5)
            r.setPen(QColor("#c3c9e6"))
            r.drawText(QRectF(0, n * self.BOY, self.SOL, self.BOY - 2), Qt.AlignVCenter, ad)

        def kutu(n, x, g, yazi):
            k = QRectF(x + 1, n * self.BOY + 2, max(3, g - 3), self.BOY - 6)
            r.setPen(Qt.NoPen)
            r.setBrush(QColor(self.KATMAN[n][1]))
            r.drawRoundedRect(k, 5, 5)
            r.setPen(QColor("#ffffff"))
            f = QFont(self.font())
            f.setBold(True)
            f.setPixelSize(11)
            r.setFont(f)
            r.drawText(k.adjusted(6, 0, -4, 0), Qt.AlignVCenter | Qt.AlignLeft,
                       r.fontMetrics().elidedText(yazi, Qt.ElideRight, int(k.width() - 10)))

        ses_adi = lambda v: kb.GECIS_SESLERI[v][0] if v in kb.GECIS_SESLERI else Path(v).stem
        for i, ((x, g, s), p) in enumerate(zip(self.araliklar(), self.parcalar)):
            kutu(0, x, g, f"{i + 1} · {s:.0f} sn")
            if p.get("vurus") not in (None, "", "sade"):
                kutu(1, x, g, self.adlar.get(p["vurus"], p["vurus"]))
            if p.get("yazi"):
                kutu(2, x, g, p["yazi"])
            if p.get("vses") not in (None, "", "oto", "yok"):
                kutu(3, x, g, ses_adi(p["vses"]))
        if self.parcalar:
            if self.muzik:
                kutu(4, self.SOL, self.width() - self.SOL, self.muzik)
            x, g, _ = list(self.araliklar())[min(self.secili, len(self.parcalar) - 1)]
            r.setPen(QPen(QColor("#ffffff"), 2))
            r.setBrush(Qt.NoBrush)
            r.drawRoundedRect(QRectF(x, 1, g - 1, self.height() - 4), 6, 6)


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
            (self.oynat.play if basla else self.oynat.pause)()  # duraklat: ilk kare gorunsun

    def degistir(self):
        (self.oynat.pause if self.oynat.playbackState() == QMediaPlayer.PlayingState else self.oynat.play)()

    def birak(self):
        self.oynat.stop()
        self.oynat.setSource(QUrl())
        self.yol = None


class Ornekci(QObject):
    """Ornekleri tek is parcaciginda sirayla uretir; uzerine gelinen kutu siranin onune gecer."""
    hazir = Signal(str, object, str)  # alan, veri, dosya yolu

    def __init__(self):
        super().__init__()
        self.sira, self.yollar, self.kilit = [], {}, threading.Condition()
        threading.Thread(target=self._calis, daemon=True).start()

    def iste(self, alan, veri, once=False):
        is_ = (alan, veri)
        with self.kilit:
            if is_ in self.sira:
                if not once:
                    return
                self.sira.remove(is_)
            self.sira.insert(0 if once else len(self.sira), is_)
            self.kilit.notify()

    def _calis(self):
        while True:
            with self.kilit:
                while not self.sira:
                    self.kilit.wait()
                alan, veri = self.sira.pop(0)
            try:
                yol = str(kb.ornek(alan, veri))
            except Exception as h:  # ornek uretilemezse kutu yazisiyla calismaya devam eder
                kb.log("ornek uretilemedi:", alan, veri, str(h)[-200:])
                continue
            self.hazir.emit(alan, veri, yol)


def kare_ciz(r, alan, serit, n):
    """Yan yana karelerden olusan resmin n. karesini alani dolduracak sekilde cizer."""
    en = kb.ORNEK_EN
    kare = n % max(1, serit.width() // en)
    oran = alan.width() / alan.height()
    boy = min(kb.ORNEK_BOY, en / oran)  # dikey karenin yuzu gorunecek orta seridi
    r.drawPixmap(alan, serit, QRectF(kare * en, (kb.ORNEK_BOY - boy) * .55, en, boy))


class Kutu(QAbstractButton):
    """Ufak onizlemeli secim kutusu: uzerine gelince (ya da odaklaninca) ornegi oynar."""
    ustunde = Signal(bool)

    def __init__(self, ad, veri):
        super().__init__()
        self.ad, self.veri = ad, veri
        self.serit, self.n, self.bos = QPixmap(), None, "…"  # bos: ornegi olmayan kutudaki yazi
        self.setCheckable(True)
        self.setAutoExclusive(False)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(96)
        self.setMinimumWidth(64)
        self.setToolTip(ad)
        self.setAccessibleName(ad)
        self.saat = QTimer(self)
        self.saat.setInterval(1000 // kb.ORNEK_HIZ)
        self.saat.timeout.connect(self._ilerle)

    def koy(self, yol):
        self.serit = QPixmap(yol)
        self.update()

    def _ilerle(self):
        self.n += 1
        self.update()

    def _oyna(self, ac):
        self.n = 0 if ac else None
        self.saat.start() if ac else self.saat.stop()
        self.update()
        self.ustunde.emit(ac)

    def enterEvent(self, olay):
        self._oyna(True)

    def leaveEvent(self, olay):
        self._oyna(False)

    def focusInEvent(self, olay):
        self._oyna(True)

    def focusOutEvent(self, olay):
        self._oyna(False)

    def paintEvent(self, olay):
        r = QPainter(self)
        r.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        k = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        r.setPen(QPen(QColor("#8b7cff" if self.isChecked() else "#4a5380" if self.n is not None else "#2a3048"), 2))
        r.setBrush(QColor("#2b3150" if self.isChecked() else "#20253a"))
        r.drawRoundedRect(k, 9, 9)
        alan = QRectF(5, 5, self.width() - 10, 62)
        if self.serit.isNull():
            r.setPen(Qt.NoPen)
            r.setBrush(QColor("#171a2a"))
            r.drawRoundedRect(alan, 6, 6)
            r.setPen(QColor("#8b91ad"))
            r.drawText(alan, Qt.AlignCenter, self.bos)
        elif self.serit.height() == kb.ORNEK_BOY:
            yol = QPainterPath()
            yol.addRoundedRect(alan, 6, 6)
            r.save()
            r.setClipPath(yol)
            kare_ciz(r, alan, self.serit, self.n or 0)
            r.restore()
        else:  # ses: dalga sekli, calarken uzerinde cizgi ilerler
            r.drawPixmap(alan, self.serit, QRectF(self.serit.rect()))
            if self.n is not None:
                x = alan.left() + alan.width() * (self.n % 8) / 8
                r.fillRect(QRectF(x, alan.top(), 2, alan.height()), QColor("#ffffff"))
        f = QFont(self.font())
        f.setPixelSize(11)
        f.setBold(True)
        r.setFont(f)
        r.setPen(QColor("#e4e7f5"))
        r.drawText(QRectF(4, 70, self.width() - 8, 22), Qt.AlignCenter, r.fontMetrics().elidedText(self.ad, Qt.ElideRight, self.width() - 8))


class BuyukOrnek(QWidget):
    """Uzerine gelinen kutunun ornegi, telefon onizlemesinin yerinde buyuk oynar."""

    def __init__(self):
        super().__init__()
        self.serit, self.n, self.ad = QPixmap(), 0, ""
        self.saat = QTimer(self)
        self.saat.setInterval(1000 // kb.ORNEK_HIZ)
        self.saat.timeout.connect(self._ilerle)

    def goster(self, ad, serit):
        self.ad, self.serit, self.n = ad, serit, 0
        self.saat.start()
        self.update()

    def _ilerle(self):
        self.n += 1
        self.update()

    def paintEvent(self, olay):
        r = QPainter(self)
        r.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        boy = max(1.0, self.height() - 30.0)
        en = min(self.width(), boy * kb.ORNEK_EN / kb.ORNEK_BOY)
        alan = QRectF((self.width() - en) / 2, 0, en, en * kb.ORNEK_BOY / kb.ORNEK_EN)
        if not self.serit.isNull():
            kare_ciz(r, alan, self.serit, self.n)
        r.setPen(QColor("#ffffff"))
        r.drawText(QRectF(0, alan.bottom() + 6, self.width(), 22), Qt.AlignCenter, self.ad)
