"""Ragnar tarzi otomatik kurgu: olculen ritme uyar (yuz buyutme cogu anda, gecisler bulanik kaydirma,
vurgu efekti editte en fazla 2, boya/karakalem gibi suzgec yok) ve gercek video uretir."""
import collections, json, os, random, shutil, subprocess, sys, tempfile
T = tempfile.mkdtemp(); shutil.copytree(os.path.dirname(os.path.abspath(__file__)), T, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git", "ayarlar.json"))
os.environ["HOME"] = T + "/ev"; sys.path.insert(0, T)
import klipbot as kb
from pathlib import Path
(Path(T) / "editler").mkdir(exist_ok=True)
a = kb.ayarlar()
assert a["kurgu_tarzi"] == "ragnar"
gecis, vurgu, tepki, tepkili = collections.Counter(), collections.Counter(), [], 0
for e in range(30):
    klipler = [{"yol": Path(f"k{i}.mp4"), "sure": 30.0, "tepe": 12.0, "patlama": 12.0, "kurulum": 6.0, "db": 5, "yz": random.randint(3, 9),
                "tur": random.choice(["komik", "aksiyon", "fail", "gergin", "siradan"]), "efektler": ["yagliboya", "karakalem"]} for i in range(4)]
    p = kb.plan_kur(klipler, a)
    kb.proje_yaz(f"r{e}", {"kalip": None, "parcalar": p, "havuz": {}})
    assert sum(x["vurus"] != "sade" for x in p) <= 2, p
    for x, k in zip(p, klipler):
        gecis[x["gecis"]] += 1
        if x["vurus"] != "sade":
            vurgu[x["vurus"]] += 1
        assert x["vurus"] in ("sade", *kb.RAGNAR["vurgular"]) and x["filtre"] == ""
        if k["tur"] != "siradan":
            tepkili += 1
            assert x["tepki"] and 2.5 <= x["tepki"] <= 4.0, x
        else:
            assert x["tepki"] is False
whip = sum(v for g, v in gecis.items() if g in kb.RAGNAR["gecisler"])
assert whip / sum(gecis.values()) > 0.7 and set(gecis) <= set(kb.RAGNAR["gecisler"] + kb.RAGNAR["nadir_gecis"]), gecis
assert len(vurgu) >= 5, vurgu
assert kb.parcalari_dogrula([{"klip": "k0.mp4", "bas": 0, "son": 5, "tepki": 3.2}], {"k0.mp4": {"sure": 30.0}})[0]["tepki"] == 3.2
# eski kaliplar secilince yine calisir
assert "kalip" not in json.dumps(kb.plan_kur(klipler, {**a, "kurgu_tarzi": "karisik"}))
# gercek uretim: efektsiz parcada da yuz buyur
klipler = []
for i, tur in enumerate(("komik", "siradan")):
    y = Path(T) / f"k{i}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=1280x720:r=30:d=10", "-f", "lavfi", "-i", "sine=d=10",
                    "-c:v", "libx264", "-preset", "ultrafast", "-shortest", y], check=True)
    klipler.append({"yol": y, "sure": 10.0, "tepe": 5.0, "tur": tur, "db": 20, "baslik": f"k{i}", "puan": 8})
(Path(T) / "is").mkdir()
cikti = kb.VIDEOLAR / "ragnar.mp4"
kb.edit_yap(klipler, {**a, "muzik": False}, cikti, Path(T) / "is")
p = kb.proje_oku("ragnar")
assert p["kalip"] is None and p["parcalar"][0]["tepki"] and cikti.stat().st_size > 100000, p["parcalar"]
os.makedirs("/tmp/build", exist_ok=True); shutil.copy(cikti, "/tmp/build/ragnar.mp4")
# egitilmis model: bilgi.json tabani hangisiyse o kademenin goruntu parcasiyla acilir
import yz
k = Path(T) / "yz"; (k / "egitilmis").mkdir(parents=True)
assert yz.egitilmis(k) is None
(k / "egitilmis" / "model.gguf").write_bytes(b"x")
(k / "egitilmis" / "bilgi.json").write_text(json.dumps({"taban": "Qwen3.5-4B-GGUF"}))
assert yz.egitilmis(k) == (yz.HAFIF, k / "egitilmis" / "model.gguf")
yz.EGITILMIS = False; assert yz.egitilmis(k) is None; yz.EGITILMIS = True
(k / "egitilmis" / "bilgi.json").write_text(json.dumps({"taban": "bilinmeyen"})); assert yz.egitilmis(k) is None
print("RAGNAR TAMAM", dict(gecis), dict(vurgu))
os._exit(0)
