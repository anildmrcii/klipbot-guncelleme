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
Hepsini koş: test_secim test_cizgi amd yayin tema app olcek gorsel yeniden guncelle ekran kalip (kalip birkaç dakika).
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

## Kurulum dosyası
klipbot.nsi (kurulum) ve baslat.nsi (KlipBot.exe) NSIS betikleri. Gömülü Python ve kütüphaneleri içeren
`paket` klasörü depoda yok; yeniden kurulum dosyası üretmek için yeniden hazırlanmalı.
