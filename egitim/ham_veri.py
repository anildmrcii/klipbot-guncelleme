"""Ham yayindan egitim verisi: derlemedeki yuz buyutme anlari ham yayin zamanina cevrilir (eslestir.py),
o anlarin etrafi "patlama" ornegi, editorun hic secmedigi yerler "siradan" ornek olur.

1) python ham_veri.py plan VIDEO_KLASORU ESLESME_KLASORU CIKTI     -> CIKTI/bolumler.json + CIKTI/indir_bolumler.bat
   (ESLESME_KLASORU: <derleme adi>.json, eslestir.py ciktilari; ham dosya adlari YouTube video kimligidir)
2) indir_bolumler.bat Windows'ta: her bolumu 720p indirir (CIKTI/bolumler/<no>.mp4)
3) python ham_veri.py olustur CIKTI VERI_KLASORU                   -> VERI_KLASORU/veri.jsonl'e eklenir
"""
import json, random, sys
from pathlib import Path

import veri_hazirla as vh
from eslestir import ham_zamani

UZAK = 60.0  # siradan ornek, editorun sectigi her yerden en az bu kadar uzak


def secilenler(parcalar):
    """Editorun ham yayindan aldigi araliklar: {ham: [(bas, son)]}."""
    out = {}
    for p in parcalar:
        if p["guvenilir"]:
            out.setdefault(p["ham"], []).append((p["ham_sn"], p["ham_sn"] + 6.0))
    return out


def bolum_araliklari(parcalar):
    """Ardisik guvenilir parcalar ayni kaymadaysa tek bolum: [(ham, bas, son)] ham zamanda."""
    out = []
    for p in (p for p in parcalar if p["guvenilir"]):
        kayma = p["ham_sn"] - p["derleme"]
        if out and out[-1][0] == p["ham"] and abs(out[-1][3] - kayma) < 1.0 and p["ham_sn"] - out[-1][2] < 4:
            out[-1][2] = p["ham_sn"] + 6.0
        else:
            out.append([p["ham"], p["ham_sn"], p["ham_sn"] + 6.0, kayma])
    return [(h, b, s) for h, b, s, _ in out]


def plan(video_k, eslesme_k, cikti):
    video_k, eslesme_k, cikti = Path(video_k), Path(eslesme_k), Path(cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    random.seed(11)
    det, bolumler, ham_sure = vh.yunet(), [], {}
    for es in sorted(eslesme_k.glob("*.json")):
        veri = json.loads(es.read_text(encoding="utf-8"))
        parcalar = veri["parcalar"]
        if sum(p["guvenilir"] for p in parcalar) < 5:
            print(es.stem, "ham yayinda bulunamadi, atlandi")
            continue
        ham_sure.update(veri.get("ham_sure", {}))
        buyutme, _ = vh.yuz_buyutmeleri(video_k / veri["derleme"], det)
        olumlu = 0
        for b, s in buyutme:
            yer = ham_zamani(parcalar, max(0.0, b - 1.0))  # yuz buyumeden hemen once: ham goruntu
            if not yer:
                continue
            ham, r = yer[0], yer[1] + 1.0
            once, sonra = random.uniform(5, 12), random.uniform(3, 6)
            bolumler.append({"ham": ham, "bas": round(max(0.0, r - once), 2), "son": round(r + sonra, 2),
                             "patlama": round(min(once, r), 2), "olumlu": True, "derleme": veri["derleme"]})
            olumlu += 1
        # yuz buyutmesi olmayan ama editorun sectigi parcalar da iyi an: patlama = en yuksek ses (olustur'da)
        zum = [(x["ham"], x["bas"], x["son"]) for x in bolumler if x["derleme"] == veri["derleme"]]
        for ham, s1, s2 in bolum_araliklari(parcalar):
            if s2 - s1 >= 8 and not any(h == ham and b1 < s2 and b2 > s1 for h, b1, b2 in zum):
                orta = random.uniform(s1, max(s1, s2 - 12))
                bolumler.append({"ham": ham, "bas": round(orta, 2), "son": round(min(s2 + 3, orta + 14), 2), "patlama": None,
                                 "olumlu": True, "puan": 7, "derleme": veri["derleme"]})
                olumlu += 1
        sec = secilenler(parcalar)
        for ham, aralik in sec.items():
            sure = ham_sure.get(ham) or max(s for _, s in aralik) + 600
            bos = [t for t in range(30, int(sure) - 30, 5) if all(t + 14 < b - UZAK or t > s + UZAK for b, s in aralik)]
            for t in random.sample(bos, min(len(bos), max(2, olumlu * 3 // 2 // len(sec)))):  # ham yayinda siradan an bol
                bolumler.append({"ham": ham, "bas": float(t), "son": t + round(random.uniform(10, 14), 2), "patlama": None,
                                 "olumlu": False, "derleme": veri["derleme"]})
        print(es.stem, "patlama", olumlu, "toplam bolum", len(bolumler))
    for i, b in enumerate(bolumler):
        b["no"] = f"h{i:04d}"
    (cikti / "bolumler.json").write_text(json.dumps(bolumler, ensure_ascii=False, indent=1), encoding="utf-8")
    satir = ['@echo off', 'cd /d "%~dp0"', 'if not exist bolumler mkdir bolumler',
             'set YT=%LOCALAPPDATA%\\Microsoft\\WinGet\\Links\\yt-dlp.exe', 'if not exist "%YT%" set YT=yt-dlp']
    for b in bolumler:
        satir.append(f'if not exist bolumler\\{b["no"]}.mp4 "%YT%" -q -f "b[height<=720]/bv*[height<=720]+ba" --merge-output-format mp4 '
                     f'--download-sections "*{b["bas"]:.2f}-{b["son"]:.2f}" --force-keyframes-at-cuts '
                     f'-o "bolumler\\{b["no"]}.%%(ext)s" "https://www.youtube.com/watch?v={b["ham"]}"')
    satir.append('echo BITTI > bolumler\\bitti.txt')
    (cikti / "indir_bolumler.bat").write_text("\r\n".join(satir) + "\r\n", encoding="utf-8")
    print("BOLUM", len(bolumler), sum(b["olumlu"] for b in bolumler))


def olustur(cikti, veri_k):
    cikti, veri_k = Path(cikti), Path(veri_k)
    (veri_k / "kareler").mkdir(parents=True, exist_ok=True)
    onbellek = cikti / "onbellek"
    onbellek.mkdir(exist_ok=True)
    a, yeni = vh.kb.ayarlar(), []
    mevcut = (veri_k / "veri.jsonl").read_text(encoding="utf-8").splitlines() if (veri_k / "veri.jsonl").exists() else []
    no = 5000 + len(mevcut)  # eski kare adlariyla cakismasin
    for b in json.loads((cikti / "bolumler.json").read_text(encoding="utf-8")):
        video = cikti / "bolumler" / f"{b['no']}.mp4"
        if not video.exists():
            continue
        sure = vh.kb.bilgi(video)[0]
        if sure < 5:
            continue
        cumleler = vh.dokum(video, onbellek)
        patlama = min(b["patlama"], sure - 0.5) if b["olumlu"] and b["patlama"] is not None else None
        yeni.append(vh.ornek(video, "", 0.0, sure, patlama, [], cumleler, a, b["olumlu"], veri_k, no, b.get("puan")))
        no += 1
    with open(veri_k / "veri.jsonl", "a", encoding="utf-8") as f:
        for s in yeni:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    print("EKLENDI", len(yeni), "TOPLAM", len(mevcut) + len(yeni))


if __name__ == "__main__":
    {"plan": plan, "olustur": olustur}[sys.argv[1]](*sys.argv[2:])
