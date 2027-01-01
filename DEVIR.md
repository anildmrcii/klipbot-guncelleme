# KlipBot devir notu (29.12.2026)

Yeni sohbet: önce bu dosyayı oku. Kullanıcı Türkçe yazar; kısa, sade ve sıcak cevap ister.

## Proje
Yayıncı klip botu. Windows, Python + PySide6 masaüstü programı. Yayın kliplerini toplar, en iyi anları seçer,
dikey kısa video hazırlar, Discord'a gönderir. Kurulu yeri: `%LOCALAPPDATA%\Programs\KlipBot Studio`.

## Dallar
- `studio`: güncel kaynak (bu dal). `main` eski sürümdür, dokunma/kullanma.
- `arac`: AMD konuşma analizi paketi (klipbot.py belirli bir commit'e sabitli, silme).
- `varlik`: banner GIF'leri (program indiriyor, silme).

## Güncelleme yayınlama
Program açılışta/istekle `studio` dalından yalnız şu dosyaları alır: app.py ui.py klipbot.py yz.py marka.py guncelle.py.
**Yeni .py modülü ekleme** (listede olmayan dosya kullanıcıya gitmez).
Kullanıcı kuralı: testler geçince güncellemeyi sormadan yayınla. Tasarım değişikliklerinde önce göster.
Depo herkese açık: ayarlar.json, token, webhook, anahtar asla commit edilmez.

## Test
`QT_QPA_PLATFORM=offscreen python3 test_X.py` (ffmpeg, PySide6, Pillow gerekir). Çıkış koduna bak.
Hepsini koş: test_secim test_cizgi amd yayin tema app olcek gorsel yeniden guncelle ekran kurgu_ek tema_gecis eksikler kalip (kalip birkaç dakika).
test_cizgi ekran görüntüsünü /tmp/build/ekran/ içine yazar; klasör yoksa oluştur.

## Kurallar
- Kullanıcıya sormadan kendi kafana göre hiçbir şey ekleme ya da kaldırma (filtre, sınır, özellik, arayüz öğesi).
- Uçtan uca test etmeden teslim etme; yarım iş yok.
- Tasarımdan önce araştır. Sevilen stil: Movavi benzeri lacivert, renkli Tabler ikonları.
- Videolarda emoji istenmiyor (kaldırıldı, geri ekleme).
- Sırlar sohbete yazılmaz; token/şifre alanlarını kullanıcı kendisi doldurur. Testte Discord'a gönderim yapma.

## Son durum
- Yüz takibi (YuNet, ilk kullanımda iner): sabit duran yüz panelde kesiliyorsa kamera kutusu yüze kayar. Gerçek yayın klibinde denenmedi.
- Paketler: büyük ses kütüphanesi (2 GB, efektler/genis), OpenGameArt animasyonları. Meme sesleri telifli: depoya konmaz, klasörden eklenir.
- Model klip başına ses (kendi meme sesleri ya da tür) ve animasyon seçer (paket_sorusu, ses_sec). Gerçek modelle denenmedi.
- Ses klasörü bağlama (ayar ses_klasoru, tam yol, kopyasız). Sonniss 2026 paketi (sonniss_indir): kullanıcının bilgisayarı doğrudan Sonniss'ten indirir; depoya konmaz. Sunucu veri merkezinden 403 (bot denetimi) verdi, ev bağlantısından denenmedi; reddederse İndirilenler'deki zip'ler kullanılır. Denetimi aşmaya çalışma.
- Giriş/çıkış videosu Kütüphane sayfasından seçilir (marka/intro.mp4, outro.mp4).
- Edit başlamadan istek penceresi açılır (WP Ragnar tarzı hazır metin, "kurallar" ayarı). "Klipleri tara" yalnız listeler; seçip "Devam et" ile işlenir.
- Ses efektleri: sesince, seskalin, eko (patlama anında 2.5 sn, klibin sesi). Gerçek yayın klibinde kulakla denenmedi.
- 100 edit kalıbı (10 tarz x 10 ritim), son 30 tekrar etmez.
- Movavi mantığında zaman çizgisi: kırp, böl, sürükle, geri al, yakınlaştır. Oynatıcı ham klipleri oynatır;
  efektler "Videoyu oluştur" sonrası görünür. Tek video katmanı var.
- AMD ekran kartında konuşma analizi (whisper.cpp Vulkan) gerçek AMD donanımında henüz denenmedi.
- Yeni arayüz, zaman çizgisi ve önizlemeler gerçek Windows'ta kullanıcı tarafından henüz onaylanmadı.
- Arayüz v2 (31.12.2026, tasarım: claude.ai tuvali "KlipBot Studio arayüz v2"): Grafit teması yeni palet (zemin #0a0b0e, vurgu limon #b6f24a).
  Solda ikon şeridi (navlar), tek satır üst çubuk (☰ menü, sayfa başlığı, Ctrl+K komut çubuğu, geri/yinele, Rehber), altta 8 adımlı işlem hattı (hat_boya).
  Menüler ☰ düğmesinde (self.mbar bir QMenu); kısayollar pencereye eklenir. Tema seçimi yalnız Ayarlar > Genel'de.
  Editler: dikey kapaklı ızgara (e_dizilim pencere genişliğine göre), çoklu seçim + toplu Discord/Sil, sağda detay paneli.
  Kurgu: denetçi sağda tam boy, 7 sekme (Dönüştür, Renk, Hız, Efekt, Yazı, Ses, YZ) + altta kurala dayalı öneri kutusu (oneri_listesi;
  model gerekmez). İş sürüp edit kurguya gelmediyse "Yeni edit hazırlanıyor" yazar.
- "Videoyu oluştur" önce Dışa aktar penceresini açar (format, MB sınırı, kapak parçası/yazısı, normalize, bip, Discord/masaüstü,
  bekleyen taslakları sırayla). kb.olustur(ad, secenek); secenek yoksa eski otomatik teslim. Kapak: proje "kapak_parca", "kapak_yazi".
- Hız rampası: çizgideki anı böler, ortadaki parçaya 0,5x (HIZLAR sabit değerler; sürekli eğri yok). Kare dondurma: parça alanı
  "dondur" (≤3 sn), render sonrası tpad ile son kare uzar; zaman çizgisi önizlemesinde görünmez.
- Küfür bipleme (ayar bip): whisper cümle zamanı verdiği için kelimenin yeri harf sırasından tahmin edilir, birkaç yüz ms kayabilir.
  Kelime zamanı eklenirse kufur_anlari kesinleşir. Normalize (ayar normalize): birlestir sonunda loudnorm -14 LUFS.
- Eksikler turu (01.01.2027, test_eksikler.py):
  Bildirim (ui.Bildirim, Pencere.bildir): DURUM["sonuc"] değişince, Discord gönderiminde, sessiz güncelleme inince. Açılıştaki eski sonuç bildirilmez.
  Boş ekranlar ui.BosDurum (Kaynak, Analiz, Editler, Geçmiş). Panel'deki "İş akışı" kartı ve Analiz'in üst adım satırı kaldırıldı (alttaki hatla aynıydı).
  Kısayol listesi F1 (self.kisayollar, menü ve arac() kayıt eder). Sorunlar: klipbot.log'dan süzülür, alt hatta "⚠ n sorun".
  Ayarlar kendiliğinden kaydedilir (ay_zaman 700 ms, ayar_formu_kaydet(oto=True); bot anahtarı kutudan çıkınca). Kaydet düğmesi yok.
  Kanal şablonları: ayar "sablonlar" {ad: ayarlar}; anahtar, tema, oto_guncelle şablona girmez. Sihirbaza model seviyesi ve Discord alanları eklendi.
  Kurgu: dakikada bir editler/.otokayit/<ad>.json (yalnız geri al geçmişi doluysa), kapanışta ve başka edite geçerken de; kaydedince silinir.
  Tam ekran önizleme (F, Esc, ⛶), panel gizle Ctrl+[ / Ctrl+]. Pencere 1400'den darsa sol panel ve süre yazısı gizlenir (1080p %150 = 1280×720).
  Oluşturma sırası: kb.olustur her edit için try; DURUM["kuyruk"] durumları; arayüz bekleyeni "cikarildi" yapar, hatalıları kuyruk_secenek ile yeniden başlatır.
  Discord gönderimleri gonderilenler.json. Yükleme metni kb.yukleme_metni → video yanında .txt (Dışa aktar'da seçenek, ayar yukleme_metni).
  Güncelleme: uygula() yazmadan önce eski dosyaları yedek/<zaman> altına alır (son 3), geri_don() en yenisini yazar ve oto_guncelle kapanır.
  Yenilikler: GitHub commits API (studio, 30 not). Panel, Zeka, Geçmiş, Kütüphane tuval tasarımına göre yeniden dizildi.

## Kurulum dosyası
klipbot.nsi (kurulum) ve baslat.nsi (KlipBot.exe) NSIS betikleri. Gömülü Python ve kütüphaneleri içeren
`paket` klasörü depoda yok; yeniden kurulum dosyası üretmek için yeniden hazırlanmalı.
- Ragnar tarzı (02.01.2027): WP Ragnar "Funny Momment" listesinin 11 videosu ölçüldü (yüz büyütme 17 sn'de bir, ort. 3,5 sn;
  bulanık kaydırma geçişi 10-11 sn'de bir; renk/flaş/TV paraziti seyrek; boya/karakalem yok). Varsayılan ayar kurgu_tarzi="ragnar":
  klipbot.RAGNAR ve ragnar_plani; tepkili her parçada yüz büyütme (p["tepki"] saniye, 2,5-4), editte en fazla 2 vurgu efekti.
  "karisik" eski 100 kalıp. Modele sorulan soru degerlendirme_sorusu() (eğitim verisi de aynısını kullanır).
- Eğitim: egitim/veri_hazirla.py (yüz büyütme anları = patlama, yüz büyütülmüş kareler verilmez), egitim/egit.py (LoRA, yalnız dil
  katmanları; kayıp yalnız cevap üzerinden; birleştir; llama.cpp ile GGUF Q4_K_M), EGIT.bat. yz.egitilmis(): yapay_zeka/egitilmis/
  model.gguf + bilgi.json {"taban"} varsa o model, tabanın mmproj'u ile açılır (ayar egitilmis_model). Zeka sayfasında yükle/kaldır.
  egit.py küçük rastgele Qwen3.5 ile uçtan uca denendi (eğitim, birleştirme, GGUF); gerçek GPU'da çalıştırılmadı.
