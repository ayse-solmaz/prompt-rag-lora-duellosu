"""Politikanın kod hâli: doğru cevabı (altın etiketi) üretir.

Test ve eğitim verisindeki doğru cevaplar elle yazılmaz, buradan hesaplanır.
Böylece politika v1'den v2'ye geçtiğinde her sorunun yeni doğru cevabı
otomatik olarak bilinir. Sayılar politika/politika_v*.md ile aynı olmalı;
testler/kontrol.py bunu denetler.
"""
from __future__ import annotations

from dataclasses import dataclass

KATEGORILER = {
    "elektronik": "Elektronik",
    "giyim": "Giyim",
    "ic_giyim": "İç giyim",
    "kozmetik": "Kozmetik",
    "kitap": "Kitap",
    "ev_yasam": "Ev & Yaşam",
    "gida": "Gıda",
    "dijital": "Dijital",
}

KARARLAR = ("iade_onay", "degisim_onay", "red", "temsilciye_aktar")
KARGO = ("magaza", "musteri", "uygulanmaz")


@dataclass(frozen=True)
class Parametreler:
    surum: str
    cayma_gun: int          # M2
    premium_cayma_gun: int  # M3
    acilmis_oran: int       # M4
    yuksek_tutar: int       # M12
    kusur_gun: int = 60     # M5


POLITIKALAR = {
    "v1": Parametreler("v1", cayma_gun=14, premium_cayma_gun=30, acilmis_oran=80, yuksek_tutar=20_000),
    "v2": Parametreler("v2", cayma_gun=30, premium_cayma_gun=45, acilmis_oran=90, yuksek_tutar=10_000),
}


@dataclass(frozen=True)
class Karar:
    karar: str
    geri_odeme_yuzdesi: int
    kargo_ucreti: str
    maddeler: tuple[str, ...]

    def ozet(self) -> tuple[str, int, str]:
        """Doğruluk ölçümünde karşılaştırılan üç alan."""
        return (self.karar, self.geri_odeme_yuzdesi, self.kargo_ucreti)


def _red(*maddeler: str) -> Karar:
    return Karar("red", 0, "uygulanmaz", maddeler)


def karar_ver(o: dict, p: Parametreler) -> Karar:
    """o: sipariş bilgisi + mesajdan çıkan olgular.

    Beklenen alanlar: kategori, fiyat, gun, premium, son_sans, acilmis, kusurlu, talep.
    Sıra, politikadaki M14 öncelik sırasını izler.
    """
    kat = o["kategori"]
    premium = bool(o["premium"])
    kusurlu = bool(o["kusurlu"])
    acilmis = bool(o["acilmis"])
    degisim = o["talep"] == "degisim"
    ek = ("M3",) if premium else ()

    # M12: yüksek tutar her şeyden önce gelir.
    if o["fiyat"] > p.yuksek_tutar:
        return Karar("temsilciye_aktar", 0, "uygulanmaz", ("M12",))

    # M11: onaylanan taleplerde kargoyu kim öder?
    if kat == "dijital":
        kargo = "uygulanmaz"
    elif premium or kusurlu:
        kargo = "magaza"
    else:
        kargo = "musteri"

    # M5: kusurlu ürün.
    if kusurlu:
        if o["gun"] > p.kusur_gun:
            return Karar("temsilciye_aktar", 0, "uygulanmaz", ("M5",))
        if degisim:
            return Karar("degisim_onay", 0, kargo, ("M5",))
        return Karar("iade_onay", 100, kargo, ("M5",))

    # M6, M7, M8: iade kabul etmeyen ürünler.
    if acilmis and kat in ("kozmetik", "ic_giyim"):
        return _red("M6")
    if acilmis and kat == "dijital":
        return _red("M7")
    if kat == "gida":
        return _red("M8")

    # M13: süre aşımı (premium için M3 süresi).
    pencere = p.premium_cayma_gun if premium else p.cayma_gun
    if o["gun"] > pencere:
        return _red("M13", *ek)

    # M9: Son Şans ürünleri yalnızca açılmamışsa değiştirilir.
    if o["son_sans"]:
        if degisim and not acilmis:
            return Karar("degisim_onay", 0, kargo, ("M9", "M10", *ek))
        return _red("M9")

    # M10: değişim.
    if degisim:
        return Karar("degisim_onay", 0, kargo, ("M10", *ek))

    # M4 / M2: geri ödeme oranı.
    if acilmis:
        oran = 100 if kat == "giyim" else p.acilmis_oran
        return Karar("iade_onay", oran, kargo, ("M4", *ek))
    return Karar("iade_onay", 100, kargo, ("M2", *ek))


def olgular(ornek: dict) -> dict:
    """Test veya eğitim örneğini kural motorunun beklediği düz sözlüğe çevirir."""
    return {**ornek["siparis"], **ornek["olgular"]}


def altin(ornek: dict, surum: str) -> Karar:
    return karar_ver(olgular(ornek), POLITIKALAR[surum])
