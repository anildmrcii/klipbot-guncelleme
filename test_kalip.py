"""100 edit kalibi: hepsi gecerli ve farkli, art arda tekrar etmiyor, ayarlara uyuyor, video uretiyor."""
import json, os, shutil, subprocess, sys, tempfile
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True)
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import klipbot as kb
from pathlib import Path
assert kb.KALIP_SAYISI == 100 and len({kb.kalip_adi(n) for n in range(100)}) == 100
for ad, havuz, filtre, stil, vses in kb.TARZLAR_:
    assert set(havuz) <= set(kb.VURUS_ADLARI[1:]), (ad, set(havuz) - set(kb.VURUS_ADLARI))
    assert filtre in ("", *kb.FILTRELER) and stil < len(kb.YAZI_STILLERI) and vses in kb.GECIS_SESLERI, ad
for ad, gecisler, gses, carpan, fragman, adet, _ in kb.RITIMLER:
    assert set(gecisler) <= set(kb.GECISLER) and gses in (*kb.GECIS_SESLERI, "yok") and fragman in ("", *kb.VURUS_ADLARI), ad

(Path(T) / "editler").mkdir(exist_ok=True)
for p in (Path(T) / "editler").glob("*.json"):
    p.unlink()
secilen = []
for i in range(60):
    n = kb.kalip_sec()
    assert n not in secilen[-30:] and (not secilen or (n // 10 != secilen[-1] // 10 and n % 10 != secilen[-1] % 10))
    secilen.append(n)
    p = Path(T) / "editler" / f"e{i:02}.json"
    p.write_text(json.dumps({"kalip": n, "parcalar": []})); os.utime(p, (i, i))

klipler = []
for i, tur in enumerate(("komik", "aksiyon", "fail")):
    y = Path(T) / f"k{i}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=12", "-f", "lavfi", "-i", "sine=d=12",
                    "-c:v", "libx264", "-preset", "ultrafast", "-shortest", y], check=True)
    klipler.append({"yol": y, "sure": 12.0, "tepe": 8.0, "tur": tur, "db": 20, "baslik": f"k{i}", "puan": 8})
a = kb.ayarlar()
planlar = [kb.plan_kur(klipler, a, n) for n in range(100)]
assert len({json.dumps(p, sort_keys=True) for p in planlar}) == 100
kapali = {**a, "efekt": False, "gecis": False, "fragman": False, "gecis_sesi": False, "vurus_sesi": False}
for p in kb.plan_kur(klipler, kapali, 3):
    assert p["vurus"] == "sade" and p["gecis"] == "oto" and p["gses"] == "oto" and p["vses"] == "oto" and p["tur"] != "kanca"
assert kb.parcalari_dogrula(planlar[47], {k["yol"].name: k for k in klipler})[-1]["stil"] == planlar[47][-1]["stil"]

# gercek uretim: her tarzdan ve her ritimden birer edit (10 video)
for t in range(10):
    n = t * 10 + t
    cikti = kb.VIDEOLAR / f"d{t}.mp4"; (Path(T) / f"is{t}").mkdir()
    kb.kalip_sec = lambda n=n: n
    kisa = [{**k, "kanca": "BU NASIL OLDU?!"} for k in klipler[:2]]
    kb.edit_yap(kisa, {**a, "muzik": False, "kurgu_tarzi": "karisik"}, cikti, Path(T) / f"is{t}")
    assert cikti.stat().st_size > 100000 and len(kb.proje_oku(f"d{t}")["parcalar"]) >= 2, kb.kalip_adi(n)
    gunluk = (Path(T) / "gunluk.txt")
    assert not gunluk.exists() or "bu klip atlandi" not in gunluk.read_text(errors="replace"), kb.kalip_adi(n)
    shutil.copy(cikti, f"/tmp/build/kalip_{t}.mp4")
    print(kb.kalip_adi(n), "ok", flush=True)
print("KALIP TAMAM")
os._exit(0)
