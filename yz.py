"""Yapay zeka programin icinde: llama.cpp sunucusu + Qwen3.5-9B (goruntu de gorur). Ollama gerekmez."""
import base64, ctypes, hashlib, json, os, re, shutil, socket, subprocess, threading, time, zipfile

HF = "https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/"
MODEL, GOZ = "Qwen3.5-9B-Q4_K_M.gguf", "mmproj-F16.gguf"  # yaklasik 5.7 + 0.9 GB
SURUMLER = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=20"
PAKET = "bin-win-vulkan-x64.zip"  # Vulkan: ek CUDA kurulumu istemez


def indir(url, hedef, bildir):
    """Buyuk dosyayi .part olarak indirir; yarim kalirsa kaldigi yerden surer."""
    import requests
    if hedef.exists():
        return
    yarim = hedef.with_name(hedef.name + ".part")
    var = yarim.stat().st_size if yarim.exists() else 0
    with requests.get(url, stream=True, timeout=60, headers={"Range": f"bytes={var}-"} if var else {}) as r:
        if r.status_code != 416:  # 416: zaten tamami inmis
            r.raise_for_status()
            if r.status_code != 206:
                var = 0
            toplam = var + int(r.headers.get("content-length", 0))
            with open(yarim, "ab" if var else "wb") as d:
                for parca in r.iter_content(1 << 20):
                    d.write(parca)
                    var += len(parca)
                    bildir(hedef.name, var, toplam)
            if var < toplam:
                raise RuntimeError(f"{hedef.name} indirmesi yarim kaldi, tekrar dene")
    yarim.replace(hedef)


def paket_adresi(surumler):
    for s in surumler:
        for d in s.get("assets", []):
            if d["name"].endswith(PAKET):
                return d["browser_download_url"]
    raise RuntimeError("llama.cpp Windows paketi bulunamadi")


HAFIF = ("Qwen3.5-4B-GGUF", "Qwen3.5-4B-Q4_K_M.gguf", 4)
VARSAYILAN = ("Qwen3.5-9B-GGUF", MODEL, 7)          # son sayi: indirilecek toplam, yaklasik GB
KALITELI = ("Qwen3.5-9B-GGUF", "Qwen3.5-9B-Q6_K.gguf", 9)
BUYUK = ("Qwen3.6-35B-A3B-GGUF", "Qwen3.6-35B-A3B-UD-Q4_K_M.gguf", 23)  # uzman karisimi: islemciyle paylasinca da yurur
EN_BUYUK = ("Qwen3.8-27B-GGUF", "Qwen3.8-27B-UD-Q4_K_M.gguf", 18)
SEVIYELER = {"hafif": HAFIF, "dengeli": VARSAYILAN, "guclu": BUYUK}  # elle secim; "otomatik" burada yok
SEVIYE = "otomatik"
TUMLESIK = re.compile(r"Radeon(\(TM\))? (\d{3}M )?Graphics|Radeon \d{3}M|UHD|Iris|Arc\(TM\) (\d{3}[TV] )?(GPU|Graphics)$|llvmpipe", re.I)


def kademe(vram, ram):
    """vram: ayri ekran kartinin bellegi (MiB), ram: toplam sistem bellegi (GB).
    Bos bellege bakilmaz: secim acilistan acilisa degisip yeniden dev dosya indirmesin.
    Ekran kartina sigmayan katmanlari llama.cpp islemciye ve RAM'e verir (hibrit)."""
    if vram >= 23000:
        return EN_BUYUK
    if vram >= 15000 and ram >= 20 or vram >= 7000 and ram >= 30:
        return BUYUK
    if vram >= 11000:
        return KALITELI
    if vram >= 7000 or vram > 0 and ram >= 15:
        return VARSAYILAN
    return HAFIF


def ekran_bellegi(liste):
    """`llama-server --list-devices` ciktisindan en buyuk ayri ekran karti (MiB); liste yoksa None."""
    if "Available devices" not in liste:
        return None
    kartlar = re.findall(r"^\s*\S+\s*: (.+) \((\d+) MiB, \d+ MiB free\)", liste, re.M)
    return max((int(m) for ad, m in kartlar if not TUMLESIK.search(ad)), default=0)


def ram_gb():
    """(toplam, su an bos) sistem bellegi; okunamazsa (0, 0)."""
    try:
        class Durum(ctypes.Structure):
            _fields_ = [("boy", ctypes.c_ulong), ("yuk", ctypes.c_ulong)] + [(f"b{i}", ctypes.c_ulonglong) for i in range(7)]
        d = Durum(boy=ctypes.sizeof(Durum))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(d))
        return d.b0 / 2**30, d.b1 / 2**30  # b0: toplam, b1: kullanilabilir fiziksel bellek
    except Exception:
        return 0, 0


def dosyalar(klasor, k):
    """(model yolu, goruntu parcasi yolu, adresler). Her deponun goruntu parcasi ayni adli: yerelde ayri adla durur."""
    depo, model, _ = k
    goz = GOZ if depo == VARSAYILAN[0] else f"{depo}-{GOZ}"
    kok = f"https://huggingface.co/unsloth/{depo}/resolve/main/"
    return klasor / model, klasor / goz, (kok + model, kok + GOZ)


def sec(exe, klasor, bayrak=0):
    """Bu bilgisayara uyan kademe. Kart okunamazsa ya da diskte yer yoksa eski varsayilan."""
    try:
        r = subprocess.run([str(exe), "--list-devices"], capture_output=True, timeout=60,
                           stdin=subprocess.DEVNULL, creationflags=bayrak)
        vram = ekran_bellegi((r.stdout + r.stderr).decode("utf-8", "replace"))
        if vram is None:
            return VARSAYILAN
        global SON_VRAM
        SON_VRAM = vram
        k = kademe(vram, ram_gb()[0])
        model, goz, _ = dosyalar(klasor, k)
        if k[2] > VARSAYILAN[2] and not (model.exists() and goz.exists()) and shutil.disk_usage(klasor).free < (k[2] + 5) * 1e9:
            return VARSAYILAN
        return k
    except (OSError, subprocess.SubprocessError):
        return VARSAYILAN


SON_VRAM = 0
def cekirdek():
    """Yapay zekaya verilecek islemci cekirdegi: fiziksel cekirdeklerin biri haric hepsi (mantiksalin yarisi - 1)."""
    return max(2, (os.cpu_count() or 8) // 2 - 1)


KILIT = threading.Lock()  # acilistaki indirme ile edit ayni dosyaya birlikte yazmasin


def kur(klasor, bildir, zorla=None):
    with KILIT:
        return _kur(klasor, bildir, zorla)


EGITILMIS = True  # ayar "egitilmis_model": Ragnar verisiyle egitilmis model varsa o kullanilir


def egitilmis(klasor):
    """(kademe, model yolu) ya da None: egitim/egit.py'nin yazdigi yapay_zeka/egitilmis/ klasoru."""
    bilgi, model = klasor / "egitilmis" / "bilgi.json", klasor / "egitilmis" / "model.gguf"
    if not (EGITILMIS and bilgi.exists() and model.exists()):
        return None
    try:
        depo = json.loads(bilgi.read_text(encoding="utf-8"))["taban"]
    except (OSError, ValueError, KeyError):
        return None
    k = next((k for k in (HAFIF, VARSAYILAN) if k[0] == depo), None)  # goruntu parcasi tabaninkiyle ayni
    return (k, model) if k else None


def _kur(klasor, bildir, zorla=None):
    """Eksik olani bir kere indirir; (sunucu programi, model, goruntu parcasi, kademe) dondurur."""
    import requests
    klasor.mkdir(exist_ok=True)
    exe = next(klasor.rglob("llama-server.exe"), None)
    if not exe:
        r = requests.get(SURUMLER, timeout=30)
        r.raise_for_status()
        paket = klasor / "llama.zip"
        indir(paket_adresi(r.json()), paket, bildir)
        with zipfile.ZipFile(paket) as z:
            z.extractall(klasor)
        paket.unlink()
        exe = next(klasor.rglob("llama-server.exe"))
    ozel = None if zorla else egitilmis(klasor)
    k = ozel[0] if ozel else zorla or SEVIYELER.get(SEVIYE) or sec(exe, klasor)
    if ozel:  # egitilmis model: yalniz tabanin goruntu parcasi gerekir
        _, goz, adresler = dosyalar(klasor, k)
        indir(adresler[1], goz, bildir)
        return exe, ozel[1], goz, k
    try:
        model, goz, adresler = dosyalar(klasor, k)
        for url, hedef in zip(adresler, (model, goz)):
            indir(url, hedef, bildir)
    except Exception:
        if k in (VARSAYILAN, HAFIF):
            raise
        k = VARSAYILAN  # buyuk model inemezse program calismaya devam etsin
        model, goz, adresler = dosyalar(klasor, k)
        for url, hedef in zip(adresler, (model, goz)):
            indir(url, hedef, bildir)
    return exe, model, goz, k


# ses olayi tanima (YAMNet, Apache 2.0): islemcide calisir, ekran karti gerektirmez
SES_MODELI = "https://huggingface.co/audiojs/yamnet/resolve/main/yamnet.fp16.onnx"
SES_OZETI = "0a1f3b050ebfdfa651e78fb12714c3c1fe750ceebd58529818a1ddddec515688"
SES_SINIFLARI = {"gulme": (13, 14, 15, 16, 17, 18), "bagirma": (6, 8, 9, 11)}


def ses_modeli(klasor):
    klasor.mkdir(exist_ok=True)
    yol = klasor / "yamnet.fp16.onnx"
    indir(SES_MODELI, yol, lambda *_: None)
    if hashlib.sha256(yol.read_bytes()).hexdigest() != SES_OZETI:
        yol.unlink()
        raise RuntimeError("ses modeli dosyasi beklenenden farkli, kullanilmadi")
    import onnxruntime
    return onnxruntime.InferenceSession(str(yol), providers=["CPUExecutionProvider"])


def ses_yamalari(x):
    """16 kHz mono ses -> YAMNet'in bekledigi log-mel parcalari [n, 96, 64] (0.96 sn, 0.48 sn arayla)."""
    import numpy as np
    x = np.pad(x, (0, max(0, 15600 - len(x))))
    mel = lambda f: 1127.0 * np.log1p(f / 700.0)
    kenar, m = np.linspace(mel(125.0), mel(7500.0), 66), mel(np.linspace(0, 8000, 257))[:, None]
    w = np.maximum(0, np.minimum((m - kenar[:-2]) / (kenar[1:-1] - kenar[:-2]),
                                 (kenar[2:] - m) / (kenar[2:] - kenar[1:-1]))).astype(np.float32)
    n = 1 + (len(x) - 400) // 160
    pencere = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(400) / 400)).astype(np.float32)
    spek = np.concatenate([np.abs(np.fft.rfft(x[160 * np.arange(i, min(i + 3000, n))[:, None] + np.arange(400)] * pencere, 512))
                           for i in range(0, n, 3000)]).astype(np.float32)
    log = np.log(spek @ w + 0.001)
    return np.stack([log[j:j + 96] for j in range(0, n - 95, 48)])


def ses_olaylari(model, x, esik=0.2, en_fazla=3):
    """[(saniye, "gulme"|"bagirma", guven)] guvene gore; ayni turden birbirine 3 sn'den yakin olan bir kez sayilir."""
    skor = model.run(None, {"patches": ses_yamalari(x)})[0]
    sonuc = []
    for tur, sinif in SES_SINIFLARI.items():
        v = skor[:, list(sinif)].max(1)
        secilen = []
        for i in v.argsort()[::-1]:
            if v[i] < esik or len(secilen) == en_fazla:
                break
            an = round(float(i) * 0.48 + 0.48, 1)
            if all(abs(an - a) >= 3 for a, _, _ in secilen):
                secilen.append((an, tur, round(float(v[i]), 2)))
        sonuc += secilen
    return sorted(sonuc, key=lambda o: -o[2])


def istek(metin, resimler):
    """resimler: [(saniye, jpeg)] -> llama-server sohbet istegi."""
    icerik = []
    for an, jpg in resimler:
        icerik += [{"type": "text", "text": f"Kare, {an:.0f}. saniye:"},
                   {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpg).decode()}}]
    return {"messages": [{"role": "user", "content": icerik + [{"type": "text", "text": metin}]}],
            "response_format": {"type": "json_object"}, "temperature": 0.2, "max_tokens": 500,
            "chat_template_kwargs": {"enable_thinking": False}}


class Sunucu:
    """with blogu boyunca model ekran kartinda durur, cikista bellek bosalir."""

    def __init__(self, klasor, bildir, bayrak=0):
        self.klasor, self.bildir, self.bayrak = klasor, bildir, bayrak
        self.yavas, self.neden = False, ""

    def __enter__(self):
        exe, model, goz, self.k = kur(self.klasor, self.bildir)
        # oyun ya da yayin programi acikken bos bellek yetmiyorsa bu sefer 9B (yalniz zaten inmisse)
        bos = ram_gb()[1]
        if self.k == BUYUK and 0 < bos < max(6, 25 - SON_VRAM / 1024) and all(p.exists() for p in dosyalar(self.klasor, VARSAYILAN)[:2]):
            self.neden = f"bos bellek az ({bos:.0f} GB)"
            exe, model, goz, self.k = kur(self.klasor, self.bildir, VARSAYILAN)
        try:
            return self._baslat(exe, model, goz)
        except RuntimeError:
            if self.k in (VARSAYILAN, HAFIF):
                raise
            return self._kucul("buyuk model acilamadi")

    def _kucul(self, neden):
        """Is surerken 9B'ye gecer; kalan klipler onunla devam eder."""
        if getattr(self, "islem", None):
            self.__exit__()
        self.neden, self.yavas = neden, False
        exe, model, goz, self.k = kur(self.klasor, self.bildir, VARSAYILAN)
        return self._baslat(exe, model, goz)

    def _baslat(self, exe, model, goz):
        import requests
        self.model = model.stem
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        self.gunluk = open(self.klasor / "llama.log", "wb")
        self.islem = subprocess.Popen(
            [str(exe), "-m", str(model), "--mmproj", str(goz), "-c", "8192",
             # 8 GB kartta model tasarsa uretim 2 parca/sn'ye duser ve Windows donar: ekran kartinda 2 GB bos birak (goruntu parcasinin payini sunucu kendi ekler)
             "--fit-target", "2048", "-np", "1", "-t", str(cekirdek()), "--jinja", "--host", "127.0.0.1", "--port", str(port)],
            stdout=self.gunluk, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=self.bayrak)
        for _ in range(600):  # 20 GB'lik modelin diskten okunmasi dakikalar surebilir
            if self.islem.poll() is not None:
                break
            try:
                if requests.get(self.url + "/health", timeout=2).ok:
                    return self
            except requests.RequestException:
                pass
            time.sleep(1)
        self.__exit__()
        raise RuntimeError("yapay zeka baslamadi, ayrinti: yapay_zeka/llama.log")

    def sor(self, metin, resimler):
        if self.yavas:
            self._kucul("buyuk model cok yavas")
        basla = time.time()
        try:
            cevap = self._sor(metin, resimler)
        except Exception:
            if self.k in (VARSAYILAN, HAFIF):
                raise
            self._kucul("buyuk model cevap veremedi")
            return self._sor(metin, resimler)
        # is gece tek basina calisir: yavaslik sorun degil, yalniz tek klip 10 dk'yi asiyorsa (bellek tasmasi) kuculur
        self.yavas = self.k not in (VARSAYILAN, HAFIF) and time.time() - basla > 600
        return cevap

    def _sor(self, metin, resimler):
        import requests
        r = requests.post(self.url + "/v1/chat/completions", json=istek(metin, resimler), timeout=900)
        r.raise_for_status()
        veri = r.json()
        self.hiz = veri.get("timings", {}).get("predicted_per_second", 0)
        return json.loads(veri["choices"][0]["message"]["content"])

    def __exit__(self, *_):
        self.islem.terminate()
        try:
            self.islem.wait(20)
        except subprocess.TimeoutExpired:
            self.islem.kill()
        self.gunluk.close()
