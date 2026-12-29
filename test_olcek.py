import os, sys, shutil, time
os.environ["QT_QPA_PLATFORM"]="offscreen"
T="/tmp/build/sinama3"; shutil.rmtree(T, ignore_errors=True); shutil.copytree("/home/claude/klipbot2", T); sys.path.insert(0,T)
import app
from PySide6.QtWidgets import QApplication, QScrollArea
q=QApplication([]); q.setStyle("Fusion"); q.setStyleSheet(app.STIL)
w=app.Pencere(); w.show(); w.resize(1280,660)
for ad,_ in app.SAYFALAR:
    w.git(ad); [q.processEvents() for _ in range(8)]
    s=w.yigin.currentWidget()
    tasma = s.horizontalScrollBar().maximum() if isinstance(s,QScrollArea) else 0
    print(ad, w.width(), w.height(), "yatay tasma:", tasma, "gereken:", w.minimumSizeHint().width(), w.minimumSizeHint().height())
    w.grab().save(f"/tmp/build/ekran/k_{ad}.png")
os._exit(0)
