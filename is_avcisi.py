"""
Is Avcisi - Freelancer, BuiltByBit ve R10'daki yeni yazilim islerini bulup Telegram'a bildirir.
GitHub Actions ile her 15 dakikada bir calisir (bkz. .github/workflows/calistir.yml).

Bot asla kendi basina teklif vermez; sadece isi ve hazir teklif metnini gonderir.
Gerekli ortam degiskenleri: TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
"""
import html
import json
import os
import re
import sys
import time

import requests
from bs4 import BeautifulSoup

KLASOR = os.path.dirname(os.path.abspath(__file__))
AYAR_DOSYASI = os.path.join(KLASOR, "ayarlar.json")
GORULEN_DOSYASI = os.path.join(KLASOR, "gorulen.json")
ISLER_DOSYASI = os.path.join(KLASOR, "docs", "isler.json")
EN_FAZLA_KAYIT = 300
TARAYICI = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}
ZAMAN_ASIMI = 20


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- ayar / durum

def yukle_json(yol, varsayilan):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return varsayilan


def kaydet_json(yol, veri):
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- filtre

_TR = str.maketrans("ıİşŞğĞüÜöÖçÇâÂîÎ", "iissgguuoocCaaii")


def tr_sade(metin):
    """Turkce harfleri sadelestirip kucuk harfe cevirir: "SATIŞ" -> "satis"."""
    return metin.translate(_TR).lower()


def _kelime_var(metin, kelimeler):
    metin = tr_sade(metin)
    for k in kelimeler:
        k = tr_sade(k)
        if len(k) <= 3:  # "api", "bot", "lua" gibi kisa kelimeler tam kelime olarak aransin
            if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", metin):
                return k
        elif k in metin:
            return k
    return None


def uygun_mu(metin, ayar):
    m = metin.lower()
    if _kelime_var(m, ayar["yasak_kelimeler"]):
        return False
    return _kelime_var(m, ayar["uygun_kelimeler"]) is not None


def kategori(metin):
    m = metin.lower()
    if any(k in m for k in ("minecraft", "spigot", "paper", "bukkit", "plugin")):
        return "minecraft"
    if any(k in m for k in ("roblox", "luau")):
        return "roblox"
    if any(k in m for k in ("flutter", "react native", "android", "mobile app", "mobil")):
        return "mobil"
    if any(k in m for k in ("website", "web sitesi", "wordpress", "landing")):
        return "web"
    return "python"


# ---------------------------------------------------------------- teklif sablonlari

SABLONLAR = {
    "minecraft": (
        "Hi! I'm a Java 21 / Paper 1.21+ plugin developer and I can build this for you. "
        "Everything will be configurable through config.yml and optimized for live servers.\n"
        "Recent work: {portfoy}\n"
        "If you share the full feature list, I'll send a fixed price and delivery time. "
        "I can show you a demo before you pay."
    ),
    "roblox": (
        "Hi! I can write this as clean Luau scripts (client + server), with all values in one config "
        "table and notes on how to hook it up.\n"
        "Some of my work: {portfoy}\n"
        "Send me the details and I'll give you a fixed price and delivery time."
    ),
    "mobil": (
        "Hi! I build Android apps with Flutter and React Native (Firebase / REST API backends). "
        "I can deliver clean, documented code and keep you updated with test builds (APK) along the way.\n"
        "Portfolio: {portfoy}\n"
        "Could you share the main screens/features? I'll reply with a fixed price and timeline."
    ),
    "web": (
        "Hi! I can build this website for you: responsive, fast and easy to update. "
        "I'll share a preview link before final delivery.\n"
        "Portfolio: {portfoy}\n"
        "Send me the pages and features you need and I'll give you a fixed price and timeline."
    ),
    "python": (
        "Hi! I write Python automation, scrapers and bots (requests/Playwright/Selenium, Telegram & "
        "Discord, FastAPI). I can deliver a clean, documented script with setup instructions, and "
        "show you a working demo before final delivery.\n"
        "Portfolio: {portfoy}\n"
        "Could you share a few more details? I'll reply with a fixed price and delivery time."
    ),
}

R10_SABLON = (
    "Merhaba, ilanınızı gördüm. DEÜ BÖTE öğrencisiyim; Python otomasyon/bot, Flutter-React Native "
    "Android uygulamaları ve web siteleri yapıyorum. Detayları paylaşırsanız aynı gün net fiyat ve "
    "süre veririm, teslimden önce çalışır hâlini gösteririm. Örnek iş: {portfoy}"
)


# ---------------------------------------------------------------- kaynaklar

def freelancer(ayar, gorulen):
    f = ayar["freelancer"]
    simdi = time.time()
    bulunan, yeni_idler = [], []
    for sorgu in f["aramalar"]:
        try:
            r = requests.get(
                "https://www.freelancer.com/api/projects/0.1/projects/active/",
                params={"compact": "true", "limit": 50, "full_description": "true",
                        "job_details": "true", "query": sorgu},
                headers=TARAYICI, timeout=ZAMAN_ASIMI)
            r.raise_for_status()
            projeler = r.json().get("result", {}).get("projects", [])
        except Exception as e:
            log("Freelancer hata:", sorgu, e)
            continue
        for p in projeler:
            pid = str(p["id"])
            if pid in gorulen or pid in yeni_idler:
                continue
            yeni_idler.append(pid)
            yas_saat = (simdi - p.get("time_submitted", 0)) / 3600
            teklif = (p.get("bid_stats") or {}).get("bid_count", 0)
            kur = (p.get("currency") or {}).get("exchange_rate", 1) or 1
            butce = p.get("budget") or {}
            usd = (butce.get("maximum") or butce.get("minimum") or 0) * kur
            if yas_saat > f["en_fazla_yas_saat"] or teklif > f["en_fazla_teklif"] or usd < f["en_az_butce_usd"]:
                continue
            if p.get("local") or p.get("nonpublic") or p.get("hireme"):
                continue
            if f.get("kimlik_isteyenleri_atla") and p.get("is_seller_kyc_required"):
                continue
            yetenekler = " ".join(j.get("name", "") for j in p.get("jobs", []))
            baslik = p.get("title", "")
            metin = f"{baslik} {yetenekler}"
            tam_metin = metin + " " + (p.get("description") or "")
            # yasak kelimeler her yerde aranir; uygunluk = baslikta uygun kelime VEYA
            # istenen yeteneklerden en az 2'si bizim listemizde
            if _kelime_var(tam_metin.lower(), ayar["yasak_kelimeler"]):
                continue
            bizim = {y.lower() for y in f.get("uygun_yetenekler", [])}
            eslesen = [j.get("name", "") for j in p.get("jobs", []) if j.get("name", "").lower() in bizim]
            if not (uygun_mu(baslik, ayar) or len(eslesen) >= 2):
                continue
            c = p.get("currency") or {}
            bulunan.append({
                "_id": pid,
                "site": "Freelancer",
                "baslik": p.get("title", ""),
                "link": "https://www.freelancer.com/projects/" + p.get("seo_url", pid),
                "butce": f"{c.get('code', '')} {butce.get('minimum', '?')}-{butce.get('maximum', '?')} (~${round(usd)})",
                "teklif": f"{teklif} teklif",
                "ozet": (p.get("description") or "")[:300],
                "aciklama": (p.get("description") or "")[:1500],
                "yetenekler": yetenekler,
                "kategori": kategori(metin),
            })
        time.sleep(1)
    return bulunan, yeni_idler


def builtbybit(ayar, gorulen):
    bulunan, yeni_idler = [], []
    for url in ayar["builtbybit"]["sayfalar"]:
        try:
            r = requests.get(url, headers=TARAYICI, timeout=ZAMAN_ASIMI)
            if r.status_code != 200:
                log("BuiltByBit erisilemedi:", r.status_code, url[:60])
                continue
        except Exception as e:
            log("BuiltByBit hata:", e)
            continue
        sadece_istek = "requesting" in url
        soup = BeautifulSoup(r.text, "html.parser")
        for it in soup.select(".structItem--thread"):
            if it.select_one(".structItem-status--sticky"):
                continue
            a = None
            for link in it.select(".structItem-title a[href*='/threads/']"):
                a = link
            if not a:
                continue
            m = re.search(r"\.(\d+)/", a.get("href", ""))
            if not m:
                continue
            tid = "bbb" + m.group(1)
            if tid in gorulen or tid in yeni_idler:
                continue
            yeni_idler.append(tid)
            baslik = a.get_text(strip=True)
            istek_gibi = re.search(r"hir|need|look|want|request|paid|seek|commission|budget|wanted", baslik, re.I)
            if not sadece_istek and not istek_gibi:
                continue
            if not uygun_mu(baslik + " " + url, ayar):
                continue
            cevap = it.select_one(".structItem-cell--meta dd")
            bulunan.append({
                "_id": tid,
                "site": "BuiltByBit",
                "baslik": baslik,
                "link": "https://builtbybit.com/threads/" + m.group(1) + "/",
                "butce": "ilanda yazıyor olabilir",
                "teklif": f"{cevap.get_text(strip=True) if cevap else '?'} cevap",
                "ozet": "",
                "kategori": kategori(baslik + " " + url),
            })
        time.sleep(1)
    return bulunan, yeni_idler


def r10(ayar, gorulen):
    bulunan, yeni_idler = [], []
    for url in ayar["r10"]["sayfalar"]:
        try:
            r = requests.get(url, headers=TARAYICI, timeout=ZAMAN_ASIMI)
            if r.status_code != 200:
                log("R10 erisilemedi:", r.status_code)
                continue
        except Exception as e:
            log("R10 hata:", e)
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for li in soup.select("li.thread"):
            a = li.select_one("a[id^=thread_title_]")
            if not a:
                continue
            tid = "r10" + a["id"].replace("thread_title_", "")
            if tid in gorulen or tid in yeni_idler:
                continue
            yeni_idler.append(tid)
            baslik = a.get_text(strip=True)
            if "kural" in baslik.lower() or not uygun_mu(baslik, ayar):
                continue
            bulunan.append({
                "_id": tid,
                "site": "R10",
                "baslik": baslik,
                "link": "https://www.r10.net/showthread.php?t=" + tid[3:],
                "butce": "-",
                "teklif": "",
                "ozet": "",
                "kategori": "r10",
            })
    return bulunan, yeni_idler


# ---------------------------------------------------------------- yapay zeka (OpenRouter)

AI_TALIMAT = """Sen bir freelance yazilimcinin is asistanisin. Asagidaki profile gore her ilani degerlendir.

PROFIL:
{profil}

Her ilan icin:
- "uygun": bu kisi bu isi gercekten yapabilir mi ve yapmali mi (true/false)
- "puan": 0-10 arasi; yapabilirlik + kazanma sansi + butce/emek orani (dusuk teklif sayisi ve net tanim puani artirir)
- "neden": Turkce, en fazla 1 kisa cumle
- "teklif": uygunsa, ilana OZEL, samimi ve somut bir teklif metni. Ilanin dili Turkceyse (or. R10) Turkce, degilse Ingilizce yaz. 60-110 kelime. Ilandaki somut istekleri nasil yapacagini 1-2 cumleyle anlat, portfoy linkini ekle, teslimden once demo gosterebilecegini soyle, en sonda 1 net soru sor. Abartma, sahte deneyim uydurma, "I have X years" gibi seyler YAZMA.
- "fiyat": uygunsa onerilen fiyat (ilanin para biriminde, butce araliginin icinde, ornek "USD 180")
- "sure": uygunsa onerilen teslim suresi (ornek "5 gun")

SADECE su formatta gecerli bir JSON dizi dondur, baska hicbir sey yazma:
[{{"i":0,"uygun":true,"puan":7,"neden":"...","teklif":"...","fiyat":"...","sure":"..."}}]

ILANLAR:
{ilanlar}"""


def _json_dizi_cikar(metin):
    metin = re.sub(r"```(?:json)?", "", metin)
    bas, son = metin.find("["), metin.rfind("]")
    if bas == -1 or son == -1:
        raise ValueError("JSON dizi bulunamadi")
    return json.loads(metin[bas:son + 1])


def ai_degerlendir(isler, ayar):
    """Isleri OpenRouter ucretsiz modeline puanlatir. Anahtar yoksa ya da hata olursa
    isleri oldugu gibi dondurur (anahtar kelime filtresi yine calismis olur)."""
    a = ayar.get("ai", {})
    anahtar = os.environ.get("OPENROUTER_API_KEY")
    if not isler or not a.get("acik") or not anahtar:
        return isler, []
    secilen = isler[:a.get("tek_seferde_en_fazla_is", 8)]
    kalan = isler[len(secilen):]
    ilanlar = json.dumps([{
        "i": n, "site": x["site"], "baslik": x["baslik"], "aciklama": (x.get("aciklama") or x.get("ozet") or "")[:900],
        "yetenekler": x.get("yetenekler", ""), "butce": x["butce"], "teklif_sayisi": x["teklif"],
    } for n, x in enumerate(secilen)], ensure_ascii=False)
    istem = AI_TALIMAT.format(profil=a["profil"], ilanlar=ilanlar)

    for model in a.get("modeller", []):
        try:
            r = requests.post("https://openrouter.ai/api/v1/chat/completions",
                              headers={"Authorization": f"Bearer {anahtar}",
                                       "HTTP-Referer": "https://github.com/Cyraennn/is-avcisi",
                                       "X-Title": "Is Avcisi"},
                              json={"model": model, "temperature": 0.3,
                                    "messages": [{"role": "user", "content": istem}]},
                              timeout=120)
            if r.status_code != 200:
                log(f"AI {model}: HTTP {r.status_code} {r.text[:150]}")
                continue
            icerik = r.json()["choices"][0]["message"]["content"] or ""
            sonuclar = _json_dizi_cikar(icerik)
        except Exception as e:
            log(f"AI {model} hata: {e}")
            continue
        log(f"AI degerlendirmesi: {model}, {len(sonuclar)} sonuc")
        en_az = a.get("en_az_puan", 6)
        tutulan = []
        for s_ in sonuclar:
            try:
                is_ = secilen[int(s_["i"])]
            except (KeyError, ValueError, IndexError, TypeError):
                continue
            puan = int(float(s_.get("puan", 0)))
            if not s_.get("uygun") or puan < en_az:
                log(f"  elendi ({puan}): {is_['baslik'][:60]} - {s_.get('neden', '')}")
                continue
            is_["ai"] = {"model": model, "puan": puan, "neden": s_.get("neden", ""),
                         "fiyat": s_.get("fiyat", ""), "sure": s_.get("sure", "")}
            if s_.get("teklif"):
                is_["ai_teklif"] = s_["teklif"].strip()
            tutulan.append(is_)
        tutulan.sort(key=lambda x: -x["ai"]["puan"])
        if kalan:
            log(f"{len(kalan)} ilan bir sonraki taramaya birakildi (AI limiti).")
        return tutulan, kalan
    log("AI kullanilamadi; ilanlar bir sonraki taramada tekrar denenecek.")
    return [], isler


# ---------------------------------------------------------------- telegram

def teklif_metni(is_, portfoy):
    if is_.get("ai_teklif"):
        return is_["ai_teklif"]
    if is_["kategori"] == "r10":
        return R10_SABLON.format(portfoy=portfoy)
    return SABLONLAR[is_["kategori"]].format(portfoy=portfoy)


def web_listesine_ekle(isler, portfoy):
    """Bulunan isleri docs/isler.json'a ekler (web sayfasi bu dosyayi okur)."""
    veri = yukle_json(ISLER_DOSYASI, {"isler": []})
    mevcut = {i["link"] for i in veri["isler"]}
    simdi = int(time.time())
    for is_ in isler:
        if is_["link"] in mevcut:
            continue
        kayit = {k: v for k, v in is_.items() if k not in ("aciklama", "ai_teklif", "_id")}
        kayit["bulundu"] = simdi
        kayit["teklif_metni"] = teklif_metni(is_, portfoy)
        veri["isler"].insert(0, kayit)
    veri["isler"] = veri["isler"][:EN_FAZLA_KAYIT]
    veri["son_tarama"] = simdi
    os.makedirs(os.path.dirname(ISLER_DOSYASI), exist_ok=True)
    kaydet_json(ISLER_DOSYASI, veri)


def telegram_gonder(metin):
    token = os.environ.get("TELEGRAM_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return True  # Telegram istege bagli; ayarlanmamissa sadece web sayfasi kullanilir
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          data={"chat_id": chat, "text": metin[:4000], "parse_mode": "HTML",
                                "disable_web_page_preview": "true"}, timeout=ZAMAN_ASIMI)
        if not r.ok:
            log("Telegram hata:", r.status_code, r.text[:200])
        return r.ok
    except Exception as e:
        log("Telegram hata:", e)
        return False


def ntfy_gonder(is_, ayar):
    """Telefona anlik bildirim (ntfy.sh). Konu adi NTFY_TOPIC gizli degiskeninde."""
    konu = os.environ.get("NTFY_TOPIC")
    if not konu:
        return
    ai = is_.get("ai") or {}
    baslik = f"[{ai.get('puan', '?')}/10] {is_['site']}: {is_['baslik']}"[:200]
    govde = f"{is_['butce']} | {is_['teklif']}\n{ai.get('neden', '')}"[:900]
    try:
        r = requests.post(f"https://ntfy.sh/{konu}", data=govde.encode("utf-8"),
                          headers={"Title": baslik.encode("utf-8"),
                                   "Click": is_["link"], "Priority": "high", "Tags": "briefcase"},
                          timeout=ZAMAN_ASIMI)
        if not r.ok:
            log("ntfy hata:", r.status_code, r.text[:200])
    except Exception as e:
        log("ntfy hata:", e)


def mesaj_olustur(is_, portfoy):
    e = html.escape
    teklif = teklif_metni(is_, portfoy)
    satirlar = [
        f"🆕 <b>{e(is_['site'])}</b>: {e(is_['baslik'])}",
        f"💰 {e(is_['butce'])}   👥 {e(is_['teklif'])}",
        f"🔗 {e(is_['link'])}",
    ]
    if is_["ozet"]:
        satirlar.append("📝 " + e(is_["ozet"].replace("\n", " ")) + "…")
    satirlar.append("\n✍️ <b>Hazır teklif (kopyala):</b>\n<code>" + e(teklif) + "</code>")
    return "\n".join(satirlar)


# ---------------------------------------------------------------- ana akis

def main():
    ayar = yukle_json(AYAR_DOSYASI, None)
    if not ayar:
        log("ayarlar.json okunamadi")
        sys.exit(1)
    if os.environ.get("AI_TEST") == "true":
        ornek = [{"site": "Freelancer", "baslik": "Python script to scrape product prices into Google Sheets",
                  "butce": "USD 100-250", "teklif": "4 teklif", "ozet": "", "kategori": "python", "link": "test",
                  "aciklama": "I need a Python script that scrapes prices from 3 e-commerce sites daily and writes them to a Google Sheet.",
                  "yetenekler": "Python, Web Scraping"},
                 {"site": "Freelancer", "baslik": "iOS SwiftUI fitness app", "butce": "USD 500-1000",
                  "teklif": "10 teklif", "ozet": "", "kategori": "mobil", "link": "test2",
                  "aciklama": "Native iOS app in SwiftUI with HealthKit.", "yetenekler": "iPhone, Swift"}]
        sonuc, _ = ai_degerlendir(ornek, ayar)
        for x in sonuc:
            log("TEST SONUC:", x["baslik"], "->", json.dumps(x.get("ai"), ensure_ascii=False))
            log("TEST TEKLIF:", x.get("ai_teklif", "(yok)"))
        log("AI_TEST bitti (durum dosyalari degismedi).")
        return
    gorulen = yukle_json(GORULEN_DOSYASI, {})
    ilk_calisma = not gorulen.get("_baslatildi")

    tum_isler, tum_yeni = [], []
    for ad, fonk in (("freelancer", freelancer), ("builtbybit", builtbybit), ("r10", r10)):
        if not ayar.get(ad, {}).get("acik"):
            continue
        isler, yeni = fonk(ayar, gorulen)
        log(f"{ad}: {len(yeni)} yeni ilan, {len(isler)} uygun")
        tum_isler += isler
        tum_yeni += yeni

    tum_isler, bekleyen = ai_degerlendir(tum_isler, ayar)
    # AI'in degerlendiremedigi ilanlar "gorulmedi" kalsin, sonraki taramada tekrar denensin
    bekleyen_idler = {x["_id"] for x in bekleyen}
    tum_yeni = [i for i in tum_yeni if i not in bekleyen_idler]

    # web sayfasi: uygun isler her zaman listeye eklenir (ilk calismada da)
    web_listesine_ekle(tum_isler, ayar["portfoy"])
    log(f"Web listesine {len(tum_isler)} is eklendi.")

    # Telefon bildirimi (ntfy): ilk kez ayarlandiginda bir deneme bildirimi
    if os.environ.get("NTFY_TOPIC") and not gorulen.get("_ntfy_ok"):
        try:
            requests.post(f"https://ntfy.sh/{os.environ['NTFY_TOPIC']}",
                          data="Bildirimler açık. Puanı yüksek yeni iş çıkınca buraya düşecek.".encode("utf-8"),
                          headers={"Title": "Is Avcisi baglandi", "Tags": "white_check_mark"},
                          timeout=ZAMAN_ASIMI)
            gorulen["_ntfy_ok"] = True
        except Exception as e:
            log("ntfy deneme hata:", e)

    # Telefon bildirimi (ntfy): sadece puani yuksek yeni isler
    bildirim_puan = ayar.get("bildirim", {}).get("en_az_puan", 8)
    for is_ in tum_isler[:5]:
        if (is_.get("ai") or {}).get("puan", 0) >= bildirim_puan:
            ntfy_gonder(is_, ayar)

    # Telegram (istege bagli): ilk calismada eski ilanlarla bombardiman yapma
    if ilk_calisma:
        telegram_gonder("✅ İş Avcısı çalışmaya başladı.")
    else:
        for is_ in tum_isler[:10]:
            telegram_gonder(mesaj_olustur(is_, ayar["portfoy"]))
            time.sleep(1)

    simdi = int(time.time())
    for i in tum_yeni:
        gorulen[i] = simdi
    gorulen["_baslatildi"] = simdi
    # dosya sisman diye 14 gunden eski kayitlari sil
    sinir = simdi - 14 * 86400
    gorulen = {k: v for k, v in gorulen.items() if k == "_baslatildi" or v >= sinir}
    kaydet_json(GORULEN_DOSYASI, gorulen)


if __name__ == "__main__":
    main()
