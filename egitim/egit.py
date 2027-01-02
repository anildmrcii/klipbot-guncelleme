"""KlipBot modelini Ragnar verisiyle egitir (LoRA), birlestirir ve programin kullandigi GGUF'a cevirir.

Tek komut (NVIDIA kartli bilgisayarda):
    python egit.py VERI_KLASORU --taban 4B        # 8 GB kart (RTX 4060)
    python egit.py VERI_KLASORU --taban 9B        # 12 GB ve ustu (RTX 4070/4080)

VERI_KLASORU: veri_hazirla.py ciktisi (veri.jsonl + kareler/).
Sonunda KlipBot/yapay_zeka/egitilmis/ icine model.gguf ve bilgi.json yazilir; program bir sonraki editte onu kullanir.
Goruntu katmanlarina dokunulmaz: programin indirdigi mmproj dosyasi aynen calisir.

Kurulum (bir kere):  pip install torch --index-url https://download.pytorch.org/whl/cu128
                     pip install transformers peft accelerate bitsandbytes pillow gguf sentencepiece
"""
import argparse, json, math, random, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

TABANLAR = {"4B": ("unsloth/Qwen3.5-4B", "Qwen3.5-4B-GGUF"), "9B": ("unsloth/Qwen3.5-9B", "Qwen3.5-9B-GGUF")}
LLAMA_CPP_ARSIV = "https://github.com/ggml-org/llama.cpp/archive/refs/heads/master.tar.gz"


def ornekleri_oku(klasor):
    satirlar = [json.loads(s) for s in (klasor / "veri.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
    random.Random(7).shuffle(satirlar)
    ayir = max(1, len(satirlar) // 10)
    return satirlar[ayir:], satirlar[:ayir]  # %10 sinav: egitimde hic gorulmez


def mesajlar(ornek, klasor, cevapli=True):
    """veri.jsonl satiri -> islemcinin bekledigi mesajlar ve resimler."""
    from PIL import Image
    resimler, icerik = [], []
    for p in ornek["messages"][0]["content"]:
        if p["type"] == "image":
            resimler.append(Image.open(klasor / p["image"]).convert("RGB"))
            icerik.append({"type": "image"})
        else:
            icerik.append({"type": "text", "text": p["text"]})
    m = [{"role": "user", "content": icerik}]
    if cevapli:
        m.append({"role": "assistant", "content": [{"type": "text", "text": ornek["messages"][1]["content"][0]["text"]}]})
    return m, resimler


def kodla(islemci, ornek, klasor, en_uzun):
    """input_ids, attention, goruntu tensorleri ve yalniz cevabi ogreten etiketler."""
    m, resimler = mesajlar(ornek, klasor)
    tam = islemci.apply_chat_template(m, tokenize=False, add_generation_prompt=False, enable_thinking=False)
    soru = islemci.apply_chat_template(m[:1], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    x = islemci(text=[tam], images=resimler or None, return_tensors="pt")
    n_soru = islemci(text=[soru], images=resimler or None, return_tensors="pt")["input_ids"].shape[1]
    etiket = x["input_ids"].clone()
    etiket[:, :n_soru] = -100  # soruyu ezberlemesin, cevabi ogrensin
    if x["input_ids"].shape[1] > en_uzun:
        return None
    x["labels"] = etiket
    return x


def cevap_kaybi(model, x):
    """Kayip yalniz sondaki cevap uzerinden: 248 bin kelimelik sozlukte tum dizinin olasiliklari GB'larca bellek ister."""
    import torch
    etiket = x.pop("labels")
    n = int((etiket != -100).sum()) + 1
    logit = model(**x, logits_to_keep=n).logits[:, :-1].float()
    return torch.nn.functional.cross_entropy(logit.reshape(-1, logit.shape[-1]), etiket[:, -(n - 1):].reshape(-1), ignore_index=-100)


def cevap_uret(model, islemci, ornek, klasor):
    import torch
    m, resimler = mesajlar(ornek, klasor, cevapli=False)
    metin = islemci.apply_chat_template(m, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    x = islemci(text=[metin], images=resimler or None, return_tensors="pt").to(model.device)
    with torch.no_grad():
        y = model.generate(**x, max_new_tokens=200, do_sample=False)
    yazi = islemci.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True)[0]
    try:
        return json.loads(re.search(r"\{.*\}", yazi, re.S).group(0))
    except (AttributeError, ValueError):
        return {}


def sinav(model, islemci, sinav_seti, klasor):
    """Egitimde gorulmemis orneklerde: tur dogrulugu ve patlama saniyesi hatasi."""
    dogru, hata, n = 0, [], 0
    for o in sinav_seti:
        beklenen = json.loads(o["messages"][1]["content"][0]["text"])
        c = cevap_uret(model, islemci, o, klasor)
        n += 1
        dogru += (c.get("tur") == "siradan") == (beklenen["tur"] == "siradan")
        if beklenen["tur"] != "siradan":
            try:
                hata.append(abs(float(c.get("patlama")) - beklenen["patlama"]))
            except (TypeError, ValueError):
                hata.append(10.0)
    return {"tepki_mi_dogru": f"{dogru}/{n}", "patlama_hatasi_sn": round(sum(hata) / max(1, len(hata)), 2)}


def gguf_yap(birlesik, hedef, quantize):
    """HF klasoru -> bf16 GGUF -> Q4_K_M. llama.cpp'nin ceviricisi (conversion ve gguf-py ile) indirilir."""
    import io, os, tarfile
    kok = birlesik.parent / "llama.cpp"
    if not (kok / "convert_hf_to_gguf.py").exists():
        veri = urllib.request.urlopen(LLAMA_CPP_ARSIV, timeout=300).read()
        with tarfile.open(fileobj=io.BytesIO(veri)) as t:
            for u in t.getmembers():
                ad = u.name.split("/", 1)[-1]
                if ad == "convert_hf_to_gguf.py" or ad.startswith(("conversion/", "gguf-py/")):
                    u.name = ad
                    t.extract(u, kok, filter="data")
    ham = birlesik.parent / "model-bf16.gguf"
    subprocess.run([sys.executable, str(kok / "convert_hf_to_gguf.py"), str(birlesik), "--outtype", "bf16", "--outfile", str(ham)],
                   check=True, env={**os.environ, "PYTHONPATH": str(kok / "gguf-py")})
    if quantize:
        subprocess.run([str(quantize), str(ham), str(hedef), "Q4_K_M"], check=True)
        ham.unlink()
    else:
        print("llama-quantize bulunamadi: bf16 model kullanilacak (daha buyuk ve yavas)")
        shutil.move(ham, hedef)


def quantize_bul(klipbot, yer):
    """llama-quantize: KlipBot'un llama klasorunde yoksa llama.cpp'nin hazir surumunden (islemci paketi) indirilir."""
    import io, os, platform, zipfile, tarfile
    for p in [*(klipbot / "yapay_zeka").rglob("llama-quantize*"), *yer.rglob("llama-quantize*")]:
        if p.is_file() and p.suffix in ("", ".exe"):
            return p
    try:
        surum = json.loads(urllib.request.urlopen("https://api.github.com/repos/ggml-org/llama.cpp/releases/latest", timeout=30).read())
        ara = "bin-win-cpu-x64.zip" if os.name == "nt" else "bin-ubuntu-x64"
        adres = next(x["browser_download_url"] for x in surum["assets"] if ara in x["name"])
        veri = urllib.request.urlopen(adres, timeout=600).read()
        hedef = yer / "llama_bin"
        if adres.endswith(".zip"):
            zipfile.ZipFile(io.BytesIO(veri)).extractall(hedef)
        else:
            tarfile.open(fileobj=io.BytesIO(veri)).extractall(hedef, filter="data")
        p = next(p for p in hedef.rglob("llama-quantize*") if p.is_file())
        if os.name != "nt":
            p.chmod(0o755)
        return p
    except Exception as h:  # indirilemezse bf16 kalir
        print("llama-quantize indirilemedi:", h)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("veri", type=Path)
    ap.add_argument("--taban", choices=TABANLAR, default="4B")
    ap.add_argument("--klipbot", type=Path, default=Path(__file__).resolve().parent.parent, help="KlipBot klasoru")
    ap.add_argument("--tur", type=int, default=3, help="veri kac kez dolasilsin (epoch)")
    ap.add_argument("--en_uzun", type=int, default=6144, help="bundan uzun ornek atlanir (bellek)")
    ap.add_argument("--once_atla", action="store_true", help="egitim oncesi sinavi atla (sonucu zaten biliniyorsa)")
    ap.add_argument("--deneme", default="", help="yalniz kod denemesi: kucuk rastgele model klasoru")
    a = ap.parse_args()

    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForImageTextToText, AutoProcessor

    hf_adi, gguf_depo = TABANLAR[a.taban]
    kaynak = a.deneme or hf_adi
    cikti = a.veri / f"egitim_{a.taban}"
    cikti.mkdir(exist_ok=True)
    egitim, sinav_seti = ornekleri_oku(a.veri)
    islemci = AutoProcessor.from_pretrained(kaynak)
    gpu = torch.cuda.is_available()
    if not gpu and not a.deneme:
        sys.exit("NVIDIA ekran karti (CUDA) bulunamadi. torch'u CUDA'li kur: pip install torch --index-url https://download.pytorch.org/whl/cu128")
    ayar = {}
    if gpu:
        from transformers import BitsAndBytesConfig
        ayar = {"quantization_config": BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                          bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True),
                "device_map": {"": 0}, "dtype": torch.bfloat16}
    # use_kernels=False: hub'in hazir cekirdekleri Windows'ta olmayan triton'u istiyor; PyTorch yolu yavas ama calisir
    model = AutoModelForImageTextToText.from_pretrained(kaynak, use_kernels=False, **ayar)
    if gpu:
        # prepare_model_for_kbit_training kullanilmaz: 248 bin kelimelik gomme katmanini fp32'ye cevirip 8 GB karti tasiriyor
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model.enable_input_require_grads()
    once = sinav(model, islemci, sinav_seti, a.veri) if not (a.deneme or a.once_atla) else {}
    print("egitimden once:", once, flush=True)
    if gpu:
        torch.cuda.empty_cache()
    lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear",
                      exclude_modules=r".*(visual|vision|merger|lm_head).*", task_type="CAUSAL_LM")
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()
    kodlu = [x for x in (kodla(islemci, o, a.veri, a.en_uzun) for o in egitim) if x is not None]
    print(f"{len(kodlu)} egitim ornegi, {len(sinav_seti)} sinav ornegi", flush=True)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4, weight_decay=0.0)
    biriktir, adim_say = 8, math.ceil(len(kodlu) * a.tur / 8)
    plan = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 5) * max(0.05, 1 - s / max(1, adim_say)))
    model.train()
    basla, adim, toplam = time.time(), 0, 0.0
    for tur in range(a.tur):
        random.Random(tur).shuffle(kodlu)
        for i, x in enumerate(kodlu):
            x = {k: v.to(model.device) for k, v in x.items()}
            kayip = cevap_kaybi(model, x) / biriktir
            kayip.backward()
            toplam += kayip.item()
            del x, kayip
            if gpu:
                torch.cuda.empty_cache()  # 8 GB kartta parcalanan bellek Windows'ta RAM'e tasip egitimi 10 kat yavaslatiyor
            if tur == 0 and i < 3 and gpu:
                print(f"ornek {i + 1}: {time.time() - basla:.0f} sn, ekran karti {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)
            if (i + 1) % biriktir == 0 or i == len(kodlu) - 1:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step(); plan.step(); opt.zero_grad()
                adim += 1
                print(f"tur {tur + 1}/{a.tur} adim {adim}/{adim_say} kayip {toplam:.3f} ({time.time() - basla:.0f} sn)", flush=True)
                toplam = 0.0
    model.save_pretrained(cikti / "lora")
    model.eval()
    sonra = sinav(model, islemci, sinav_seti, a.veri) if not a.deneme else {}
    print("egitimden sonra:", sonra, flush=True)
    # birlestir: tam hassasiyetli taban + LoRA (islemcide, bellek yetsin diye ekran kartina yuklenmez)
    del model, opt
    if gpu:
        torch.cuda.empty_cache()
    from peft import PeftModel
    taban = AutoModelForImageTextToText.from_pretrained(kaynak, dtype=torch.bfloat16, device_map={"": "cpu"}, use_kernels=False)
    birlesik = PeftModel.from_pretrained(taban, cikti / "lora").merge_and_unload()
    birlesik.save_pretrained(cikti / "birlesik")
    islemci.save_pretrained(cikti / "birlesik")
    if a.deneme:
        gguf_yap(cikti / "birlesik", cikti / "deneme.gguf", None)
        print("DENEME TAMAM")
        return
    hedef_k = a.klipbot / "yapay_zeka" / "egitilmis"
    hedef_k.mkdir(parents=True, exist_ok=True)
    gguf_yap(cikti / "birlesik", hedef_k / "model.gguf.yeni", quantize_bul(a.klipbot, cikti))
    (hedef_k / "model.gguf.yeni").replace(hedef_k / "model.gguf")
    (hedef_k / "bilgi.json").write_text(json.dumps({"taban": gguf_depo, "ornek": len(kodlu), "once": once, "sonra": sonra,
                                                     "tarih": time.strftime("%Y-%m-%d %H:%M")}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("TAMAM:", hedef_k / "model.gguf")


if __name__ == "__main__":
    main()
