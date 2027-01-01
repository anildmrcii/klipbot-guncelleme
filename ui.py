"""Tema ve ortak parcalar: renkler, ikonlar, kart, video oynatici."""
import math
import os
import re
import threading
import time
from pathlib import Path

from PySide6.QtCore import (Qt, QByteArray, QUrl, QSize, QRectF, QPointF, QPoint, QRect, Signal, QObject, QTimer, QEvent,
                            QVariantAnimation, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup)
from PySide6.QtGui import QImage, QIcon, QPixmap, QPainter, QPainterPath, QColor, QPen, QFont, QLinearGradient
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QWidget, QSlider, QScrollArea, QSizePolicy, QCheckBox,
                               QStackedWidget, QButtonGroup, QAbstractButton)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QVideoSink
from PySide6.QtMultimediaWidgets import QVideoWidget

import klipbot as kb

MOR, MINT, SARI, MAVI, KIRMIZI, SOLUK = "#7c5cff", "#3ddc97", "#ffcf4d", "#53c7ff", "#ff5a6e", "#c3c9e6"

STIL = """
* { font-family: "Inter", "Segoe UI", sans-serif; font-size: 12px; color: #f4f5fc; outline: 0; }
QMainWindow, QDialog, QScrollArea, #sayfa { background: #10121c; border: 0; }
QMenuBar { background: #171a2a; border-bottom: 1px solid #2a3048; padding: 2px; }
QMenuBar::item { padding: 5px 11px; border-radius: 6px; background: transparent; }
QMenuBar::item:selected, QMenu::item:selected { background: #3a4166; }
QMenu { background: #1e2336; border: 1px solid #3a4166; border-radius: 12px; padding: 6px; }
QMenu::item { padding: 8px 30px 8px 14px; border-radius: 8px; margin: 1px 0; }
QMenu::item:selected { background: #343b63; color: @accent; }
QMenu::separator { height: 1px; background: #2a3048; margin: 5px 8px; }
#yan { background: #171a2a; border-right: 1px solid #2a3048; }
#yan QToolButton { background: transparent; border: 0; border-left: 3px solid transparent; border-radius: 10px; padding: 0; }
#yan QToolButton:hover { background: #242a40; }
#yan QToolButton:checked { background: #343b63; }
#kart[uzerinde="true"] { border-color: @accent; }
#hat { background: #171a2a; border-top: 1px solid #2a3048; }
#adim { border-radius: 10px; padding: 2px 9px; font-size: 11px; color: #8b91ad; border: 1px solid transparent; }
#adim[durum="bitti"] { color: #c3c9db; }
#adim[durum="simdi"] { color: @accent; border-color: @accent; background: #343b63; font-weight: 600; }
#sayfabasi { font-size: 17px; font-weight: 700; }
#komut { background: #1e2336; border: 1px solid #2a3048; border-radius: 9px; padding: 5px 10px; min-width: 220px; }
#ust { background: #10121c; border-bottom: 1px solid #2a3048; }
#kart { background: #1e2336; border: 1px solid #2a3048; border-radius: 12px; }
#baslik { font-size: 24px; font-weight: 700; }
#altbaslik { font-size: 13px; font-weight: 700; color: @text; }
#soluk { color: #c3c9e6; }
#bilgi { background: #1e2336; border: 1px solid #3a4166; border-radius: 10px; padding: 10px 12px; color: #c3c9db; }
#rozet { background: #242a40; border-radius: 10px; padding: 4px 10px; font-weight: 600; }
QPushButton { background: #242a40; border: 1px solid #3a4166; border-radius: 8px; padding: 5px 12px; font-weight: 600; min-height: 16px; }
QPushButton:hover { border-color: #4a5380; background: #2b3150; }
QPushButton:pressed { padding: 6px 10px 4px 12px; }
QPushButton#ana { background: @accent; border-color: @accent; color: @on; }
QPushButton#ana:hover { border-color: @text; }
QPushButton#mint { background: #1f6f5a; border-color: #2a9477; color: #ffffff; }
QPushButton#sari { background: #7a5a1c; border-color: #a9801f; color: #ffffff; }
QPushButton#mavi { background: #2b5590; border-color: #3b78d8; color: #ffffff; }
QPushButton#tehlike { background: #242a40; border-color: #7a3a4a; color: #ff9aa6; }
QPushButton:disabled { color: #7a82a6; background: #141720; border-color: #222634; }
QPushButton#cip { border-radius: 12px; padding: 4px 11px; background: transparent; }
QPushButton#cip:checked { background: #343b63; border-color: #7c5cff; color: @accent; }
QPushButton#sekme { background: transparent; border: 0; border-bottom: 2px solid transparent; border-radius: 0; color: #c3c9e6; padding: 8px 12px; }
QPushButton#sekme:checked { color: @text; border-bottom-color: #7c5cff; }
QPushButton#yanliste { background: transparent; border: 0; text-align: left; padding: 10px 14px; }
QPushButton#yanliste:checked { background: #343b63; }
#satir { background: #1e2336; border: 1px solid #2a3048; border-radius: 12px; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit { background: #10121c; border: 1px solid #2a3048; border-radius: 8px; padding: 4px 8px; selection-background-color: #7c5cff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus { border-color: #7c5cff; }
QComboBox QAbstractItemView { background: #1e2336; border: 1px solid #3a4166; selection-background-color: #343b63; }
QCheckBox#cip { background: transparent; border: 1px solid #4a4580; border-radius: 14px; padding: 6px 12px; color: #9a97b8; }
QCheckBox#cip:hover { border-color: #b9a8ff; }
QCheckBox#cip:focus { border-color: #ffcf4d; }
QCheckBox#cip:checked { background: #343b63; border-color: @accent; color: @accent; font-weight: 700; }
QCheckBox#cip::indicator { width: 0; height: 0; }
QListWidget, QTableWidget, QTreeWidget { background: #171a2a; border: 1px solid #2a3048; border-radius: 10px; gridline-color: #242a40; alternate-background-color: #1e2336; }
QListWidget::item, QTreeWidget::item { padding: 6px; }
QListWidget::item:selected, QTableWidget::item:selected, QTreeWidget::item:selected { background: #343b63; }
QHeaderView::section { background: #171a2a; color: #c3c9e6; border: 0; border-bottom: 1px solid #2a3048; padding: 7px; }
QTabWidget::pane { border: 0; }
QTabBar::tab { background: transparent; border: 0; border-bottom: 2px solid transparent; padding: 7px 12px; margin-right: 4px; color: #c3c9e6; font-weight: 600; }
QTabBar::tab:selected { color: @text; border-bottom-color: @accent; }
QProgressBar { background: #242a40; border: 0; border-radius: 5px; max-height: 10px; text-align: center; color: transparent; }
QProgressBar::chunk { background: @accent; border-radius: 5px; }
QSlider::groove:horizontal { height: 4px; background: #3a4166; border-radius: 2px; }
QSlider::sub-page:horizontal { background: @accent; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: @text; }
QSlider::groove:vertical { width: 4px; background: #3a4166; border-radius: 2px; }
QSlider::add-page:vertical { background: @accent; border-radius: 2px; }
QSlider::handle:vertical { height: 10px; margin: 0 -6px; border-radius: 3px; background: @text; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar:horizontal { background: transparent; height: 8px; }
QScrollBar::handle:horizontal { background: #3a4166; border-radius: 4px; min-width: 30px; }
QScrollBar::handle:vertical { background: #3a4166; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QToolTip { background: #1e2336; border: 1px solid #3a4166; }
QCheckBox::indicator { width: 14px; height: 14px; border-radius: 4px; border: 1px solid #3a4166; background: #10121c; }
QCheckBox::indicator:checked { background: @accent; border-color: @accent; image: url(@tik); }
QCheckBox#cip::indicator, QCheckBox#cip::indicator:checked { width: 0; height: 0; border: 0; }
"""

# ad: bg panel card line line2 btn sel hover text muted accent on (accent ustundeki yazi)
TEMALAR = {
    "Grafit": "#0a0b0e #0d0f13 #111318 #20242d #2a2f39 #15181e #1c2029 #1a1d24 #e9ecf2 #a3aab8 #b6f24a #0a0b0e",
    "Kehribar": "#100f0d #1c1a17 #24211d #2b2723 #494239 #292521 #3b2e14 #3a352e #efe9df #b3a999 #ffb224 #221600",
    "Neon Mor": "#0e0b14 #1a1624 #221d2f #29233a #463d5c #272137 #33264f #383049 #eeeaf7 #b0a6c8 #b18cff #170a33",
    "Turkuaz": "#0b1112 #172123 #1e2a2d #253336 #3d5256 #223033 #173b39 #304144 #e6f0f0 #9fb5b7 #2ed3c0 #03201d",
    "Açık": "#ececf0 #f5f5f7 #ffffff #d5d5db #b5b5be #ffffff #d6e5fb #e1e1e7 #1b1b20 #4c4c56 #0f56c4 #ffffff",
}
if not kb.ayarlar().get("arayuz_v2"):  # yeni arayuzun renkleri Grafit'te: guncellemeden sonra bir kez Grafit'e gecilir
    try:
        kb.kaydet({**kb.ayarlar(), "tema": "Grafit", "arayuz_v2": True})
    except OSError:
        pass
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


def _tik_dosyasi():
    """Secim kutusunun tik isareti: Qt stil dosyasi resmi dosyadan okur; gecici klasore bir kez yazilir."""
    import tempfile
    yol = Path(tempfile.gettempdir()) / f"klipbot_tik_{T['on'].lstrip('#')}.svg"
    try:
        if not yol.exists():
            yol.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 14 14"><path d="M3 7.2l2.6 2.6L11 4.4" fill="none" '
                           f'stroke="{T["on"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>', encoding="utf-8")
        return yol.as_posix()
    except OSError:
        return ""


STIL = cevir(STIL).replace("url(@tik)", f"url({_tik_dosyasi()})" if _tik_dosyasi() else "none")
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


class RehberResmi(QWidget):
    """Rehber adiminin hareketli cizimi: kesme, yuze yaklasma ya da gecis."""

    def __init__(self):
        super().__init__()
        self.tur, self.an = "kes", 0.0
        self.setFixedHeight(130)
        self.saat = QTimer(self, interval=30, timeout=self.ilerlet)
        self.saat.start()

    def ilerlet(self):
        self.an = (self.an + 0.018) % 1.0
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        W, H = self.width(), self.height()
        git = abs(self.an * 2 - 1)  # 1 -> 0 -> 1
        def kutu(x, y, en, boy, renk):
            p.setBrush(QColor(renk))
            p.drawRoundedRect(QRectF(x, y, en, boy), 6, 6)
        if self.tur == "kes":  # cizgi yaklasir, klip ikiye ayrilir
            ara = 14 * max(0.0, self.an - 0.5) * 2
            kutu(20, H / 2 - 18, W / 2 - 20 - ara / 2, 36, MAVI)
            kutu(W / 2 + ara / 2, H / 2 - 18, W / 2 - 20 - ara / 2, 36, MAVI)
            p.setPen(QPen(QColor(SARI), 3, Qt.DashLine))
            p.drawLine(QPointF(W / 2, H * min(1.0, self.an * 2) - H), QPointF(W / 2, H * min(1.0, self.an * 2)))
        elif self.tur == "yakin":
            kat = 1 + 0.35 * (1 - git)
            p.setClipRect(QRectF(W / 2 - 75, 12, 150, H - 24))
            kutu(W / 2 - 75, 12, 150, H - 24, MOR)
            p.translate(W / 2, H / 2)
            p.scale(kat, kat)
            p.setBrush(QColor("#f4d0ae"))
            p.drawEllipse(QPointF(0, -10), 18, 18)
            kutu(-30, 14, 60, 40, "#1f2337")
        else:  # iki klip arasindan gecen perde
            kutu(20, 28, W / 2 - 28, H - 56, MINT)
            kutu(W / 2 + 8, 28, W / 2 - 28, H - 56, KIRMIZI)
            kutu(20 + (W - 58) * (1 - git), 14, 18, H - 28, SARI)


class Bildirim(QFrame):
    """Sag altta kendiliginden kaybolan bildirim; istenirse tek eylem dugmesi."""
    RENK = {"tamam": "#3ddc97", "hata": "#ff6b5a", "uyari": "#ffb86b", "bilgi": "@accent"}

    def __init__(self, ust, metin, tur="bilgi", eylem=None, eylem_adi="", sure=6000):
        super().__init__(ust)
        self.setObjectName("bildirim")
        renk = cevir(self.RENK.get(tur, "@accent"))
        self.setStyleSheet(cevir(f"#bildirim{{background:#1e2336;border:1px solid #3a4166;border-left:3px solid {renk};border-radius:10px}}"
                                 "#bildirim QLabel{background:transparent;border:0}"))
        h = QHBoxLayout(self)
        h.setContentsMargins(12, 10, 8, 10)
        h.setSpacing(10)
        yazi = QLabel(metin)
        yazi.setWordWrap(True)
        yazi.setMaximumWidth(330)
        yazi.setMinimumWidth(min(330, yazi.fontMetrics().horizontalAdvance(metin) + 4))
        h.addWidget(yazi, 1)
        if eylem:
            d = QPushButton(eylem_adi)
            d.setCursor(Qt.PointingHandCursor)
            d.clicked.connect(lambda: (eylem(), self.kapat()))
            h.addWidget(d)
        kapa = QPushButton("×")
        kapa.setAccessibleName("Bildirimi kapat")
        kapa.setFixedSize(24, 24)
        kapa.setStyleSheet("padding:0;border:0;background:transparent;font-size:15px")
        kapa.clicked.connect(self.kapat)
        h.addWidget(kapa)
        self.adjustSize()
        QTimer.singleShot(sure, self.kapat)

    def kapat(self):
        try:
            ust = self.parent()
            self.hide()
            self.deleteLater()
            if ust is not None and hasattr(ust, "bildirim_diz"):
                QTimer.singleShot(0, ust.bildirim_diz)
        except RuntimeError:  # zaten silindi
            pass


class BosDurum(QFrame):
    """Bos sayfa: ne olacagini anlatan kisa yazi ve tek bir baslat dugmesi."""

    def __init__(self, baslik, metin, dugme_yazi="", is_=None, simge="kaynak"):
        super().__init__()
        self.setObjectName("bos")
        self.setStyleSheet("#bos{background:#1e2336;border:1px dashed #3a4166;border-radius:14px}#bos QLabel{background:transparent;border:0}")
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 28, 24, 28)
        v.setSpacing(10)
        i = QLabel()
        i.setPixmap(ikon(simge, T["accent"], 96).pixmap(34, 34))
        i.setAlignment(Qt.AlignCenter)
        b = QLabel(baslik)
        b.setAlignment(Qt.AlignCenter)
        b.setStyleSheet("font-size:17px;font-weight:700")
        self.yazi = QLabel(metin)
        self.yazi.setWordWrap(True)
        self.yazi.setAlignment(Qt.AlignCenter)
        self.yazi.setStyleSheet("color:#a7adc4")
        for w in (i, b):
            v.addWidget(w, 0, Qt.AlignHCenter)
        v.addWidget(self.yazi)  # hizasiz: uzun yazi satir kaydirinca boyu dogru hesaplansin
        if is_:
            self.dugme = QPushButton(dugme_yazi)
            self.dugme.setObjectName("ana")
            self.dugme.setCursor(Qt.PointingHandCursor)
            self.dugme.clicked.connect(is_)
            v.addWidget(self.dugme, 0, Qt.AlignHCenter)
        v.addStretch(1)

    def setText(self, metin):  # eski etiket gibi kullanilabilsin
        self.yazi.setText(metin)


class Anahtar(QCheckBox):
    """Ac/kapa dugmesi: topuz saga/sola gecer, ustunde ACIK / KAPALI yazar."""
    EN, BOY = 36, 20

    def __init__(self, yazi=""):
        super().__init__(yazi)
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        en = self.EN + (self.fontMetrics().horizontalAdvance(self.text()) + 12 if self.text() else 0)
        return QSize(en, self.BOY + 8)

    minimumSizeHint = sizeHint

    def hitButton(self, nokta):
        return self.rect().contains(nokta)

    def paintEvent(self, olay):
        acik = self.isChecked()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = (self.height() - self.BOY) / 2
        govde = QRectF(1, y + 1, self.EN - 2, self.BOY - 2)
        p.setPen(QPen(QColor(r("#ffcf4d")), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor(T["accent"] if acik else T["line2"]))
        p.drawRoundedRect(govde, govde.height() / 2, govde.height() / 2)
        t = self.BOY - 6
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T["on"] if acik else T["muted"]))
        p.drawEllipse(QRectF(self.EN - t - 3 if acik else 3, y + 3, t, t))
        p.setPen(QColor(T["text"]))
        p.drawText(QRectF(self.EN + 10, 0, self.width() - self.EN - 10, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())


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


ANIM = bool(kb.ayarlar().get("animasyon", True))  # yavas sanal makinede Ayarlar'dan kapatilir


def _egri(a, ms, bitis=QEasingCurve.OutCubic):
    a.setDuration(ms if ANIM else 0)
    a.setEasingCurve(bitis)
    return a


def canlandir(w, ms, fn, bas=0.0, son=1.0, bitti=None):
    """0..1 arasi bir degeri ms boyunca fn'e verir; animasyon kapaliysa hemen sona atlar."""
    eski = getattr(w, "_anim", None)
    if not ANIM:  # kapaliyken beklemeden son hale
        if eski is not None:
            eski.stop()
        fn(float(son))
        if bitti:
            bitti()
        return None
    if eski is not None:
        bas = eski.currentValue() if eski.state() == QVariantAnimation.Running else bas
        eski.stop()
    a = w._anim = _egri(QVariantAnimation(w), ms)
    a.setStartValue(float(bas))
    a.setEndValue(float(son))
    a.valueChanged.connect(fn)
    if bitti:
        a.finished.connect(bitti)
    a.start()
    return a


class _Canli(QObject):
    """Karta fare gelince golge buyur, kenar vurgu rengine doner; gidince geri iner."""

    def eventFilter(self, w, olay):
        t = olay.type()
        if t in (QEvent.Enter, QEvent.Leave) and w.isEnabled():
            gir = t == QEvent.Enter
            if gir and not isinstance(w.graphicsEffect(), QGraphicsDropShadowEffect):
                g = QGraphicsDropShadowEffect(w)
                g.setOffset(0, 0)
                g.setBlurRadius(0)
                w.setGraphicsEffect(g)
            g = w.graphicsEffect()
            renk = QColor(T["accent"])

            def boya(x, g=g):
                try:
                    renk.setAlphaF(0.35 * x)
                    g.setColor(renk)
                    g.setBlurRadius(28 * x)
                    g.setOffset(0, 6 * x)
                except RuntimeError:
                    pass

            def bitti():  # golge boyamayi yavaslatir: duruyorsa kaldir
                if not w.underMouse():
                    w.setGraphicsEffect(None)
            w.setProperty("uzerinde", gir)
            w.style().unpolish(w)
            w.style().polish(w)
            canlandir(w, 180 if gir else 240, boya, 0.0 if gir else 1.0, 1.0 if gir else 0.0, None if gir else bitti)
        return False


_CANLI = _Canli()


def canli(w):
    """Bir karta uzerine gelince kalkma efekti verir."""
    w.installEventFilter(_CANLI)
    w.setAttribute(Qt.WA_Hover)
    return w


def sayi_yaz(etiket_, deger, sonek=""):
    """Sayac kartinda sayiyi 0'dan degerine sayarak yazar; sayi degilse dogrudan yazar."""
    if not isinstance(deger, int) or etiket_.property("deger") == deger:
        etiket_.setText(f"{deger}{sonek}" if isinstance(deger, int) else str(deger))
        etiket_.setProperty("deger", deger if isinstance(deger, int) else None)
        return
    bas = etiket_.property("deger") or 0
    etiket_.setProperty("deger", deger)
    canlandir(etiket_, 600, lambda x: etiket_.setText(f"{round(bas + (deger - bas) * x)}{sonek}"))


def belir(w, ms=220, kay=14):
    """Sayfa ya da kutu: asagidan kayarak ve saydamliktan belirir."""
    if not ANIM or not w.isVisible():
        return
    if not w.findChildren(QVideoWidget):  # video yuzeyi saydamlik efektiyle bozulur
        e = QGraphicsOpacityEffect(w)
        w.setGraphicsEffect(e)
        canlandir(w, ms, e.setOpacity, bitti=lambda: w.setGraphicsEffect(None))
    hedef = w.pos()
    kayma = _egri(QPropertyAnimation(w, b"pos", w), ms + 60)
    kayma.setStartValue(hedef + QPoint(0, kay))
    kayma.setEndValue(hedef)
    kayma.start(QPropertyAnimation.DeleteWhenStopped)


class Isaretci(QFrame):
    """Secili dugmenin yanina/altina kayan vurgu cizgisi (yan serit ve sekmeler)."""

    def __init__(self, ust, dikey):
        super().__init__(ust)
        self.dikey = dikey
        self.setStyleSheet(cevir("background:@accent;border-radius:2px"))
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def git(self, d):
        if d is None or not d.isVisible():
            return self.hide()
        r_ = QRect(d.mapTo(self.parentWidget(), QPoint(0, 0)), d.size())
        hedef = QRect(r_.left() - 8, r_.top() + 10, 3, r_.height() - 20) if self.dikey else QRect(r_.left() + 8, r_.bottom() - 1, r_.width() - 16, 2)
        if not self.isVisible():
            self.setGeometry(hedef)
            self.show()
            self.raise_()
            return
        a = _egri(QPropertyAnimation(self, b"geometry", self), 260, QEasingCurve.OutBack if self.dikey else QEasingCurve.OutCubic)
        a.setEndValue(hedef)
        a.start(QPropertyAnimation.DeleteWhenStopped)
        self.raise_()


class Fisilti(QLabel):
    """Yan seritte ikonun uzerine gelince yanina kayarak cikan sayfa adi."""

    def __init__(self, ust):
        super().__init__(ust)
        self.setStyleSheet(cevir("background:#1e2336;border:1px solid #3a4166;border-radius:8px;padding:6px 11px;font-weight:600"))
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.etki = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.etki)
        self.hide()

    def goster(self, d, yazi):
        self.setText(yazi)
        self.adjustSize()
        p = d.mapTo(self.parentWidget(), QPoint(d.width() + 10, (d.height() - self.height()) // 2))
        self.show()
        self.raise_()
        canlandir(self, 160, lambda x: (self.etki.setOpacity(x), self.move(p.x() - round(10 * (1 - x)), p.y())))

    def gizle(self):
        if self.isVisible():
            canlandir(self, 120, self.etki.setOpacity, 1.0, 0.0, self.hide)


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
        self.h = 0.0  # fare uzerindeyken 1: hafif yakinlasir, oynat dugmesi buyur

    def enterEvent(self, olay):
        canlandir(self, 220, self._h, self.h, 1.0)

    def leaveEvent(self, olay):
        canlandir(self, 260, self._h, self.h, 0.0)

    def _h(self, x):
        self.h = x
        self.update()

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
            p = self.resim.scaled(self.size() * (1 + 0.06 * self.h), Qt.KeepAspectRatioByExpanding,
                                  Qt.FastTransformation if 0 < self.h < 1 else Qt.SmoothTransformation)
            p_.drawPixmap((self.width() - p.width()) // 2, (self.height() - p.height()) // 2, p)
        if self.h:
            alt = QLinearGradient(0, self.height() * 0.4, 0, self.height())
            alt.setColorAt(0, QColor(0, 0, 0, 0))
            alt.setColorAt(1, QColor(0, 0, 0, round(150 * self.h)))
            p_.fillRect(alan, alt)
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
            m, h = alan.center(), self.h
            p_.setPen(Qt.NoPen)
            p_.setOpacity(0.55 + 0.45 * h)
            zemin = QColor(T["accent"]) if h > 0.5 else QColor(12, 13, 17, 210)
            p_.setBrush(zemin)
            yari = 22 + 6 * h
            p_.drawEllipse(m, yari, yari)
            p_.setBrush(QColor(T["on"]) if h > 0.5 else QColor(r("#ffffff")))
            b_ = 1 + 0.2 * h
            p_.drawPolygon([QPointF(m.x() - 7 * b_, m.y() - 10 * b_), QPointF(m.x() - 7 * b_, m.y() + 10 * b_), QPointF(m.x() + 11 * b_, m.y())])
            p_.setOpacity(1)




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
        self.isaret = Isaretci(self, yan)

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        QTimer.singleShot(0, lambda: self.isaret.git(self.grup.checkedButton()) if self.isaret.isVisible() or self.isVisible() else None)

    def showEvent(self, olay):
        super().showEvent(olay)
        QTimer.singleShot(0, lambda: self.isaret.git(self.grup.checkedButton()))

    def addTab(self, w, ad):
        d = dugme(ad, ad="yanliste" if self.yan else "sekme")
        d.setCheckable(True)
        if self.yan:  # tek vurgu rengi: secili sekme koyu zeminde, vurgu yazili
            d.setStyleSheet("QPushButton{text-align:left;border:0;border-radius:8px;background:transparent;padding:9px 12px;color:#c3c9e6;font-weight:500}"
                            "QPushButton:hover{background:#232a47}QPushButton:checked{background:#343b63;color:@text;font-weight:700}")
        else:
            d.setStyleSheet("QPushButton{background:transparent;border:0;border-bottom:2px solid transparent;border-radius:0;color:#c3c9e6;padding:7px 12px;font-weight:500}"
                            "QPushButton:hover{color:@text}QPushButton:checked{color:@text;font-weight:700}")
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
        degisti = self.yigin.currentIndex() != i
        self.yigin.setCurrentIndex(i)
        self.isaret.git(self.dugmeler[i])
        if degisti:
            belir(self.yigin.currentWidget(), 180, 8)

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
    """Ust cubuktaki "CPU %9" yazisi. Deger yoksa gizli."""

    def __init__(self, ad, renk):
        super().__init__()
        self.ad, self.renk, self.deger = ad, renk, None
        self.setFixedSize(62, 20)
        self.hide()

    def koy(self, deger):
        self.deger = deger
        self.setVisible(deger is not None and not getattr(self, "gizli", False))  # dar pencerede gizli
        self.update()

    def paintEvent(self, olay):
        p_ = QPainter(self)
        f = QFont(self.font())
        f.setPixelSize(12)
        p_.setFont(f)
        p_.setPen(QColor(r("#a7adc4")))
        p_.drawText(QRectF(0, 0, 62, 20), Qt.AlignVCenter | Qt.AlignLeft, self.ad)
        f.setBold(True)
        p_.setFont(f)
        p_.setPen(QColor(r(self.renk)))
        p_.drawText(QRectF(28, 0, 34, 20), Qt.AlignVCenter | Qt.AlignLeft, f"%{self.deger}")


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
    bol_istegi = Signal()     # jilet araci
    kaydir = Signal(int)      # el araci
    arac = "V"
    # (tur, ad, renk, kisa ad)
    KATMAN = (("yazi", "Yazı", "#a99bff", "V3"), ("yuz", "Yüz", "#8a7fd6", "V2"), ("video", "Oyun", "#a5d65a", "V1"),
              ("ses", "Oyun sesi", "#5fd3a5", "A1"), ("muzik", "Müzik", "#8b93a3", "A2"), ("fx", "Efekt sesi", "#ff9a7a", "A3"))
    SOL, CETVEL = 164, 24
    KATMAN_TUSU = {"yazi": "G", "yuz": "G", "ses": "M", "muzik": "M", "fx": "M"}  # G gizle, M sustur; oyun katmani gizlenmez
    katman_degisti = Signal(str, str)  # katman, "kapali" | "kilitli"
    def __init__(self):
        super().__init__()
        self.parcalar, self.secili, self.muzik, self.adlar = [], 0, "", {}
        self.kaynak = {}   # klip adi -> {"sure":..., "patlama":..., "tepe":...}
        self.resimler = {}  # (alan, klip) -> QPixmap
        self.px, self.konum, self.cek, self.birak_x = 30.0, 0.0, None, None
        self.kapali, self.kilitli, self.isaretler, self.yapisma = set(), set(), [], True
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.boyla(False)

    def boyla(self, kisa):
        self.boylar = [22] * 6 if kisa else [36] * 6
        self.setFixedHeight(self.CETVEL + sum(self.boylar) + len(self.boylar) + 4)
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
        if ad == "efekt":  # efekt, oyun klibinin ust seridinde durur
            y, boy = self.y("video")
            return y + 2, max(11, boy * 2 // 5)
        y = self.CETVEL
        for (k, *_), boy in zip(self.KATMAN, self.boylar):
            if k == ad:
                return y, boy
            y += boy + 1

    # ---- parcanin ustundeki bloklar (kaynak saniyesi, parcanin basindan) ----
    def an(self, p):
        if p.get("an") is not None:
            return p["an"]
        k = self.kaynak.get(p.get("klip"))
        return kb.vurus_ani(k, p["bas"], p["son"]) if k and ("tepe" in k or "patlama" in k) else 0.0

    def yapis(self, sn):
        """Yapisma acikken 8 piksel yakindaki parca siniri, isaret ya da oynatma cizgisine ceker."""
        if not self.yapisma:
            return sn
        noktalar = [self.baslangic(i) for i in range(len(self.parcalar) + 1)] + list(self.isaretler)
        if not self.cek or self.cek[0] != "konum":
            noktalar.append(self.konum)
        yakin = min(noktalar, key=lambda n: abs(n - sn), default=sn)
        return yakin if abs(yakin - sn) * self.px <= 8 else sn

    def baslik_tuslari(self, sol):
        """{(katman, tur): kutu} katman basligindaki gizle/sustur ve kilit dugmeleri."""
        kutular = {}
        for k, *_ in self.KATMAN:
            y, boy = self.y(k)
            en = min(20, boy - 4)
            if k in self.KATMAN_TUSU:
                kutular[k, "kapali"] = QRectF(sol + self.SOL - 52, y + (boy - en) / 2, 22, en)
            kutular[k, "kilitli"] = QRectF(sol + self.SOL - 27, y + (boy - en) / 2, 22, en)
        return kutular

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
            ust, _ = self.y("yuz")
            yses, boyses = self.y("ses")
            if k.left() <= nokta.x() <= k.right() and ust <= nokta.y() <= yses + boyses:
                kenar = -1 if nokta.x() - k.left() < 7 else 1 if k.right() - nokta.x() < 7 else 0
                return "video", i, kenar
        return None, -1, 0

    # ---- fare ----
    def mousePressEvent(self, olay):
        self.setFocus()
        n = olay.position()
        sol = self.visibleRegion().boundingRect().left()
        if n.x() < sol + self.SOL:  # katman basligi
            for (kat, ne), kutu_ in self.baslik_tuslari(sol).items():
                if kutu_.contains(n) and olay.button() == Qt.LeftButton:
                    self.katman_degisti.emit(kat, ne)
            return
        tur, i, kenar = self.vurulan(n)
        if olay.button() == Qt.LeftButton and self.arac == "H":
            self.cek = ("el", olay.globalPosition().x())
            return self.setCursor(Qt.ClosedHandCursor)
        if olay.button() == Qt.LeftButton and self.arac == "C" and i >= 0:
            self.git((n.x() - self.SOL) / self.px)
            self.cek = None
            return self.bol_istegi.emit()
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
        if {"video": "video", "efekt": "video"}.get(tur, tur) in self.kilitli:
            self.cek = None
            return
        self.cek = (tur, i, kenar, n.x(), dict(p), bas.get(tur), False)
        if tur == "video" and not kenar:
            self.git((n.x() - self.SOL) / self.px)

    def git(self, sn):
        self.konum = max(0.0, min(sn, self.toplam()))
        self.update()
        self.konumlandi.emit(self.konum)

    def mouseMoveEvent(self, olay):
        if self.cek and self.cek[0] == "el":
            x = olay.globalPosition().x()
            self.kaydir.emit(int(self.cek[1] - x))
            self.cek = ("el", x)
            return
        n = olay.position()
        if not self.cek:
            tur, _, kenar = self.vurulan(n)
            self.setCursor(Qt.SizeHorCursor if kenar else Qt.PointingHandCursor if tur else Qt.ArrowCursor)
            return
        if self.cek[0] == "konum":
            return self.git(self.yapis((n.x() - self.SOL) / self.px))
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
        elif tur in ("efekt", "fx"):
            bas_ = self.baslangic(i)
            yeni = (self.yapis(bas_ + (blok[0] * h + fark) / h) - bas_) * h
            p["an" if tur == "efekt" else "ses_an"] = round(max(0.0, min(yeni, uz - (0.2 if tur == "efekt" else 0.1))), 2)
        else:  # yazi: tasi ya da uzat
            b, s = blok[0] * h, blok[1] * h
            if kenar == -1:
                d = max(-b, min(fark, s - 0.3))
                b, s = b + d, s - d
            elif kenar == 1:
                s = max(0.3, min(s + fark, uz - b))
            else:
                bas_ = self.baslangic(i)
                b = max(0.0, min((self.yapis(bas_ + (b + fark) / h) - bas_) * h, uz - s))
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
        if not cek or cek[0] in ("konum", "el"):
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
            p_.drawLine(QPointF(x, 8), QPointF(x, self.CETVEL - 2))
            p_.setPen(QColor(r("#a7adc4")))
            p_.drawText(QPointF(x + 3, 12), zaman_kodu(sn))
            sn += adim
        renk = {k: c for k, _, c, _ in self.KATMAN}
        for k, *_ in self.KATMAN:
            y, boy = self.y(k)
            p_.fillRect(QRectF(self.SOL, y, self.width() - self.SOL, boy), QColor(r("#171a2a")))
        f.setPixelSize(11)
        f.setBold(True)
        p_.setFont(f)

        def kutu(k, c, yazi, dalga=None, kaynak=None):
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(c))
            p_.drawRoundedRect(k, 4, 4)
            if dalga is not None and not dalga.isNull() and k.height() > 26:
                p_.setOpacity(0.45)
                p_.drawPixmap(QRectF(k.left(), k.top() + 15, k.width(), k.height() - 16), dalga, kaynak)
                p_.setOpacity(1)
            p_.setPen(QColor("#0d0d0d"))
            p_.drawText(k.adjusted(5, 2, -3, -1), Qt.AlignLeft | (Qt.AlignTop if k.height() > 26 else Qt.AlignVCenter),
                        p_.fontMetrics().elidedText(yazi, Qt.ElideRight, int(max(0, k.width() - 8))))

        ses_adi = lambda v: kb.GECIS_SESLERI[v][0] if v in kb.GECIS_SESLERI else Path(v).stem
        for i, p in enumerate(self.parcalar):
            v = self.video_kutusu(i)
            ad = (self.kaynak.get(p.get("klip")) or {}).get("baslik") or f"{i + 1}. parça"
            dalga = self.resimler.get(("dalga", p.get("klip")))
            kaynak = QRectF(p["bas"] * 20, 0, (p["son"] - p["bas"]) * 20, dalga.height()) if dalga else QRectF()
            for tur, yazi in (("yuz", f"Yüz · {ad}"), ("video", f"{ad}  ·  {self.sure(p):.1f} sn"), ("ses", f"{ad} ses")):
                y, boy = self.y(tur)
                kk = QRectF(v.left(), y + 2, v.width(), boy - 4)
                kutu(kk.adjusted(0, self.y("efekt")[1] if tur == "video" and p.get("vurus") not in (None, "", "sade") and boy > 26 else 0, 0, 0)
                     if tur == "video" else kk, renk[tur], yazi, dalga if tur == "ses" else None, kaynak)
            for tur, bas, sure in self.bloklar(i):
                yazi = p["yazi"] if tur == "yazi" else ses_adi(p["vses"]) if tur == "fx" else " + ".join(
                    self.adlar.get(x, x) for x in p["vurus"].split("+"))
                kk = self.blok_kutusu(i, tur, bas, sure)
                kutu(kk if tur == "efekt" else kk.adjusted(0, 2, 0, -2), "#8b6fd8" if tur == "efekt" else renk[tur], yazi)
        for kat in self.kapali:  # gizli/susturulmus katman soluk
            y, boy = self.y(kat)
            p_.fillRect(QRectF(self.SOL, y, self.width() - self.SOL, boy), QColor(0, 0, 0, 150))
        for t in self.isaretler:
            m = QPointF(self.x(t), self.CETVEL - 5)
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor("#3fcf8e"))
            p_.drawPolygon([QPointF(m.x() - 4, m.y()), QPointF(m.x(), m.y() - 4), QPointF(m.x() + 4, m.y()), QPointF(m.x(), m.y() + 4)])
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
            y, boy = self.y("video")
            p_.drawRoundedRect(QRectF(k.left(), y + 1, k.width(), boy - 2), 4, 4)
        if self.birak_x is not None:  # surukleme: parcanin birakilacagi yer
            p_.setPen(QPen(QColor(r("#4cc2ff")), 3))
            p_.drawLine(QPointF(self.birak_x, self.CETVEL), QPointF(self.birak_x, self.height()))
        x = self.x(self.konum)  # oynatma cizgisi
        p_.setPen(QPen(QColor(r("#ff9f43")), 2))
        p_.drawLine(QPointF(x, 4), QPointF(x, self.height() - 2))
        p_.setPen(Qt.NoPen)
        p_.setBrush(QColor(r("#ff9f43")))
        p_.drawPolygon([QPointF(x - 6, 2), QPointF(x + 6, 2), QPointF(x, 11)])
        # katman basliklari kaydirmada yerinde kalir
        p_.setPen(Qt.NoPen)
        p_.fillRect(QRectF(sol_kayma, self.CETVEL, self.SOL - 2, self.height()), QColor(r("#171a2a")))
        for k, ad, c, kisa_ad in self.KATMAN:
            y, boy = self.y(k)
            f.setBold(True)
            p_.setFont(f)
            p_.setPen(QColor(r(c) if TEMA != "Açık" else T["text"]))
            p_.drawText(QRectF(sol_kayma + 8, y, 26, boy), Qt.AlignVCenter, kisa_ad)
            f.setBold(False)
            p_.setFont(f)
            p_.setPen(QColor(r("#a7adc4")))
            p_.drawText(QRectF(sol_kayma + 36, y, self.SOL - 92, boy), Qt.AlignVCenter, ad)
        f.setPixelSize(10)
        p_.setFont(f)
        for (kat, ne), kutu_ in self.baslik_tuslari(sol_kayma).items():
            acik = kat in (self.kapali if ne == "kapali" else self.kilitli)
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(("#8a3b3b" if ne == "kapali" else "#7a5c1f") if acik else r("#242a40")))
            p_.drawRoundedRect(kutu_, 3, 3)
            p_.setPen(QColor("#ffffff" if acik else r("#c3c9e6")))
            p_.drawText(kutu_, Qt.AlignCenter, self.KATMAN_TUSU[kat] if ne == "kapali" else "K")


_KAPAKLAR = {}  # (dosya, degisme zamani) -> kucuk resim


def _kucuk_resim(yol, boy=420):
    """Buyuk kapagi (1080x1920) kucuk acar ve bellekte tutar: Editler her acilista tam boy cozmesin."""
    try:
        anahtar = (str(yol), yol.stat().st_mtime)
    except OSError:
        return QPixmap()
    if anahtar not in _KAPAKLAR:
        from PySide6.QtGui import QImageReader
        okuyucu = QImageReader(str(yol))
        b = okuyucu.size()
        if b.isValid() and b.height() > boy:
            okuyucu.setScaledSize(QSize(max(1, b.width() * boy // b.height()), boy))
        _KAPAKLAR[anahtar] = QPixmap.fromImage(okuyucu.read())
        if len(_KAPAKLAR) > 400:
            _KAPAKLAR.pop(next(iter(_KAPAKLAR)))
    return _KAPAKLAR[anahtar]


def kapak(yol, an=1.0):
    """Videodan bir kare (onbellekli); alinamazsa bos resim."""
    yol = Path(yol)
    if yol.with_suffix(".jpg").is_file():  # edit kapagi varsa o
        return _kucuk_resim(yol.with_suffix(".jpg"))
    try:
        hedef = kb.KOK / "calisma" / "kapak" / f"{yol.stem}_{int(yol.stat().st_mtime)}.jpg"
        if not hedef.exists():
            hedef.parent.mkdir(parents=True, exist_ok=True)
            kb.calistir(["ffmpeg", "-v", "error", "-y", "-ss", str(an), "-i", yol, "-frames:v", "1",
                         "-vf", "scale=320:-2", hedef])
        return _kucuk_resim(hedef)
    except (RuntimeError, OSError) as h:
        kb.log("kapak alinamadi:", str(h)[-150:])
        return QPixmap()


class Oynatici(QWidget):
    """Video + oynat/duraklat + zaman cubugu."""

    def __init__(self, boy=380, ekran=None):
        super().__init__()
        self.ekran = ekran or QVideoWidget()
        self.ekran.setMinimumHeight(boy)
        self.ekran.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)  # 1080p video sayfayi yana tasirmasin
        self.oynat = QMediaPlayer(self)
        self.ses = QAudioOutput(self)
        self.oynat.setAudioOutput(self.ses)
        if ekran:  # kendi cizen ekran: kareler sinyalle gelir
            self.kareler = QVideoSink(self)
            self.oynat.setVideoOutput(self.kareler)
        else:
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


class Ekran(QWidget):
    """Izleme ekrani. kaynak=True: ham klip ve yuz kutusu. Degilse: videodaki dikey yerlesim ve ekran yazisi.
    shortcut: program ekrani efekt/gecis/filtre gostermez; onlar yalniz uretilen videoda."""

    def __init__(self, kaynak):
        super().__init__()
        self.kaynak, self.kare, self.kutu = kaynak, QImage(), None  # kutu: (x, y, en, boy) 0-1
        self.yazi, self.aile, self.anim, self.gecen, self.guvenli = "", "", "pop", 9.0, False
        self.donusum = {}  # olcek, kx, ky, don, opak
        self.setMinimumSize(120, 120)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)

    def koy(self, kare):
        self.kare = kare
        self.update()

    def paintEvent(self, olay):
        p_ = QPainter(self)
        p_.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p_.fillRect(self.rect(), QColor("#0d0d0d"))
        oran = (self.kare.width() / self.kare.height() if not self.kare.isNull() else 16 / 9) if self.kaynak else 9 / 16
        en = min(self.width(), self.height() * oran)
        alan = QRectF((self.width() - en) / 2, (self.height() - en / oran) / 2, en, en / oran)
        k = self.kare
        if not self.kaynak and self.donusum:
            p_.save()
            p_.setClipRect(alan)
            p_.setOpacity(self.donusum.get("opak", 100) / 100)
            p_.translate(alan.center().x() + self.donusum.get("kx", 0) * alan.width() / 100,
                         alan.center().y() + self.donusum.get("ky", 0) * alan.height() / 100)
            p_.rotate(self.donusum.get("don", 0))
            p_.scale(self.donusum.get("olcek", 100) / 100, self.donusum.get("olcek", 100) / 100)
            p_.translate(-alan.center())

        def kapla(hedef, parca):  # parca: kaynakta kullanilacak bolge; hedefin oranina ortadan kirpilir
            o = hedef.width() / hedef.height()
            g, y = min(parca.width(), parca.height() * o), min(parca.height(), parca.width() / o)
            p_.drawImage(hedef, k, QRectF(parca.center().x() - g / 2, parca.center().y() - y / 2, g, y))

        kamerali = bool(self.kutu) and not k.isNull() and abs(k.width() / k.height() - 16 / 9) < 0.05
        if k.isNull():
            p_.fillRect(alan, QColor("#1b1b1b"))
            p_.setPen(QColor("#8b91ad"))
            p_.drawText(alan, Qt.AlignCenter, "Görüntü yok")
        elif self.kaynak:
            p_.drawImage(alan, k)
            if self.kutu:
                x, y, g, b = self.kutu
                p_.setPen(QPen(QColor("#ffcf4d"), 2, Qt.DashLine))
                p_.drawRect(QRectF(alan.x() + x * alan.width(), alan.y() + y * alan.height(), g * alan.width(), b * alan.height()))
        elif kamerali:
            x, y, g, b = self.kutu
            ust = alan.height() / 3
            kapla(QRectF(alan.x(), alan.y(), alan.width(), ust), QRectF(x * k.width(), y * k.height(), g * k.width(), b * k.height()))
            kapla(QRectF(alan.x(), alan.y() + ust, alan.width(), alan.height() - ust), QRectF(k.rect()))
        else:
            p_.setOpacity(0.35)
            kapla(alan, QRectF(k.rect()))
            p_.setOpacity(1)
            y = alan.width() * k.height() / k.width()
            p_.drawImage(QRectF(alan.x(), alan.center().y() - y / 2, alan.width(), y), k)
        if self.kaynak:
            return
        if self.donusum:
            p_.restore()
        if self.guvenli:
            p_.setPen(QPen(QColor("#ffffff"), 1, Qt.DotLine))
            p_.setBrush(Qt.NoBrush)
            p_.drawRect(alan.adjusted(alan.width() * .06, alan.height() * .1, -alan.width() * .12, -alan.height() * .18))
        if self.yazi:
            t = self.gecen
            boy = alan.width() * min(96, 990 / (0.66 * max(1, len(self.yazi)))) / 1080
            metin, dx = self.yazi, 0.0
            if self.anim == "pop":
                boy *= 0.55 + 3.2 * t if t < 0.18 else max(1.0, 1.13 - (t - 0.18) * 0.9)
            elif self.anim == "kayarak":
                dx = -alan.width() * max(0.0, 1 - t / 0.3) ** 2
            elif self.anim == "sallan":
                dx = alan.width() * 26 / 1080 * math.sin(t * 38) * max(0.0, 1 - t / 0.9)
            elif self.anim == "daktilo":
                metin = metin[:max(1, int(t / (0.7 / len(metin))) + 1)]
            f = QFont(self.aile or self.font().family())
            f.setPixelSize(max(6, int(boy)))
            f.setBold(not self.aile)
            yol = QPainterPath()
            yol.addText(0, 0, f, metin)
            yol.translate(alan.center().x() - yol.boundingRect().width() / 2 + dx, alan.y() + alan.height() * 0.66)
            p_.setClipRect(alan)
            p_.strokePath(yol, QPen(QColor("#000000"), max(2.0, boy / 9)))
            p_.fillPath(yol, QColor("#ffffff"))


class SesGostergesi(QWidget):
    """Oynatma cizgisindeki anin ses seviyesi (0-1)."""

    def __init__(self):
        super().__init__()
        self.seviye = 0.0
        self.setFixedWidth(12)
        self.setToolTip("Ses seviyesi")

    def koy(self, seviye):
        self.seviye = max(0.0, min(1.0, seviye))
        self.update()

    def paintEvent(self, olay):
        p_ = QPainter(self)
        p_.fillRect(QRectF(2, 0, 8, self.height()), QColor(r("#10121c")))
        boy = self.seviye * self.height()
        p_.fillRect(QRectF(2, self.height() - boy, 8, boy), QColor("#e8c46a" if self.seviye > 0.85 else "#3fcf8e"))


class EgriResmi(QWidget):
    """Secili yumusatma egrisinin cizimi."""

    def __init__(self):
        super().__init__()
        self.egri = "yumusak"
        self.setFixedHeight(64)

    def paintEvent(self, olay):
        p_ = QPainter(self)
        p_.setRenderHint(QPainter.Antialiasing)
        p_.fillRect(self.rect(), QColor(r("#10121c")))
        yol = QPainterPath()
        for n in range(41):
            x, y = 4 + (self.width() - 8) * n / 40, self.height() - 4 - (self.height() - 8) * kb.egri_degeri(self.egri, n / 40)
            yol.lineTo(x, y) if n else yol.moveTo(x, y)
        p_.setPen(QPen(QColor(r("#8b7cff")), 2))
        p_.drawPath(yol)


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
        self.setFixedHeight(46)
        self.setMinimumWidth(64)
        self.tur = ""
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
        p_.setPen(QPen(QColor(r("#8b7cff" if self.isChecked() else "#4a5380" if self.n is not None else "#2a3048")), 1.5))
        p_.setBrush(QColor(r("#2b3150" if self.isChecked() else "#20253a")))
        p_.drawRoundedRect(k, 6, 6)
        alan = QRectF(5, 6, 58, 34)
        if self.serit.isNull():
            p_.setPen(Qt.NoPen)
            p_.setBrush(QColor(r("#31215e")))
            p_.drawRoundedRect(alan, 4, 4)
            p_.setPen(QColor("#ffffff"))
            p_.drawText(alan, Qt.AlignCenter, self.bos if len(self.bos) < 4 else "ses")
        elif self.serit.height() == kb.ORNEK_BOY:
            yol = QPainterPath()
            yol.addRoundedRect(alan, 4, 4)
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
        f.setPixelSize(12)
        p_.setFont(f)
        en = int(self.width() - 76)
        p_.setPen(QColor(r("#e4e7f5")))
        p_.drawText(QRectF(70, 5, en, 19), Qt.AlignVCenter, p_.fontMetrics().elidedText(self.ad, Qt.ElideRight, en))
        f.setPixelSize(10)
        p_.setFont(f)
        p_.setPen(QColor(r("#8b91ad")))
        p_.drawText(QRectF(70, 23, en, 17), Qt.AlignVCenter, self.tur)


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
