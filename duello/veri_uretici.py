"""LoRA eğitim verisi üretir (politika v1'e göre etiketli).

- Olgular (kategori, tutar, gün, premium, ambalaj, kusur, talep) rastgele seçilir;
  günler ve tutarlar özellikle kural sınırlarının çevresinde yoğunlaşır.
- Doğru cevap kural motorundan gelir, müşteriye yanıt şablondan üretilir.
- Kural dallarının hepsi yeterince görünsün diye adaylar karar türüne göre
  gruplanır ve gruplardan sırayla seçilir.
- Mesaj şablonları ve ürün adları test setinden ayrıdır; testler/kontrol.py
  test mesajlarıyla benzerliği ölçer.
"""
from __future__ import annotations

import json
import random
from collections import defaultdict

from .istem import tl
from .kurallar import POLITIKALAR, Karar, Parametreler, karar_ver

URUNLER: dict[str, list[tuple[str, int, int]]] = {
    "elektronik": [
        ("Oyun kumandası", 900, 3500), ("Akıllı bileklik", 1200, 4500), ("Web kamerası", 700, 3000),
        ("Harici SSD 1 TB", 2500, 6000), ("27 inç monitör", 6000, 14000), ("Projeksiyon cihazı", 8000, 19000),
        ("Oyun konsolu", 17000, 26000), ("Oyun bilgisayarı", 32000, 60000), ("OLED televizyon", 22000, 55000),
        ("E-kitap okuyucu", 3500, 7500), ("Elektrikli tıraş makinesi", 1500, 5000),
    ],
    "giyim": [
        ("Yağmurluk", 900, 2500), ("Eşofman takımı", 700, 1800), ("Kumaş pantolon", 600, 1600),
        ("Deri bot", 2000, 5500), ("Kapüşonlu sweatshirt", 500, 1400), ("Gece elbisesi", 1500, 6000),
        ("Şişme yelek", 1200, 3200), ("Takım elbise", 6000, 24000),
    ],
    "ic_giyim": [
        ("Atlet seti", 200, 500), ("Saten gecelik", 400, 1200), ("Külotlu çorap seti", 150, 400),
        ("Termal içlik", 300, 900), ("Spor sütyeni", 300, 800),
    ],
    "kozmetik": [
        ("Fondöten", 400, 1500), ("Maskara", 200, 700), ("Güneş kremi", 300, 900),
        ("Saç serumu", 250, 800), ("Tıraş seti", 500, 1500), ("Oje seti", 150, 500),
    ],
    "kitap": [
        ("Polisiye roman", 120, 350), ("Yemek kitabı", 250, 700), ("İngilizce sözlük", 300, 900),
        ("Çizgi roman seti", 400, 1500), ("Bilim kurgu üçlemesi", 500, 1200),
    ],
    "ev_yasam": [
        ("Tost makinesi", 1200, 3500), ("Salon halısı", 2500, 12000), ("Fon perde", 800, 3000),
        ("Çalışma sandalyesi", 2500, 9000), ("Hava fritözü", 2500, 7000), ("Buharlı ütü", 1200, 4000),
        ("Yemek takımı", 1500, 6000), ("Köşe koltuk", 18000, 48000), ("Bulaşık makinesi", 14000, 30000),
    ],
    "gida": [
        ("Kuru kayısı 1 kg", 300, 600), ("Fındık ezmesi", 150, 400), ("Siyah zeytin 2 kg", 350, 800),
        ("Makarna kolisi", 250, 600), ("Yeşil çay", 100, 350), ("Üzüm pekmezi", 150, 400),
    ],
    "dijital": [
        ("Oyun kodu", 300, 2500), ("Fotoğraf düzenleme yazılımı lisansı", 1500, 6000), ("Sesli kitap", 80, 300),
        ("Dil kursu erişim kodu", 600, 3000), ("Dijital hediye kartı 250 TL", 250, 250),
    ],
}

SELAM = ["Merhaba,", "İyi günler,", "Selam,", "Merhabalar,", "Kolay gelsin,", ""]
GIRIS = [
    "{urun} siparişimle ilgili yazıyorum.",
    "Geçenlerde aldığım ürün hakkında bir talebim var ({urun}).",
    "{urun} siparişim elime ulaştı.",
    "Sipariş ettiğim ürün: {urun}.",
    "",
]
ACILMAMIS = {
    "_": ["Ürünün ambalajını hiç açmadım.", "Paket kapalı duruyor, hiç kullanmadım.",
          "Ürün kutusunda, jelatini bile açılmadı.", "Teslim aldığım gibi duruyor, açmadım."],
    "giyim": ["Ürünü hiç giymedim, poşeti açılmadı.", "Etiketi üzerinde, paketinden hiç çıkarmadım."],
    "ic_giyim": ["Paketi hiç açılmadı.", "Ürünü paketinden çıkarmadım."],
    "dijital": ["Kodu henüz görüntülemedim.", "E-postayla gelen kodu hiç açmadım."],
}
ACILMIS = {
    "_": ["Ürünü kutusundan çıkarıp birkaç kez kullandım.", "Ambalajını açtım ve bir süre kullandım.",
          "Paketi açıp denedim."],
    "giyim": ["Ürünü evde bir kez denedim.", "Paketini açıp üzerimde denedim."],
    "ic_giyim": ["Paketini açıp denedim.", "Bir kez denedim."],
    "kozmetik": ["Ürünü açıp bir kez denedim.", "Ambalajını açıp biraz kullandım."],
    "kitap": ["Kitabın jelatinini açıp birkaç bölüm okudum.", "Kitabı açıp yarısına kadar okudum."],
    "dijital": ["Kodu görüntüledim.", "Ürünü indirip etkinleştirdim."],
    "gida": ["Paketi açtım."],
}
SEBEP = {
    "_": ["Fikrimi değiştirdim.", "Beklediğim gibi çıkmadı.", "Aynı ürünü başka yerde daha uygun buldum.",
          "Hediye için almıştım ama vazgeçtik.", "Artık ihtiyacım kalmadı.", "Rengini beğenmedim."],
    "giyim": ["Bedeni uymadı.", "Kalıbı bana göre değil."],
    "ic_giyim": ["Bedeni uymadı."],
    "kozmetik": ["Tonu bana uymadı.", "Kokusunu sevmedim."],
    "kitap": ["Konusu ilgimi çekmedi."],
    "gida": ["Yanlışlıkla fazla sipariş vermişim.", "Fikrimi değiştirdim.", "Evde aynısı varmış."],
    "dijital": ["Fikrimi değiştirdim.", "Yanlış ürünü seçmişim.", "Artık ihtiyacım kalmadı."],
}
KUSUR = {
    "elektronik": ["Ürün hiç açılmıyor.", "Şarj olmuyor.", "Ekranında ölü pikseller var.",
                   "Birkaç dakika çalışıp kendiliğinden kapanıyor."],
    "ev_yasam": ["Parçalarından biri kırık geldi.", "Çalıştırınca garip bir ses çıkarıp duruyor.",
                 "Montaj parçaları eksik çıktı."],
    "giyim": ["Dikişi sökük geldi.", "Fermuarı bozuk.", "Kumaşında yırtık var."],
    "ic_giyim": ["Lastiği kopuk geldi.", "Dikişleri sökük çıktı."],
    "kozmetik": ["Kapağı kırık geldi, ürün akmış.", "Ambalajın içi yarı boş geldi."],
    "kitap": ["Bazı sayfaları eksik basılmış.", "Cildi dağılmış halde geldi."],
    "gida": ["Paket şişmiş ve kötü kokuyor.", "Son kullanma tarihi geçmiş.",
             "Kutu ezilmiş, ürün dökülmüş halde geldi."],
    "dijital": ["Kod geçersiz hatası veriyor.", "Kod sisteme tanımlanmıyor, sürekli hata alıyorum."],
}
YANLIS_URUN = "Bana sipariş ettiğimden farklı bir ürün gönderilmiş."
TALEP = {
    "iade": ["Para iadesi istiyorum.", "İade etmek istiyorum.", "Ücretimi geri alabilir miyim?",
             "Ürünü iade edip paramı almak istiyorum."],
    "degisim": ["Başka bir modelle değiştirmek istiyorum.", "Para iadesi değil, değişim istiyorum.",
                "Değişim yapabilir miyiz?", "Bir başkasıyla değiştirebilir misiniz?"],
    "degisim_giyim": ["Başka bir bedenle değiştirmek istiyorum.", "Farklı bir renkle değiştirebilir miyiz?"],
}
GUN_ARALIKLARI = [((1, 10), 25), ((11, 17), 20), ((18, 27), 12), ((28, 33), 15), ((34, 57), 10), ((58, 63), 12), ((64, 120), 6)]


def _sec(r: random.Random, sozluk: dict, kat: str) -> str:
    return r.choice(sozluk.get(kat) or sozluk["_"])


def _tutar(r: random.Random, alt: int, ust: int) -> int:
    if alt == ust:
        return alt
    adim = 10 if ust < 2000 else 50 if ust < 10000 else 250
    return int(round(r.uniform(alt, ust) / adim) * adim)


def olgu_uret(r: random.Random) -> tuple[dict, dict, str]:
    kat = r.choices(list(URUNLER), weights=[16, 14, 9, 11, 9, 16, 9, 9])[0]
    urun, alt, ust = r.choice(URUNLER[kat])
    (g1, g2), = r.choices([a for a, _ in GUN_ARALIKLARI], weights=[w for _, w in GUN_ARALIKLARI])
    kusurlu = r.random() < 0.3
    siparis = {
        "urun": urun,
        "kategori": kat,
        "fiyat": _tutar(r, alt, ust),
        "gun": r.randint(g1, g2),
        "premium": r.random() < 0.3,
        "son_sans": kat not in ("dijital", "gida") and r.random() < 0.2,
    }
    olgular = {
        "acilmis": kusurlu or r.random() < 0.5,
        "kusurlu": kusurlu,
        "talep": "degisim" if r.random() < (0.1 if kat == "dijital" else 0.3) else "iade",
    }
    parcalar = [r.choice(SELAM), r.choice(GIRIS).format(urun=urun)]
    if kusurlu:
        parcalar.append(YANLIS_URUN if kat != "dijital" and r.random() < 0.15 else r.choice(KUSUR[kat]))
    else:
        parcalar.append(_sec(r, ACILMIS if olgular["acilmis"] else ACILMAMIS, kat))
        parcalar.append(_sec(r, SEBEP, kat))
    if olgular["talep"] == "degisim" and kat in ("giyim", "ic_giyim") and r.random() < 0.6:
        parcalar.append(r.choice(TALEP["degisim_giyim"]))
    else:
        parcalar.append(r.choice(TALEP[olgular["talep"]]))
    parcalar = [p for p in parcalar if p]
    if len(parcalar) > 1 and parcalar[0].endswith(","):
        parcalar[1] = _kucuk_bas(parcalar[1])
    return siparis, olgular, " ".join(parcalar)


def _kucuk_bas(metin: str) -> str:
    """Türkçe kurala göre ilk harfi küçültür (İ→i, I→ı)."""
    ilk = {"İ": "i", "I": "ı"}.get(metin[0], metin[0].lower())
    return ilk + metin[1:]


def _yuzde_eki(y: int) -> str:
    ek = {100: "'ü", 90: "'ı", 80: "'i", 50: "'si"}.get(y, "'i")
    return f"%{y}{ek}"


def musteriye_yanit(k: Karar, o: dict, p: Parametreler) -> str:
    kargo = {
        "magaza": "Kargo ücretini biz karşılıyoruz.",
        "musteri": "Kargo ücreti size aittir.",
        "uygulanmaz": "Dijital ürün olduğu için kargo gerekmiyor.",
    }[k.kargo_ucreti]
    birincil = k.maddeler[0]
    if k.karar == "iade_onay":
        metin = f"İade talebinizi onayladık; ödemenizin {_yuzde_eki(k.geri_odeme_yuzdesi)} iade edilecek."
        if k.geri_odeme_yuzdesi < 100:
            metin += f" Ürün açıldığı için %{100 - k.geri_odeme_yuzdesi} yeniden stoklama kesintisi uygulanıyor."
        return f"{metin} {kargo}"
    if k.karar == "degisim_onay":
        on = "Kusurlu ürününüzü yenisiyle değiştiriyoruz." if birincil == "M5" else "Değişim talebinizi onayladık."
        return f"{on} {kargo}"
    if k.karar == "temsilciye_aktar":
        if birincil == "M12":
            return (f"Ürün tutarı {tl(p.yuksek_tutar)} üzerinde olduğu için talebinizi müşteri temsilcimize aktardık; "
                    "en kısa sürede sizinle iletişime geçecek.")
        return (f"Kusur teslimattan {p.kusur_gun} gün sonra bildirildiği için talebiniz garanti sürecine giriyor; "
                "müşteri temsilcimiz sizinle iletişime geçecek.")
    pencere = p.premium_cayma_gun if o["premium"] else p.cayma_gun
    neden = {
        "M6": "kozmetik ve iç giyim ürünleri ambalajı açıldıktan sonra hijyen nedeniyle iade ve değişim kabul edilmiyor.",
        "M7": "dijital ürünlerde kod görüntülendikten veya ürün etkinleştirildikten sonra iade ve değişim yapılamıyor.",
        "M8": "gıda ürünlerinde yalnızca kusurlu ürünler iade edilebiliyor.",
        "M13": f"{pencere} günlük cayma süresi dolduğu için talebinizi karşılayamıyoruz.",
        "M9": "Son Şans ürünlerinde para iadesi yapılmıyor; ambalajı açılmamış ürünleri cayma süresi içinde değiştirebiliyoruz.",
    }[birincil]
    return f"Üzgünüz, {neden}"


def cevap_json(k: Karar, o: dict, p: Parametreler) -> str:
    return json.dumps(
        {
            "karar": k.karar,
            "geri_odeme_yuzdesi": k.geri_odeme_yuzdesi,
            "kargo_ucreti": k.kargo_ucreti,
            "dayanak_maddeler": list(k.maddeler),
            "musteriye_yanit": musteriye_yanit(k, o, p),
        },
        ensure_ascii=False,
    )


def uret(n: int = 400, tohum: int = 42, surum: str = "v1", yasakli_mesajlar: set[str] = frozenset()) -> list[dict]:
    r = random.Random(tohum)
    p = POLITIKALAR[surum]
    gruplar: dict[tuple, list[dict]] = defaultdict(list)
    gorulen = set()
    for _ in range(n * 20):
        siparis, olgular, mesaj = olgu_uret(r)
        anahtar = (mesaj, json.dumps(siparis, sort_keys=True))
        if mesaj in yasakli_mesajlar or anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        o = {**siparis, **olgular}
        k = karar_ver(o, p)
        gruplar[(k.karar, k.geri_odeme_yuzdesi, k.maddeler[0])].append(
            {"siparis": siparis, "mesaj": mesaj, "olgular": olgular, "cevap": cevap_json(k, o, p)}
        )
    # Gruplardan sırayla seç: her kural dalı görünür, kalabalık dallar baskın olmaz.
    for g in gruplar.values():
        r.shuffle(g)
    secilen, sira = [], sorted(gruplar)
    while len(secilen) < n and any(gruplar.values()):
        for anahtar in sira:
            if gruplar[anahtar] and len(secilen) < n:
                secilen.append(gruplar[anahtar].pop())
    r.shuffle(secilen)
    return [{"id": f"E{i:03d}", **ornek} for i, ornek in enumerate(secilen, 1)]
