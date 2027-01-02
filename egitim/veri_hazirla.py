"""Ragnar'in kurgulanmis videolarindan yapay zeka egitim verisi.

Editorun yayincinin yuzunu buyuttugu her an = "patlama" (komik tepki). O anin oncesi ve sonrasindan
programin modele sordugu soruyla ayni soru kurulur, dogru cevap JSON olarak yazilir. Yuzun buyutuldugu
kareler verilmez (cevabi ele verir). Karsilastirma icin yuz buyutmesi olmayan yerlerden "siradan" ornekler.

Kullanim:  python veri_hazirla.py VIDEO_KLASORU CIKTI_KLASORU
Cikti: CIKTI/veri.jsonl (her satir bir konusma), CIKTI/kareler/*.jpg, CIKTI/ozet.json
Gerekenler: ffmpeg, opencv-python-headless, numpy, faster-whisper (dokum yoksa)
"""
import hashlib, json, random, subprocess, sys, urllib.request
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
import klipbot as kb  # noqa: E402  ayni soru ve ayni kare secimi

ADIM = 0.25  # saniyede 4 kare tarama


def yunet():
    yol = Path(__file__).with_name("yunet.onnx")
    if not yol.exists():
        veri = urllib.request.urlopen(kb.YUNET_ADRESI, timeout=60).read()
        if hashlib.sha256(veri).hexdigest() != kb.YUNET_OZET:
            raise RuntimeError("yuz modeli beklenen dosya degil")
        yol.write_bytes(veri)
    return cv2.FaceDetectorYN.create(str(yol), "", (320, 180), 0.7)


def yuz_buyutmeleri(video, det):
    """[(bas, son)]: yuzun karenin %30'undan buyuk oldugu araliklar (normal kamera kutusunda yuz ~%10)."""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    adim, i, buyuk = max(1, round(fps * ADIM)), 0, []
    sn = adim / fps  # gercek aralik: 30 fps'te 8 kare = 0,267 sn (0,25 alinirsa zaman kayar)
    while cap.grab():
        if i % adim == 0:
            ok, k = cap.retrieve()
            if not ok:
                break
            _, y = det.detect(cv2.resize(k, (320, 180)))
            buyuk.append(y is not None and max(float(r[3]) for r in y) / 180 > 0.30)
        i += 1
    if not buyuk:
        raise RuntimeError(f"{video.name} okunamadi (AV1 ise once H.264'e cevir)")
    araliklar, bas = [], None
    for j, b in enumerate(buyuk + [False]):
        if b and bas is None:
            bas = j
        elif not b and bas is not None:
            if (j - bas) * sn >= 0.75:
                araliklar.append((bas * sn, j * sn))
            bas = None
    return araliklar, len(buyuk) * sn


def dokum(video, onbellek):
    hedef = onbellek / f"{video.stem}.dokum.json"
    if hedef.exists():
        return json.loads(hedef.read_text(encoding="utf-8"))
    import wave
    from faster_whisper import WhisperModel
    wav = onbellek / f"{video.stem}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-ac", "1", "-ar", "16000", str(wav)], check=True)
    w = wave.open(str(wav))
    ses = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    seg, _ = WhisperModel("small", compute_type="int8").transcribe(ses, language="tr", vad_filter=True)
    veri = [(round(s.start, 2), round(s.end, 2), s.text.strip()) for s in seg]
    hedef.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
    wav.unlink()
    return veri


def kare(video, an, yol):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{an:.2f}", "-i", str(video), "-frames:v", "1",
                    "-vf", "scale=640:-2", "-q:v", "4", str(yol)], check=True)


def ornek(video, baslik, bas, son, patlama, buyutme, cumleler, a, olumlu, cikti, no, puan=None):
    """Tek egitim konusmasi; patlama saniyesi klibin basina gore (None: en yuksek ses)."""
    uz = son - bas
    db = kb.ses_db(video, bas, uz)
    tepe = (int(np.argmax(db)) * 0.25) if db else uz / 2
    if patlama is None:
        patlama = tepe
    konusma = [(c[0] - bas, c[1] - bas, c[2]) for c in cumleler if bas <= c[0] < son]
    yuksek = [x for x, _ in kb.yuksek_anlar(db, [(c[0], c[1]) for c in konusma])] if db else []
    gizli = [(b - bas, s - bas) for b, s in buyutme]  # cevabi ele veren kareler
    anlar_ = []
    for t in kb.kare_anlari(tepe, yuksek, uz):
        for b, s in gizli:
            if b - 0.1 <= t <= s + 0.1:
                t = b - 0.3 if b - 0.3 > 0 else s + 0.3
        if 0 <= t < uz and all(abs(t - x) >= 0.6 for x in anlar_):
            anlar_.append(t)
    resimler = []
    for j, t in enumerate(sorted(anlar_)):
        ad = f"{no:04d}_{j}.jpg"
        kare(video, bas + t, cikti / "kareler" / ad)
        resimler.append((t, ad))
    k = {"baslik": "Yayin klibi", "tepe": tepe}  # derleme basligi ("Funny Moment") cevabi ele verirdi
    metin = "\n".join(f"[{c[0]:.0f}] {c[2]}" for c in konusma)[:5000]
    soru = kb.degerlendirme_sorusu(a, k, ", ".join(f"{x:.0f}" for x in yuksek), "", False, metin) + kb.paket_sorusu(a)
    if olumlu:
        cevap = {"tur": "komik", "puan": puan or (9 if buyutme and buyutme[0][1] - buyutme[0][0] >= 3 else 8),
                 "kurulum": round(max(0.0, patlama - 6), 1), "patlama": round(patlama, 1),
                 "neden": "Yayincinin tepkisi komik; Ragnar'in editinde yuzu buyutulen an.",
                 "efektler": [], "gecis": "hblur"}  # Ragnar acilista baslik yazisi kullanmiyor
    else:
        cevap = {"tur": "siradan", "puan": 3, "kurulum": round(max(0.0, tepe - 4), 1), "patlama": round(tepe, 1),
                 "neden": "Ozel bir tepki yok, hazirlik ya da gecis ani.", "efektler": [], "gecis": "kes"}
    if a["vurus_sesi"]:
        cevap["ses"] = ""
    if a["efekt"] and kb.animasyon_adlari():
        cevap["animasyon"] = ""  # Ragnar patlama/duman animasyonu kullanmiyor
    icerik = []
    for t, ad in resimler:
        icerik += [{"type": "text", "text": f"Kare, {t:.0f}. saniye:"}, {"type": "image", "image": f"kareler/{ad}"}]
    return {"messages": [{"role": "user", "content": icerik + [{"type": "text", "text": soru}]},
                         {"role": "assistant", "content": [{"type": "text", "text": json.dumps(cevap, ensure_ascii=False)}]}]}


def main(klasor, cikti, onbellek=None):
    klasor, cikti = Path(klasor), Path(cikti)
    onbellek = Path(onbellek) if onbellek else cikti / "onbellek"
    for k in (cikti / "kareler", onbellek):
        k.mkdir(parents=True, exist_ok=True)
    random.seed(7)
    a, det = kb.ayarlar(), yunet()
    satirlar, ozet = [], {}
    for video in sorted(klasor.glob("*.mp4")):
        bilgi_ = video.with_suffix(".info.json")
        baslik = json.loads(bilgi_.read_text(encoding="utf-8"))["title"] if bilgi_.exists() else video.stem
        buyutme, sure = yuz_buyutmeleri(video, det)
        cumleler = dokum(video, onbellek)
        olumlu = olumsuz = 0
        for b, s in buyutme:
            if b < 4 or s > sure - 1:  # acilis/kapanis kartlari
                continue
            once, sonra = random.uniform(5, 12), random.uniform(2, 6)
            bas, son = max(0.0, b - once), min(sure, s + sonra)
            icindeki = [(x, y) for x, y in buyutme if x < son and y > bas]
            satirlar.append(ornek(video, baslik, bas, son, b - bas, icindeki, cumleler, a, True, cikti, len(satirlar)))
            olumlu += 1
        # yuz buyutmesinden en az 6 sn uzak pencereler
        bos = [t for t in np.arange(5, sure - 15, 2.0) if all(t + 14 < x - 6 or t > y + 6 for x, y in buyutme)]
        for t in random.sample(bos, min(len(bos), max(2, olumlu * 2 // 3))):
            satirlar.append(ornek(video, baslik, t, t + random.uniform(10, 14), 0, [], cumleler, a, False, cikti, len(satirlar)))
            olumsuz += 1
        ozet[video.name] = {"sure": round(sure), "yuz_buyutme": len(buyutme), "olumlu": olumlu, "olumsuz": olumsuz}
        print(video.name, ozet[video.name], flush=True)
    random.shuffle(satirlar)
    with open(cikti / "veri.jsonl", "w", encoding="utf-8") as f:
        for s in satirlar:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    (cikti / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ORNEK", len(satirlar))


if __name__ == "__main__":
    main(*sys.argv[1:])
