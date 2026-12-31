"""Arayuz v2: eski temada kalan kullanici bir kez Grafit'e gecer; sonra sectigi tema korunur."""
import os,sys,json,tempfile,shutil,importlib
from pathlib import Path
R=os.path.dirname(os.path.abspath(__file__)); T=tempfile.mkdtemp(); shutil.copytree(R,T,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git")); os.environ['HOME']=T+'/ev'; sys.path.insert(0,T); os.chdir(T)
(Path(T) / "ayarlar.json").unlink(missing_ok=True)  # baska testten kalan ayar kopyalanmasin
import klipbot as kb
kb.kaydet({**kb.ayarlar(), "tema": "Neon Mor"})
import ui; assert ui.TEMA == "Grafit" and kb.ayarlar()["arayuz_v2"], ui.TEMA
kb.kaydet({**kb.ayarlar(), "tema": "Neon Mor"}); importlib.reload(ui); assert ui.TEMA == "Neon Mor", ui.TEMA  # sonra secilen tema kalir
print("TEMA GECIS TAMAM")
