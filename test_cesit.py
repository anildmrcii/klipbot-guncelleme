"""Kucuk model hep ayni secimi yapsa da editlerin gecis, animasyon ve sesleri cesitli olmali."""
import os,sys,tempfile,shutil,json,random,collections
R=os.path.dirname(os.path.abspath(__file__)); T=tempfile.mkdtemp(); shutil.copytree(R,T,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git","ayarlar.json"))
os.environ["HOME"]=T+"/ev"; sys.path.insert(0,T); os.chdir(T)
import klipbot as kb
from pathlib import Path
(Path(T)/"editler").mkdir(exist_ok=True)
anim_klasor=Path(T)/"efektler"/"paket_patlama"; anim_klasor.mkdir(parents=True,exist_ok=True)
for ad in ("Beyaz duman","Siyah duman","Patlama duman","Kıvılcım","Şimşek"): (anim_klasor/f"{ad}.mov").write_bytes(b"x")
kb.efekt_listesi.cache_clear() if hasattr(kb.efekt_listesi,"cache_clear") else None
a={**kb.ayarlar()}
def klip(i,tur):  # kucuk model her klipte ayni seyi soyler
    return {"yol":Path(f"k{i}.mp4"),"sure":30.0,"tepe":12.0,"patlama":12.0,"kurulum":6.0,"tur":tur,"db":20,
            "efektler":["sarsinti","flas"],"gecis":"fadewhite","animasyon":"Beyaz duman","ses_sec":"vuus"}
say=collections.Counter(); gecis=collections.Counter(); anim=collections.Counter(); vurus=collections.Counter(); gses=collections.Counter()
for e in range(9):
    klipler=[klip(i,random.choice(["komik","aksiyon","fail"])) for i in range(4)]
    kal=kb.kalip_sec(); p=kb.plan_kur(klipler,a,kal)
    kb.proje_yaz(f"e{e}",{"kalip":kal,"parcalar":p,"havuz":{}})
    for x in p:
        if x["tur"]=="kanca": continue
        gecis[x["gecis"]]+=1; gses[x["gses"]]+=1
        for v in x["vurus"].split("+"):
            (anim if v.endswith(".mov") else vurus)[Path(v).stem if v.endswith(".mov") else v]+=1
# model her klipte ayni gecisi ve animasyonu soylese de editler birbirine benzememeli
assert len(gecis) >= 8 and max(v for g, v in gecis.items() if g != "kes") <= 8, gecis  # "sert kesme" kalibi hep kes kullanir
assert len(anim) >= 4 and max(anim.values()) <= 4 and sum(anim.values()) <= 18, anim
assert len(gses) >= 3, gses
print("CESIT TAMAM", dict(gecis), dict(anim))
