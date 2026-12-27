"""Yapay zeka programin icinde: llama.cpp sunucusu + Qwen3.5-9B (goruntu de gorur). Ollama gerekmez."""
import base64, json, socket, subprocess, threading, time, zipfile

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


KILIT = threading.Lock()  # acilistaki indirme ile edit ayni dosyaya birlikte yazmasin


def kur(klasor, bildir):
    with KILIT:
        return _kur(klasor, bildir)


def _kur(klasor, bildir):
    """Eksik olani bir kere indirir; sunucu programinin yolunu dondurur."""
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
    for ad in (MODEL, GOZ):
        indir(HF + ad, klasor / ad, bildir)
    return exe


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

    def __enter__(self):
        import requests
        exe = kur(self.klasor, self.bildir)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        self.gunluk = open(self.klasor / "llama.log", "wb")
        self.islem = subprocess.Popen(
            [str(exe), "-m", str(self.klasor / MODEL), "--mmproj", str(self.klasor / GOZ), "-c", "8192",
             # 8 GB kartta model tasarsa uretim 2 parca/sn'ye duser ve Windows donar: ekran kartinda 2 GB bos birak (goruntu parcasinin payini sunucu kendi ekler)
             "--fit-target", "2048", "-np", "1", "-t", "8", "--jinja", "--host", "127.0.0.1", "--port", str(port)],
            stdout=self.gunluk, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=self.bayrak)
        for _ in range(240):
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
        import requests
        r = requests.post(self.url + "/v1/chat/completions", json=istek(metin, resimler), timeout=300)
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
