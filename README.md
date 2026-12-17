# 🎯 İş Avcısı

Freelancer.com, BuiltByBit ve R10'daki yeni yazılım işlerini her 15 dakikada bir tarar. Uygun işleri **web sayfasında** listeler: iş linki, bütçe, teklif sayısı ve **kopyalanmaya hazır teklif metni**.

🌐 **Sayfa:** https://cyraennn.github.io/is-avcisi/

- Ücretsizdir. GitHub Actions üzerinde çalışır, bilgisayarın açık olması gerekmez.
- **Asla kendi başına teklif vermez.** Teklifi sen gönderirsin. Böylece hesapların spam ya da ban riskine girmez.

## Telegram bildirimi (isteğe bağlı)

Web sayfası tek başına yeterli. İstersen ayrıca Telegram bildirimi de açabilirsin:

### 1. Telegram botu oluştur
1. Telegram'da **@BotFather**'a yaz → `/newbot` → bir isim ve kullanıcı adı ver.
2. Verdiği **token**'ı kopyala (`123456:ABC...` gibi).
3. Kendi botunu bul ve ona **/start** yaz.
4. Tarayıcıda `https://api.telegram.org/bot<TOKEN>/getUpdates` aç. Çıkan yazıda `"chat":{"id":123456789` kısmındaki sayı senin **chat id**'n.

### 2. GitHub'a gizli bilgileri ekle
Repo → **Settings → Secrets and variables → Actions → New repository secret**
- `TELEGRAM_TOKEN` = BotFather'ın verdiği token
- `TELEGRAM_CHAT_ID` = chat id'n

Secret eklenmezse bot sadece web sayfasını günceller.

## Ayarlar
Ayarları `ayarlar.json` dosyasından değiştirebilirsin:
- `aramalar`: Freelancer'da aranacak kelimeler
- `en_fazla_teklif` / `en_az_butce_usd` / `en_fazla_yas_saat`: filtreler
- `uygun_kelimeler` / `yasak_kelimeler`: hangi işlerin bildirileceği
- `kimlik_isteyenleri_atla`: kimlik doğrulaması isteyen işleri atlar

## Notlar
- **BuiltByBit ve R10** sunucu IP'lerini engelleyebiliyor (403). Bu durumda bot o siteyi atlar, Freelancer taramaya devam eder. Hangi sitelere ulaşıldığını Actions kayıtlarında görebilirsin.
- GitHub zamanlanmış işleri yoğun saatlerde birkaç dakika geciktirebilir.
- Repo **public** olmalı. Public repolarda Actions süresi ücretsizdir. Token'lar Secrets içinde gizli kalır.
