import os, sys, io, time, shutil
os.environ["QT_QPA_PLATFORM"]="offscreen"
T="/tmp/build/sinama2"; shutil.rmtree(T, ignore_errors=True); shutil.copytree("/home/claude/klipbot2", T); sys.path.insert(0,T)
import app, requests
from PIL import Image
from PySide6.QtWidgets import QApplication
q=QApplication([]); q.setStyleSheet(app.STIL)
b=io.BytesIO(); Image.new("RGB",(320,180),(200,80,40)).save(b,"JPEG"); istenen=[]
class R: content=b.getvalue(); raise_for_status=lambda s:None
requests.get=lambda u,**k:(istenen.append(u), R())[1]
w=app.Pencere(); w.resize(1360,860); w.show(); w.git("kaynak")
app.kb.DURUM["yayinlar"]=[{"kaynak":"Twitch","baslik":"Sohbet + Gaming Plus","sure":12720,"gorsel":"https://x/%{width}x%{height}.jpg","kategoriler":[["Counter-Strike",7740]]}]
app.kb.DURUM["oyunlar"]=[["VALORANT",1,["https://x/a.jpg"],[{"gorsel":"https://x/a.jpg","baslik":"klip","kim":"a","izlenme":3}]]]
for _ in range(40): q.processEvents(); time.sleep(0.05)
assert "https://x/320x180.jpg" in istenen, istenen
assert not w.yayin_kartlari[0].gorsel.resim.isNull()
assert not w.klip_kartlari[0].resim.resim.isNull() and w.klip_kartlari[0].klip['oyun'] == 'VALORANT'
w.grab().save("/tmp/build/ekran/kaynak2.png"); print("TAMAM"); os._exit(0)
