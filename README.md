# 🎯 İş Avcısı

Freelancer.com, BuiltByBit ve R10'daki yeni yazılım işlerini her 15 dakikada bir tarar. Uygun bir iş bulunca **Telegram'a** iş linkini, bütçeyi, teklif sayısını ve **kopyalanmaya hazır teklif metnini** gönderir.

- Ücretsizdir. GitHub Actions üzerinde çalışır, bilgisayarın açık olması gerekmez.
- **Asla kendi başına teklif vermez.** Teklifi sen gönderirsin. Böylece hesapların spam ya da ban riskine girmez.

## Kurulum (bir kerelik, ~5 dakika)

### 1. Telegram botu oluştur
1. Telegram'da **@BotFather**'a yaz → `/newbot` → bir isim ve kullanıcı adı ver.
2. Verdiği **token**'ı kopyala (`123456:ABC...` gibi).
3. Kendi botunu bul ve ona **/start** yaz.
4. Tarayıcıda `https://api.telegram.org/bot<TOKEN>/getUpdates` aç. Çıkan yazıda `"chat":{"id":123456789` kısmındaki sayı senin **chat id**'n.

### 2. GitHub'a gizli bilgileri ekle
Repo → **Settings → Secrets and variables → Actions → New repository secret**
- `TELEGRAM_TOKEN` = BotFather'ın verdiği token
- `TELEGRAM_CHAT_ID` = chat id'n

### 3. Çalıştır
Repo → **Actions** sekmesi → "Is Avcisi" → **Run workflow**.
İlk çalışmada mevcut ilanları "görüldü" olarak işaretler ve Telegram'a "çalışmaya başladı" mesajı atar. Ondan sonra sadece **yeni** işleri bildirir.

## Ayarlar
Ayarları `ayarlar.json` dosyasından değiştirebilirsin:
- `aramalar`: Freelancer'da aranacak kelimeler
- `en_fazla_teklif` / `en_az_butce_usd` / `en_fazla_yas_saat`: filtreler
- `uygun_kelimeler` / `yasak_kelimeler`: hangi işlerin bildirileceği
- `kimlik_isteyenleri_atla`: kimlik doğrulaması isteyen işleri atlar

## Notlar
- **BuiltByBit ve R10** sunucu IP'lerini engelleyebiliyor (403). Bu durumda bot o siteyi atlar, Freelancer çalışmaya devam eder. Hangi sitelere ulaşıldığını Actions kayıtlarında görebilirsin.
- GitHub zamanlanmış işleri yoğun saatlerde birkaç dakika geciktirebilir.
- Repo **public** olmalı. Public repolarda Actions süresi ücretsizdir. Token'lar Secrets içinde gizli kalır.
