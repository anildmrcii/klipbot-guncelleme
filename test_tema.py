"""Ac/kapa dugmesi: tiklayinca durum degisir, acik/kapali farkli cizilir."""
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
q = QApplication([])
import ui
q.setStyleSheet(ui.STIL)
a = ui.Anahtar("Deneme")
a.resize(a.sizeHint()); a.show()
kapali = a.grab().toImage()
QTest.mouseClick(a, Qt.LeftButton, pos=QPoint(a.width() - 5, a.height() // 2))  # yaziya tiklamak da calisir
assert a.isChecked() and a.grab().toImage() != kapali
o = ui.Oynatici(100)
o.ses_cubugu.setValue(30)
assert abs(o.ses.volume() - 0.3) < 0.01 and not o.ses.isMuted()
o.ses_cubugu.setValue(0)
assert o.ses.isMuted()
print("TAMAM"); os._exit(0)
