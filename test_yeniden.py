"""Guncelle dugmesi: yeni surum inince pencere kapanir ve program yeniden acilir."""
import os, sys, time, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app
from PySide6.QtWidgets import QApplication
q = QApplication([])
app.guncelle.denetle = lambda: ["app.py"]
app.Pencere.uyar = lambda self, m: None
def dene(sessiz=False, aktif=False):
    w = app.Pencere(); w.show(); app.kb.DURUM["aktif"] = aktif
    w.guncelleme_denetle(sessiz)
    for _ in range(120): q.processEvents(); time.sleep(0.02)
    app.kb.DURUM["aktif"] = False
    return getattr(w, "yeniden", False), w.isVisible()
assert dene() == (True, False)
assert dene(sessiz=True) == (False, True)
assert dene(aktif=True) == (False, True)
# acilista inmis ama henuz calismayan surum: dugme yine de yeniden acar
app.guncelle.denetle = lambda: []
assert dene() == (False, True)
app.BASLADI = 0
assert dene() == (True, False)
acilan = []; app.subprocess.Popen = lambda a: acilan.append(a)
app.yeniden_baslat(None); assert acilan[0][0] == sys.executable and acilan[0][1].endswith("app.py")
print("YENIDEN ACMA TAMAM")
