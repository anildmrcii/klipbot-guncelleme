"""Tema ve ortak parcalar: renkler, ikonlar, kart, video oynatici."""
import os
import re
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
#altbaslik { font-size: 16px; font-weight: 700; color: @text; }
#soluk { color: #c3c9e6; }
#bilgi { background: #151d30; border: 1px solid #24406b; border-radius: 10px; padding: 10px 12px; color: #c3c9db; }
#rozet { background: #242a40; border-radius: 10px; padding: 4px 10px; font-weight: 600; }
QPushButton { background: #242a40; border: 1px solid #3a4166; border-radius: 10px; padding: 9px 16px; font-weight: 700; }
QPushButton:hover { border-color: #7c5cff; background: #2b3150; }
QPushButton:pressed { padding: 10px 15px 8px 17px; }
QPushButton#ana { background: @accent; border-color: @accent; color: @on; }
QPushButton#ana:hover { border-color: @text; }
QPushButton#mint { background: #1f6f5a; border-color: #2a9477; color: #ffffff; }
QPushButton#sari { background: #7a5a1c; border-color: #a9801f; color: #ffffff; }
QPushButton#mavi { background: #2b5590; border-color: #3b78d8; color: #ffffff; }
QPushButton#tehlike { background: #242a40; border-color: #7a3a4a; color: #ff9aa6; }
QPushButton:disabled { color: #7a82a6; background: #141720; border-color: #222634; }
QPushButton#cip { border-radius: 15px; padding: 6px 13px; }
QPushButton#cip:checked { background: #343b63; border-color: #7c5cff; }
QPushButton#sekme { background: transparent; border: 0; border-bottom: 2px solid transparent; border-radius: 0; color: #c3c9e6; padding: 8px 12px; }
QPushButton#sekme:checked { color: @text; border-bottom-color: #7c5cff; }
QPushButton#yanliste { background: transparent; border: 0; text-align: left; padding: 10px 14px; }
QPushButton#yanliste:checked { background: #343b63; }
#satir { background: #1e2336; border: 1px solid #2a3048; border-radius: 12px; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit { background: #10121c; border: 1px solid #3a4166; border-radius: 8px; padding: 6px 9px; selection-background-color: #7c5cff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus { border-color: #7c5cff; }
QComboBox QAbstractItemView { background: #1e2336; border: 1px solid #3a4166; selection-background-color: #343b63; }
QCheckBox#cip { background: #171a2a; border: 2px solid #4a4580; border-radius: 12px; padding: 9px 12px; color: #9a97b8; }
QCheckBox#cip:hover { border-color: #b9a8ff; }
QCheckBox#cip:focus { border-color: #ffcf4d; }
QCheckBox#cip:checked { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @accent,stop:1 @accent); border-color: @accent; color: @on; font-weight: 700; }
QCheckBox#cip::indicator { width: 0; height: 0; }
QListWidget, QTableWidget, QTreeWidget { background: #171a2a; border: 1px solid #2a3048; border-radius: 10px; gridline-color: #242a40; alternate-background-color: #1e2336; }
QListWidget::item, QTreeWidget::item { padding: 6px; }
QListWidget::item:selected, QTableWidget::item:selected, QTreeWidget::item:selected { background: #343b63; }
QHeaderView::section { background: #171a2a; color: #c3c9e6; border: 0; border-bottom: 1px solid #2a3048; padding: 7px; }
QTabWidget::pane { border: 0; }
QTabBar::tab { background: #1e2336; border-radius: 12px; padding: 9px 18px; margin-right: 8px; margin-bottom: 8px; color: #c3c9e6; font-weight: 700; }
QTabBar::tab:selected { color: @on; background: @accent; }
QProgressBar { background: #242a40; border: 0; border-radius: 5px; max-height: 10px; text-align: center; color: transparent; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #53c7ff,stop:1 #d6336c); border-radius: 5px; }
QSlider::groove:horizontal { height: 4px; background: #3a4166; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #b9a8ff; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #3a4166; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QToolTip { background: #1e2336; border: 1px solid #3a4166; }
"""

# ad: bg panel card line line2 btn sel hover text muted accent on (accent ustundeki yazi)
TEMALAR = {
    "Grafit": "#141414 #1f1f1f #262626 #2c2c2c #454545 #2d2d2d #23384f #383838 #e4e4e4 #ababab #5aa9ff #06182b",
    "Kehribar": "#100f0d #1c1a17 #24211d #2b2723 #494239 #292521 #3b2e14 #3a352e #efe9df #b3a999 #ffb224 #221600",
    "Neon Mor": "#0e0b14 #1a1624 #221d2f #29233a #463d5c #272137 #33264f #383049 #eeeaf7 #b0a6c8 #b18cff #170a33",
    "Turkuaz": "#0b1112 #172123 #1e2a2d #253336 #3d5256 #223033 #173b39 #304144 #e6f0f0 #9fb5b7 #2ed3c0 #03201d",
    "Açık": "#ececf0 #f5f5f7 #ffffff #d5d5db #b5b5be #ffffff #d6e5fb #e1e1e7 #1b1b20 #4c4c56 #0f56c4 #ffffff",
}
TEMA = kb.ayarlar().get("tema") if kb.ayarlar().get("tema") in TEMALAR else "Grafit"
T = dict(zip("bg panel card line line2 btn sel hover text muted accent on".split(), TEMALAR[TEMA].split()))
_ESKI = {  # koda gomulu eski renk -> tema rengi
    "bg": "#10121c #0d0b1c", "panel": "#171a2a #151130 #151d30", "card": "#1e2336 #1f1a45 #20253a",
    "line": "#2a3048 #222634", "line2": "#3a4166 #3a4268 #3a3275 #4a4580 #4a5380 #24406b",
    "btn": "#242a40 #2a2744 #141720", "sel": "#343b63 #2c2f55 #2c2556", "hover": "#2b3150 #232a47 #322a6b",
    "text": "#f4f5fc #eef0f8 #eef0fb #f4f2ff #e4e7f5", "muted": "#c3c9e6 #c3c9db #9a97b8 #a7adc4 #8b91ad #7a82a6 #6b7295",
    "accent": "#7c5cff #5b4fd6 #8b7cff #b9a8ff",
}
_HARITA = {eski: T[ad] for ad, liste in _ESKI.items() for eski in liste.split()}
if TEMA == "Açık":  # koyu zemin icin secilmis parlak renkler beyazda okunmaz
    _HARITA.update({"#53c7ff": "#0b6e99", "#ffcf4d": "#7d5700", "#ff6b9d": "#b0245c", "#3ddc97": "#0d7048", "#ff8a5c": "#a8421c", "#7fd8d0": "#0f6b64"})


def r(renk):
    return _HARITA.get(renk.lower(), renk)


def cevir(stil):
    stil = re.sub(r"#[0-9a-fA-F]{6}\b", lambda m: r(m[0]), stil)
    return re.sub(r"@(accent|on|text)\b", lambda m: T[m[1]], stil)


STIL = cevir(STIL)
MOR = r(MOR)
SOLUK = r(SOLUK)
_eski_stil = QWidget.setStyleSheet
QWidget.setStyleSheet = lambda w, stil: _eski_stil(w, cevir(stil))  # sayfalardaki gomulu stiller de temaya uysun


# Menu ikonlari Tabler Icons (MIT, Copyright (c) 2020-2026 Pawel Kuna)
_IKONLAR = {
    "oynat": '<path d="M7 4l13 8-13 8z"/>',
    "duraklat": '<path d="M8 5v14M16 5v14"/>',
    "ses": '<path d="M4 9v6h4l5 4V5L8 9zM16.5 9a4 4 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11"/>',
    "sessiz": '<path d="M4 9v6h4l5 4V5L8 9zM16 9l6 6M22 9l-6 6"/>',
    "panel": '<path d="M5 4h4a1 1 0 0 1 1 1v6a1 1 0 0 1 -1 1h-4a1 1 0 0 1 -1 -1v-6a1 1 0 0 1 1 -1" /><path d="M5 16h4a1 1 0 0 1 1 1v2a1 1 0 0 1 -1 1h-4a1 1 0 0 1 -1 -1v-2a1 1 0 0 1 1 -1" /><path d="M15 12h4a1 1 0 0 1 1 1v6a1 1 0 0 1 -1 1h-4a1 1 0 0 1 -1 -1v-6a1 1 0 0 1 1 -1" /><path d="M15 4h4a1 1 0 0 1 1 1v2a1 1 0 0 1 -1 1h-4a1 1 0 0 1 -1 -1v-2a1 1 0 0 1 1 -1" />',
    "kaynak": '<path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2 -2v-2" /><path d="M7 11l5 5l5 -5" /><path d="M12 4l0 12" />',
    "analiz": '<path d="M3 12h4l3 8l4 -16l3 8h4" />',
    "kurgu": '<path d="M3 7a3 3 0 1 0 6 0a3 3 0 1 0 -6 0" /><path d="M3 17a3 3 0 1 0 6 0a3 3 0 1 0 -6 0" /><path d="M8.6 8.6l10.4 10.4" /><path d="M8.6 15.4l10.4 -10.4" />',
    "editler": '<path d="M4 6a2 2 0 0 1 2 -2h12a2 2 0 0 1 2 2v12a2 2 0 0 1 -2 2h-12a2 2 0 0 1 -2 -2l0 -12" /><path d="M8 4l0 16" /><path d="M16 4l0 16" /><path d="M4 8l4 0" /><path d="M4 16l4 0" /><path d="M4 12l16 0" /><path d="M16 8l4 0" /><path d="M16 16l4 0" />',
    "zeka": '<path d="M16 18a2 2 0 0 1 2 2a2 2 0 0 1 2 -2a2 2 0 0 1 -2 -2a2 2 0 0 1 -2 2m0 -12a2 2 0 0 1 2 2a2 2 0 0 1 2 -2a2 2 0 0 1 -2 -2a2 2 0 0 1 -2 2m-7 12a6 6 0 0 1 6 -6a6 6 0 0 1 -6 -6a6 6 0 0 1 -6 6a6 6 0 0 1 6 6" />',
    "ayarlar": '<path d="M10.325 4.317c.426 -1.756 2.924 -1.756 3.35 0a1.724 1.724 0 0 0 2.573 1.066c1.543 -.94 3.31 .826 2.37 2.37a1.724 1.724 0 0 0 1.065 2.572c1.756 .426 1.756 2.924 0 3.35a1.724 1.724 0 0 0 -1.066 2.573c.94 1.543 -.826 3.31 -2.37 2.37a1.724 1.724 0 0 0 -2.572 1.065c-.426 1.756 -2.924 1.756 -3.35 0a1.724 1.724 0 0 0 -2.573 -1.066c-1.543 .94 -3.31 -.826 -2.37 -2.37a1.724 1.724 0 0 0 -1.065 -2.572c-1.756 -.426 -1.756 -2.924 0 -3.35a1.724 1.724 0 0 0 1.066 -2.573c-.94 -1.543 .826 -3.31 2.37 -2.37c1 .608 2.296 .07 2.572 -1.065" /><path d="M9 12a3 3 0 1 0 6 0a3 3 0 0 0 -6 0" />',
    "gecmis": '<path d="M12 7v5l3 3" /><path d="M13 20.94a9 9 0 1 0 -4.087 -.49" /><path d="M4 21h5v-5" />',
    "kurulum": '<path d="M7 10h3v-3l-3.5 -3.5a6 6 0 0 1 8 8l6 6a2 2 0 0 1 -3 3l-6 -6a6 6 0 0 1 -8 -8l3.5 3.5" />',
}


# secili menude dolu hali (olmayanlar cizgi kalir)
_DOLU = {
    "panel": '<path d="M9 3a2 2 0 0 1 2 2v6a2 2 0 0 1 -2 2h-4a2 2 0 0 1 -2 -2v-6a2 2 0 0 1 2 -2zm0 12a2 2 0 0 1 2 2v2a2 2 0 0 1 -2 2h-4a2 2 0 0 1 -2 -2v-2a2 2 0 0 1 2 -2zm10 -4a2 2 0 0 1 2 2v6a2 2 0 0 1 -2 2h-4a2 2 0 0 1 -2 -2v-6a2 2 0 0 1 2 -2zm0 -8a2 2 0 0 1 2 2v2a2 2 0 0 1 -2 2h-4a2 2 0 0 1 -2 -2v-2a2 2 0 0 1 2 -2z" />',
    "kaynak": '<path d="M20 16a1 1 0 0 1 1 1v2a3 3 0 0 1 -3 3h-12a3 3 0 0 1 -3 -3v-2a1 1 0 0 1 2 0v2a1 1 0 0 0 1 1h12a1 1 0 0 0 1 -1v-2a1 1 0 0 1 1 -1m-8 -13a1 1 0 0 1 1 1v9.585l3.293 -3.292a1 1 0 0 1 1.414 1.414l-5 5a1 1 0 0 1 -.09 .08l.09 -.08a1 1 0 0 1 -.674 .292l-.033 .001h-.032l-.054 -.004l.086 .004a1 1 0 0 1 -.617 -.213a1 1 0 0 1 -.09 -.08l-5 -5a1 1 0 0 1 1.414 -1.414l3.293 3.292v-9.585a1 1 0 0 1 1 -1" />',
    "editler": '<path d="M3 6a3 3 0 0 1 3 -3h1v4h-4v-1zm4 3v2h-4v-2h4zm0 4v2h-4v-2h4zm0 4v4h-1a3 3 0 0 1 -3 -3v-1h4zm2 -14h6v8h-6v-8zm6 10v8h-6v-8h6zm2 -10h1a3 3 0 0 1 3 3v1h-4v-4zm4 6v2h-4v-2h4zm0 4v2h-4v-2h4zm0 4v1a3 3 0 0 1 -3 3h-1v-4h4z" />',
    "zeka": '<path d="M16 19a1 1 0 0 1 0 -2a1 1 0 0 0 1 -1c0 -1.333 2 -1.333 2 0a1 1 0 0 0 1 1c1.333 0 1.333 2 0 2a1 1 0 0 0 -1 1c0 1.333 -2 1.333 -2 0a1 1 0 0 0 -1 -1" /><path d="M3 11a5 5 0 0 0 5 -5c0 -1.333 2 -1.333 2 0a5 5 0 0 0 5 5c1.333 0 1.333 2 0 2a5 5 0 0 0 -5 5a1 1 0 0 1 -2 0a5 5 0 0 0 -5 -5c-1.333 0 -1.333 -2 0 -2" /><path d="M16 7a1 1 0 0 1 0 -2a1 1 0 0 0 1 -1c0 -1.333 2 -1.333 2 0a1 1 0 0 0 1 1c1.333 0 1.333 2 0 2a1 1 0 0 0 -1 1c0 1.333 -2 1.333 -2 0a1 1 0 0 0 -1 -1" />',
    "ayarlar": '<path d="M14.647 4.081a.724 .724 0 0 0 1.08 .448c2.439 -1.485 5.23 1.305 3.745 3.744a.724 .724 0 0 0 .447 1.08c2.775 .673 2.775 4.62 0 5.294a.724 .724 0 0 0 -.448 1.08c1.485 2.439 -1.305 5.23 -3.744 3.745a.724 .724 0 0 0 -1.08 .447c-.673 2.775 -4.62 2.775 -5.294 0a.724 .724 0 0 0 -1.08 -.448c-2.439 1.485 -5.23 -1.305 -3.745 -3.744a.724 .724 0 0 0 -.447 -1.08c-2.775 -.673 -2.775 -4.62 0 -5.294a.724 .724 0 0 0 .448 -1.08c-1.485 -2.439 1.305 -5.23 3.744 -3.745a.722 .722 0 0 0 1.08 -.447c.673 -2.775 4.62 -2.775 5.294 0zm-2.647 4.919a3 3 0 1 0 0 6a3 3 0 0 0 0 -6" />',
    "kurulum": '<path d="M7.414 9h1.586v-1.586l-3.207 -3.207a1 1 0 0 1 .276 -1.609a7 7 0 0 1 9.61 8.667l5.528 5.528a3.121 3.121 0 0 1 -4.414 4.414l-5.528 -5.528a6.998 6.998 0 0 1 -8.667 -9.61a1 1 0 0 1 1.609 -.276l3.207 3.207z" />',
}


def ikon_resmi(ad, renk=SOLUK, boy=44, dolu=False):
    renk = T["text"] if TEMA == "Açık" and renk == "#ffffff" else r(renk)
    boya = f'fill="{renk}"' if dolu and ad in _DOLU else f'fill="none" stroke="{renk}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" {boya}>{(_DOLU if dolu and ad in _DOLU else _IKONLAR)[ad]}</svg>'
    p = QPixmap(boy, boy)
    p.fill(Qt.transparent)
    p_ = QPainter(p)
    QSvgRenderer(QByteArray(svg.encode())).render(p_)
    p_.end()
    return p


def ikon(ad, renk=SOLUK, boy=44):
    return QIcon(ikon_resmi(ad, renk, boy))


def menu_ikonu(ad, renk):
    i = QIcon(ikon_resmi(ad, renk, 96))
    i.addPixmap(ikon_resmi(ad, renk, 96, True), QIcon.Normal, QIcon.On)
    return i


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
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = (self.height() - self.BOY) / 2
        govde = QRectF(1, y + 1, self.EN - 2, self.BOY - 2)
        p.setPen(QPen(QColor(r("#ffcf4d" if self.hasFocus() else "#3ddc97" if acik else "#6b6890")), 2))
        p.setBrush(QColor(r("#0f7a55" if acik else "#2a2744")))
        p.drawRoundedRect(govde, govde.height() / 2, govde.height() / 2)
        t = self.BOY - 10
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(r("#ffffff" if acik else "#9a97b8")))
        p.drawEllipse(QRectF(self.EN - t - 5 if acik else 5, y + 5, t, t))
        f = QFont(self.font())
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(r("#ffffff")))
        p.drawText(QRectF(8 if acik else t + 6, y, self.EN - t - 14, self.BOY), Qt.AlignCenter, "AÇIK" if acik else "KAPALI")
        p.setFont(self.font())
        p.setPen(QColor(T["text"]))
        p.drawText(QRectF(self.EN + 14, 0, self.width() - self.EN - 14, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())


def logo(boy):
    p = QPixmap(boy, boy)
    p.fill(Qt.transparent)
    p_ = QPainter(p)
    QSvgRenderer(str(Path(__file__).with_name("klipbot.svg"))).render(p_)
    p_.end()
    return p


def etiket(metin="", ad="", sar=True):
    e = QLabel(metin)
    e.setWordWrap(sar)
    if ad:
        e.setObjectName(ad)
    return e


DUGME_IKONU = (("Videoyu oluştur", "editler"), ("Yeni sürüm", "kaynak"), ("Güncellemeleri", "gecmis"), ("Kaydet", "kaynak"),
               ("Bu isteğe göre", "zeka"), ("Hazır talimatı", "zeka"), ("Kareden seç", "kurgu"), ("Rehber", "analiz"),
               ("Eksik", "kurulum"), ("İndirmeyi", "kurulum"), ("Duraklat", "duraklat"), ("Discord", "ayarlar"))


def dugme(metin, is_=None, ad="", ipucu=""):
    d = QPushButton(metin)
    d.setCursor(Qt.PointingHandCursor)
    simge = next((i for bas, i in DUGME_IKONU if metin.startswith(bas)), None)
    if simge:
        d.setIcon(ikon(simge, T["on"] if ad == "ana" else T["text"]))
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
        p_ = QPainter(self)
        p_.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        alan = QRectF(self.rect())
        yol = QPainterPath()
        yol.addRoundedRect(alan, 10, 10)
        p_.setClipPath(yol)
        g = QLinearGradient(0, 0, self.width(), self.height())
        r1, r2 = GECISLI[self.sira % len(GECISLI)]
        g.setColorAt(0, QColor(r1))
        g.setColorAt(1, QColor(r2))
        p_.fillRect(alan, g)
        if not self.resim.isNull():
            p = self.resim.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            p_.drawPixmap((self.width() - p.width()) // 2, (self.height() - p.height()) // 2, p)
        f = QFont(self.font())
        f.setBold(True)
        p_.setFont(f)
        for yazi, sagda in ((self.sol, False), (self.sag, True)):
            if yazi:
                en = p_.fontMetrics().horizontalAdvance(yazi) + 14
                k = QRectF(self.width() - en - 8 if sagda else 8, self.height() - 28 if sagda else 8, en, 20)
                p_.setPen(Qt.NoPen)
                p_.setBrush(QColor(r("#3ddc97" if yazi == "Seçili" else "#c0101218")))
                if yazi != "Seçili":
                    p_.setBrush(QColor(12, 13, 17, 200))
                p_.drawRoundedRect(k, 6, 6)
                p_.setPen(QColor(r("#05261a" if yazi == "Seçili" else "#ffffff")))
                p_.drawText(k, Qt.AlignCenter, yazi)
        if self.oynat:
            m = alan.center()
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(12, 13, 17, 210))
            p_.drawEllipse(m, 24, 24)
            p_.setBrush(QColor(r("#ffffff")))
            p_.drawPolygon([QPointF(m.x() - 7, m.y() - 10), QPointF(m.x() - 7, m.y() + 10), QPointF(m.x() + 11, m.y())])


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
        renk = r(SEKME_RENK[len(self.dugmeler) % len(SEKME_RENK)])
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
        p_ = QPainter(self)
        p_.setRenderHint(QPainter.Antialiasing)
        f = QFont(self.font())
        f.setPixelSize(11)
        p_.setFont(f)
        p_.setPen(QColor(r("#c3c9e6")))
        p_.drawText(QRectF(0, 2, 70, 16), Qt.AlignLeft, self.ad)
        p_.drawText(QRectF(0, 2, 70, 16), Qt.AlignRight, f"%{self.deger}")
        p_.setPen(Qt.NoPen)
        p_.setBrush(QColor(r("#3a4268")))
        p_.drawRoundedRect(QRectF(0, 21, 70, 4), 2, 2)
        p_.setBrush(QColor(self.renk))
        p_.drawRoundedRect(QRectF(0, 21, 70 * (self.deger or 0) / 100, 4), 2, 2)


def zaman_kodu(sn):
    return f"{int(sn // 60):02d}:{int(sn % 60):02d}.{int(sn * 10) % 10}"


class Zaman(QWidget):
    """Zaman cizgisi: saat cetveli, oynatma cizgisi, katmanlar; surukleyerek kirp, tasi, sirala."""
    secildi = Signal(int)
    degisecek = Signal()      # surukleme bir seyi degistirmeden hemen once (geri al icin)
    degisti = Signal()        # surukleme bitti
    konumlandi = Signal(float)
    gecis_secildi = Signal(int)
    menu = Signal(object)     # sag tik: ekran konumu
    KATMAN = (("yazi", "Yazı", "#8f6119"), ("efekt", "Efekt", "#6b52d0"), ("video", "Video", "#3467bb"),
              ("ses", "Ses", "#1e5c4c"), ("fx", "Ses FX", "#a3465a"), ("muzik", "Müzik", "#1b7459"))
    SOL, CETVEL = 66, 22

    def __init__(self):
        super().__init__()
        self.parcalar, self.secili, self.muzik, self.adlar = [], 0, "", {}
        self.kaynak = {}   # klip adi -> {"sure":..., "patlama":..., "tepe":...}
        self.resimler = {}  # (alan, klip) -> QPixmap
        self.px, self.konum, self.cek, self.birak_x = 30.0, 0.0, None, None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.boyla(False)

    def boyla(self, kisa):
        self.boylar = [16, 16, 34, 18, 16, 12] if kisa else [22, 22, 48, 28, 22, 16]
        self.setFixedHeight(self.CETVEL + sum(self.boylar) + 3 * len(self.boylar) + 4)
        self.update()

    def doldur(self, parcalar, secili):
        self.parcalar, self.secili = parcalar, secili
        self.boyutla()

    def boyutla(self):
        self.setMinimumWidth(int(self.SOL + self.toplam() * self.px + 40))
        self.update()

    def yakinlastir(self, px):
        self.px = max(6.0, min(200.0, float(px)))
        self.boyutla()

    # ---- olcek ----
    @staticmethod
    def sure(p):
        return max(0.2, (p["son"] - p["bas"]) / p.get("hiz", 1.0))

    def toplam(self):
        return sum(self.sure(p) for p in self.parcalar)

    def baslangic(self, i):
        return sum(self.sure(p) for p in self.parcalar[:i])

    def parca_at(self, sn):
        """(parca no, parcanin basindan saniye)"""
        x = 0.0
        for i, p in enumerate(self.parcalar):
            d = self.sure(p)
            if sn < x + d or i == len(self.parcalar) - 1:
                return i, max(0.0, min(sn - x, d))
            x += d
        return 0, 0.0

    def x(self, sn):
        return self.SOL + sn * self.px

    def y(self, ad):
        y = self.CETVEL
        for (k, _, _), boy in zip(self.KATMAN, self.boylar):
            if k == ad:
                return y, boy
            y += boy + 3

    # ---- parcanin ustundeki bloklar (kaynak saniyesi, parcanin basindan) ----
    def an(self, p):
        if p.get("an") is not None:
            return p["an"]
        k = self.kaynak.get(p.get("klip"))
        return kb.vurus_ani(k, p["bas"], p["son"]) if k and ("tepe" in k or "patlama" in k) else 0.0

    def bloklar(self, i):
        """[(tur, bas, sure)] saniye olarak parcanin icinde."""
        p, uz = self.parcalar[i], self.parcalar[i]["son"] - self.parcalar[i]["bas"]
        h, sonuc = p.get("hiz", 1.0), []
        if p.get("vurus") not in (None, "", "sade"):
            an = min(self.an(p), uz)
            sonuc.append(("efekt", an / h, max(0.3, min(1.2, uz - an)) / h))
        if p.get("yazi"):
            b = p.get("yazi_bas", 0.0) or 0.0
            sonuc.append(("yazi", min(b, uz) / h, max(0.3, min(p.get("yazi_sure") or uz - b, uz - b)) / h))
        if p.get("vses") not in (None, "", "oto", "yok"):
            an = p["ses_an"] if p.get("ses_an") is not None else min(self.an(p), uz)
            sonuc.append(("fx", min(an, uz) / h, max(0.3, min(0.9, uz - an)) / h))
        return sonuc

    def blok_kutusu(self, i, tur, bas, sure):
        y, boy = self.y(tur)
        return QRectF(self.x(self.baslangic(i) + bas), y, max(6, sure * self.px - 1), boy)

    def video_kutusu(self, i):
        y, boy = self.y("video")
        return QRectF(self.x(self.baslangic(i)), y, max(4, self.sure(self.parcalar[i]) * self.px - 2), boy)

    def vurulan(self, nokta):
        """(tur, parca, kenar) kenar: -1 sol, 1 sag, 0 govde."""
        for i in range(1, len(self.parcalar)):  # gecis isareti
            y, boy = self.y("video")
            if abs(nokta.x() - self.x(self.baslangic(i))) <= 7 and abs(nokta.y() - (y + boy / 2)) <= 9:
                return "gecis", i, 0
        for i in range(len(self.parcalar)):
            for tur, bas, sure in self.bloklar(i):
                k = self.blok_kutusu(i, tur, bas, sure)
                if k.contains(nokta):
                    kenar = -1 if nokta.x() - k.left() < 6 else 1 if k.right() - nokta.x() < 6 else 0
                    return tur, i, kenar if tur == "yazi" else 0
            k = self.video_kutusu(i)
            yses, boyses = self.y("ses")
            if k.left() <= nokta.x() <= k.right() and k.top() <= nokta.y() <= yses + boyses:
                kenar = -1 if nokta.x() - k.left() < 7 else 1 if k.right() - nokta.x() < 7 else 0
                return "video", i, kenar
        return None, -1, 0

    # ---- fare ----
    def mousePressEvent(self, olay):
        self.setFocus()
        n = olay.position()
        tur, i, kenar = self.vurulan(n)
        if olay.button() == Qt.RightButton:
            if i >= 0:
                self.secildi.emit(i)
            self.git((n.x() - self.SOL) / self.px)
            return self.menu.emit(olay.globalPosition().toPoint())
        if n.y() < self.CETVEL or tur is None:
            self.cek = ("konum",)
            return self.git((n.x() - self.SOL) / self.px)
        if tur == "gecis":
            return self.gecis_secildi.emit(i)
        self.secildi.emit(i)
        p = self.parcalar[i]
        bas = dict((t, (b, s)) for t, b, s in self.bloklar(i))
        self.cek = (tur, i, kenar, n.x(), dict(p), bas.get(tur), False)
        if tur == "video" and not kenar:
            self.git((n.x() - self.SOL) / self.px)

    def git(self, sn):
        self.konum = max(0.0, min(sn, self.toplam()))
        self.update()
        self.konumlandi.emit(self.konum)

    def mouseMoveEvent(self, olay):
        n = olay.position()
        if not self.cek:
            tur, _, kenar = self.vurulan(n)
            self.setCursor(Qt.SizeHorCursor if kenar else Qt.PointingHandCursor if tur else Qt.ArrowCursor)
            return
        if self.cek[0] == "konum":
            return self.git((n.x() - self.SOL) / self.px)
        tur, i, kenar, x0, eski, blok, basladi = self.cek
        if not basladi and abs(n.x() - x0) < 4:
            return
        if not basladi:
            self.degisecek.emit()
            self.cek = (tur, i, kenar, x0, eski, blok, True)
        p = self.parcalar[i]
        h = eski.get("hiz", 1.0)
        fark = (n.x() - x0) / self.px * h  # kaynak saniyesi
        uz = eski["son"] - eski["bas"]
        if tur == "video" and kenar:
            self.kirp(p, eski, kenar, fark)
        elif tur == "video":
            self.setCursor(Qt.ClosedHandCursor)
            j = self.parca_at((n.x() - self.SOL) / self.px)[0]
            self.birak_x = self.x(self.baslangic(j) + (self.sure(self.parcalar[j]) if j > i else 0)) if j != i else None
            return self.update()
        elif tur == "efekt":
            p["an"] = round(max(0.0, min(blok[0] * h + fark, uz - 0.2)), 2)
        elif tur == "fx":
            p["ses_an"] = round(max(0.0, min(blok[0] * h + fark, uz - 0.1)), 2)
        else:  # yazi: tasi ya da uzat
            b, s = blok[0] * h, blok[1] * h
            if kenar == -1:
                d = max(-b, min(fark, s - 0.3))
                b, s = b + d, s - d
            elif kenar == 1:
                s = max(0.3, min(s + fark, uz - b))
            else:
                b = max(0.0, min(b + fark, uz - s))
            p["yazi_bas"], p["yazi_sure"] = round(b, 2), round(s, 2)
        self.boyutla()

    def kirp(self, p, eski, kenar, fark):
        """Parcanin basini/sonunu kaynak klip sinirlari icinde degistirir; bloklar videodaki anda kalir."""
        sinir = (self.kaynak.get(p.get("klip")) or {}).get("sure", eski["son"])
        if kenar == 1:
            p["son"] = round(max(eski["bas"] + 1, min(eski["son"] + fark, sinir)), 2)
            return
        p["bas"] = round(max(0.0, min(eski["bas"] + fark, eski["son"] - 1)), 2)
        kayma = p["bas"] - eski["bas"]
        for ad in ("an", "ses_an", "yazi_bas"):
            if eski.get(ad) is not None:
                p[ad] = round(max(0.0, eski[ad] - kayma), 2)

    def mouseReleaseEvent(self, olay):
        cek, self.cek = self.cek, None
        self.birak_x = None
        self.update()
        self.setCursor(Qt.ArrowCursor)
        if not cek or cek[0] == "konum":
            return
        tur, i, kenar = cek[0], cek[1], cek[2]
        if tur == "video" and not kenar and cek[6]:  # surukleyip birak: siralama
            sn = (olay.position().x() - self.SOL) / self.px
            j = self.parca_at(sn)[0]
            if j != i:
                self.parcalar.insert(j, self.parcalar.pop(i))
                self.secildi.emit(j)
        if cek[6]:
            self.degisti.emit()

    def wheelEvent(self, olay):
        if olay.modifiers() & Qt.ControlModifier:
            self.yakinlastir(self.px * (1.2 if olay.angleDelta().y() > 0 else 1 / 1.2))
            olay.accept()
        else:
            olay.ignore()

    # ---- cizim ----
    def paintEvent(self, olay):
        p_ = QPainter(self)
        p_.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        sol_kayma = self.visibleRegion().boundingRect().left()
        f = QFont(self.font())
        f.setPixelSize(10)
        p_.setFont(f)
        adim = next((a for a in (0.5, 1, 2, 5, 10, 15, 30, 60, 120) if a * self.px >= 62), 300)
        sn = 0.0
        while self.x(sn) < self.width():  # cetvel
            x = self.x(sn)
            p_.setPen(QColor(r("#4a5380")))
            p_.drawLine(QPointF(x, 14), QPointF(x, self.CETVEL - 2))
            p_.setPen(QColor(r("#a7adc4")))
            p_.drawText(QPointF(x + 3, 12), zaman_kodu(sn))
            sn += adim
        for (k, _, _), boy in zip(self.KATMAN, self.boylar):
            y, _ = self.y(k)
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(r("#171a2a")))
            p_.drawRoundedRect(QRectF(self.SOL, y, self.width() - self.SOL, boy), 4, 4)
        f.setPixelSize(11)
        f.setBold(True)
        p_.setFont(f)

        def kutu(k, renk, yazi):
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(renk))
            p_.drawRoundedRect(k, 4, 4)
            p_.setPen(QColor(r("#ffffff")))
            p_.drawText(k.adjusted(5, 0, -3, 0), Qt.AlignVCenter | Qt.AlignLeft,
                       p_.fontMetrics().elidedText(yazi, Qt.ElideRight, int(max(0, k.width() - 8))))

        renk = {k: c for k, _, c in self.KATMAN}
        ses_adi = lambda v: kb.GECIS_SESLERI[v][0] if v in kb.GECIS_SESLERI else Path(v).stem
        yses, boyses = self.y("ses")
        for i, p in enumerate(self.parcalar):
            k = self.video_kutusu(i)
            p_.save()
            yol = QPainterPath()
            yol.addRoundedRect(k, 4, 4)
            p_.setClipPath(yol, Qt.IntersectClip)
            p_.fillRect(k, QColor(renk["video"]))
            serit = self.resimler.get(("serit", p.get("klip")))
            if serit and not serit.isNull():
                en = k.height() * 80 / 45
                x = k.left()
                while x < k.right():
                    kaynak_sn = p["bas"] + (x - k.left()) / self.px * p.get("hiz", 1.0)
                    n = min(max(0, int(kaynak_sn)), serit.width() // 80 - 1)
                    p_.drawPixmap(QRectF(x, k.top(), en, k.height()), serit, QRectF(n * 80, 0, 80, 45))
                    x += en
            p_.restore()
            etk = QRectF(k.left() + 3, k.top() + 3, min(70, k.width() - 6), 14)
            if etk.width() > 16:
                kutu(etk, "#c010121c", f"{i + 1} · {self.sure(p):.1f} sn")
            s = QRectF(k.left(), yses, k.width(), boyses)
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(renk["ses"]))
            p_.drawRoundedRect(s, 4, 4)
            dalga = self.resimler.get(("dalga", p.get("klip")))
            if dalga and not dalga.isNull():
                p_.drawPixmap(s, dalga, QRectF(p["bas"] * 20, 0, (p["son"] - p["bas"]) * 20, dalga.height()))
            for tur, bas, sure in self.bloklar(i):
                yazi = p["yazi"] if tur == "yazi" else ses_adi(p["vses"]) if tur == "fx" else " + ".join(
                    self.adlar.get(v, v) for v in p["vurus"].split("+"))
                kutu(self.blok_kutusu(i, tur, bas, sure), renk[tur], yazi)
        y, boy = self.y("video")
        for i in range(1, len(self.parcalar)):  # gecis isaretleri
            m = QPointF(self.x(self.baslangic(i)) - 1, y + boy / 2)
            p_.setPen(QPen(QColor(r("#10121c")), 1.5))
            p_.setBrush(QColor(r("#ffffff" if self.parcalar[i].get("gecis", "oto") != "kes" else "#6b7295")))
            p_.drawPolygon([QPointF(m.x() - 7, m.y()), QPointF(m.x(), m.y() - 8), QPointF(m.x() + 7, m.y()), QPointF(m.x(), m.y() + 8)])
        if self.parcalar:
            if self.muzik:
                ym, bm = self.y("muzik")
                kutu(QRectF(self.SOL, ym, self.toplam() * self.px, bm), renk["muzik"], self.muzik)
            i = min(self.secili, len(self.parcalar) - 1)
            k = self.video_kutusu(i)
            p_.setPen(QPen(QColor(r("#ffffff")), 2))
            p_.setBrush(Qt.NoBrush)
            p_.drawRoundedRect(QRectF(k.left(), k.top() - 1, k.width(), yses + boyses - k.top() + 2), 5, 5)
        if self.birak_x is not None:  # surukleme: parcanin birakilacagi yer
            p_.setPen(QPen(QColor(r("#4cc2ff")), 3))
            p_.drawLine(QPointF(self.birak_x, self.CETVEL), QPointF(self.birak_x, self.height()))
        x = self.x(self.konum)  # oynatma cizgisi
        p_.setPen(QPen(QColor(r("#ff9f43")), 2))
        p_.drawLine(QPointF(x, 4), QPointF(x, self.height() - 2))
        p_.setPen(Qt.NoPen)
        p_.setBrush(QColor(r("#ff9f43")))
        p_.drawPolygon([QPointF(x - 6, 2), QPointF(x + 6, 2), QPointF(x, 11)])
        # katman adlari kaydirmada yerinde kalir
        p_.setBrush(QColor(r("#1e2336")))
        p_.drawRect(QRectF(sol_kayma, self.CETVEL, self.SOL - 3, self.height()))
        p_.setPen(QColor(r("#c3c9e6")))
        for (k, ad, _), boy in zip(self.KATMAN, self.boylar):
            y, _ = self.y(k)
            p_.drawText(QRectF(sol_kayma, y, self.SOL - 6, boy), Qt.AlignVCenter, ad)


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
        p_ = QPainter(self)
        p_.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        k = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p_.setPen(QPen(QColor(r("#8b7cff" if self.isChecked() else "#4a5380" if self.n is not None else "#2a3048")), 2))
        p_.setBrush(QColor(r("#2b3150" if self.isChecked() else "#20253a")))
        p_.drawRoundedRect(k, 9, 9)
        alan = QRectF(5, 5, self.width() - 10, 62)
        if self.serit.isNull():
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(r("#171a2a")))
            p_.drawRoundedRect(alan, 6, 6)
            p_.setPen(QColor(r("#8b91ad")))
            p_.drawText(alan, Qt.AlignCenter, self.bos)
        elif self.serit.height() == kb.ORNEK_BOY:
            yol = QPainterPath()
            yol.addRoundedRect(alan, 6, 6)
            p_.save()
            p_.setClipPath(yol)
            kare_ciz(p_, alan, self.serit, self.n or 0)
            p_.restore()
        else:  # ses: dalga sekli, calarken uzerinde cizgi ilerler
            p_.drawPixmap(alan, self.serit, QRectF(self.serit.rect()))
            if self.n is not None:
                x = alan.left() + alan.width() * (self.n % 8) / 8
                p_.fillRect(QRectF(x, alan.top(), 2, alan.height()), QColor(r("#ffffff")))
        f = QFont(self.font())
        f.setPixelSize(11)
        f.setBold(True)
        p_.setFont(f)
        p_.setPen(QColor(r("#e4e7f5")))
        p_.drawText(QRectF(4, 70, self.width() - 8, 22), Qt.AlignCenter, p_.fontMetrics().elidedText(self.ad, Qt.ElideRight, self.width() - 8))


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
        p_ = QPainter(self)
        p_.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        boy = max(1.0, self.height() - 30.0)
        en = min(self.width(), boy * kb.ORNEK_EN / kb.ORNEK_BOY)
        alan = QRectF((self.width() - en) / 2, 0, en, en * kb.ORNEK_BOY / kb.ORNEK_EN)
        if not self.serit.isNull():
            kare_ciz(p_, alan, self.serit, self.n)
        p_.setPen(QColor(r("#ffffff")))
        p_.drawText(QRectF(0, alan.bottom() + 6, self.width(), 22), Qt.AlignCenter, self.ad)
