"""Çıktıyı ayrıştırır, puanlar ve bir yöntemi test setinin tamamında çalıştırır.

Metrikler
- json_gecerli : çıktı tek bir JSON nesnesi olarak ayrıştı mı
                 (yalnızca ```json çiti ve <think> bloğu temizlenir; etrafta
                 başka metin varsa geçersiz sayılır)
- sema_gecerli : sema/iade_karari.schema.json'a tam uyuyor mu
- dogru        : şemaya uygun VE karar, geri_odeme_yuzdesi, kargo_ucreti üçü de doğru
- alan doğrulukları, madde isabeti (tahmin edilen maddelerden en az biri doğru mu)
- eski_kural   : cevap, politikanın ÖNCEKİ sürümünün doğru cevabıyla mı aynı
                 (yalnızca v1 ile v2 cevabı farklı olan sorularda anlamlı)
- sure_sn      : getirme + üretim, duvar saati
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Callable

from . import SEMA_YOLU
from .istem import mesajlar, politika_metni, sorgu_metni
from .kurallar import altin

_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)
_CIT = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)
_dogrulayici = None


def _sema():
    global _dogrulayici
    if _dogrulayici is None:
        from jsonschema import Draft202012Validator

        _dogrulayici = Draft202012Validator(json.loads(SEMA_YOLU.read_text(encoding="utf-8")))
    return _dogrulayici


def ayristir(metin: str) -> tuple[dict | None, str | None]:
    t = _THINK.sub("", metin or "").strip()
    m = _CIT.match(t)
    if m:
        t = m.group(1).strip()
    try:
        nesne = json.loads(t)
    except json.JSONDecodeError as e:
        return None, f"JSON ayrıştırılamadı: {e.msg}"
    if not isinstance(nesne, dict):
        return None, "JSON bir nesne değil"
    return nesne, None


def puanla(metin: str, ornek: dict, surum: str) -> dict:
    hedef = altin(ornek, surum)
    onceki = altin(ornek, "v1") if surum != "v1" else None
    nesne, hata = ayristir(metin)

    sema_hatalari = [] if nesne is None else [h.message for h in _sema().iter_errors(nesne)]
    sema_gecerli = nesne is not None and not sema_hatalari

    if nesne is not None:
        tahmin = (nesne.get("karar"), nesne.get("geri_odeme_yuzdesi"), nesne.get("kargo_ucreti"))
        maddeler = nesne.get("dayanak_maddeler")
        maddeler = set(maddeler) if isinstance(maddeler, list) and all(isinstance(x, str) for x in maddeler) else set()
    else:
        tahmin, maddeler = (None, None, None), set()

    alan = {
        "karar_dogru": tahmin[0] == hedef.karar,
        "yuzde_dogru": tahmin[1] == hedef.geri_odeme_yuzdesi and not isinstance(tahmin[1], bool),
        "kargo_dogru": tahmin[2] == hedef.kargo_ucreti,
    }
    degisen = onceki is not None and onceki.ozet() != hedef.ozet()
    return {
        "json_gecerli": nesne is not None,
        "sema_gecerli": sema_gecerli,
        "hata": hata or ("; ".join(sema_hatalari[:3]) if sema_hatalari else None),
        "tahmin": list(tahmin),
        "tahmin_maddeler": sorted(maddeler),
        "altin": list(hedef.ozet()),
        "altin_maddeler": list(hedef.maddeler),
        **alan,
        "dogru": sema_gecerli and all(alan.values()),
        "madde_isabet": bool(maddeler & set(hedef.maddeler)),
        "degisen_soru": degisen,
        "eski_kural": degisen and sema_gecerli and list(tahmin) == list(onceki.ozet()),
    }


def calistir(
    ornekler: list[dict],
    yontem: str,
    surum: str,
    uret: Callable,
    model_adi: str,
    getirici=None,
    cikti_yolu: str | Path | None = None,
    yazdir: Callable[[str], None] | None = print,
) -> list[dict]:
    """Bir yöntemi bir politika sürümüyle test setinin tamamında çalıştırır."""
    politika = politika_metni(surum) if yontem == "prompt" else None
    if yontem in ("rag", "rag_lora") and getirici is None:
        raise ValueError(f"{yontem} için getirici gerekli")

    kayitlar = []
    for i, ornek in enumerate(ornekler, 1):
        getirme_sn, getirilen, aranan, maddeler = 0.0, [], [], None
        if getirici is not None and yontem in ("rag", "rag_lora"):
            bas = time.perf_counter()
            bulunan = getirici.ara(sorgu_metni(ornek))
            parcalar = getirici.sabitle(bulunan)
            getirme_sn = time.perf_counter() - bas
            maddeler = [p.metin for p in parcalar]
            getirilen = [p.madde for p in parcalar]   # istemde ne varsa (sabitler dahil)
            aranan = [p.madde for p in bulunan]       # yalnızca aramanın bulduğu

        u = uret(mesajlar(yontem, ornek, politika, maddeler))
        puan = puanla(u.metin, ornek, surum)
        kayit = {
            "id": ornek["id"],
            "model": model_adi,
            "yontem": yontem,
            "politika": surum,
            "cikti": u.metin,
            "sure_sn": round(getirme_sn + u.sure_sn, 4),
            "getirme_sn": round(getirme_sn, 4),
            "cikti_token": u.cikti_token,
            "getirilen_maddeler": getirilen,
            "aranan_maddeler": aranan,
            # Getirme isabeti aramayı ölçer: sabit maddeler sayılmaz, sonuçlar eski koşularla karşılaştırılabilir.
            "getirme_isabet": bool(set(aranan) & set(puan["altin_maddeler"])) if aranan else None,
            **puan,
        }
        kayitlar.append(kayit)
        if yazdir:
            isaret = "✓" if kayit["dogru"] else ("·" if kayit["sema_gecerli"] else "✗")
            yazdir(f"  [{yontem}/{surum}] {i:>2}/{len(ornekler)} {ornek['id']} {isaret} {kayit['sure_sn']:.1f} sn")

    if cikti_yolu:
        yol = Path(cikti_yolu)
        yol.parent.mkdir(parents=True, exist_ok=True)
        with yol.open("w", encoding="utf-8") as f:
            for k in kayitlar:
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
    return kayitlar


def _yuzdelik(degerler: list[float], p: float) -> float:
    s = sorted(degerler)
    if not s:
        return float("nan")
    i = max(0, min(len(s) - 1, round(p / 100 * len(s) + 0.5) - 1))
    return s[i]


def ozetle(kayitlar: list[dict]) -> dict:
    n = len(kayitlar)
    oran = lambda anahtar, grup=kayitlar: (sum(bool(k[anahtar]) for k in grup) / len(grup)) if grup else None
    sureler = [k["sure_sn"] for k in kayitlar]
    degisen = [k for k in kayitlar if k["degisen_soru"]]
    tokenli = [k for k in kayitlar if k.get("cikti_token")]
    getirmeli = [k for k in kayitlar if k.get("getirme_isabet") is not None]
    return {
        "n": n,
        "json_gecerli": oran("json_gecerli"),
        "sema_gecerli": oran("sema_gecerli"),
        "dogruluk": oran("dogru"),
        "karar": oran("karar_dogru"),
        "yuzde": oran("yuzde_dogru"),
        "kargo": oran("kargo_dogru"),
        "madde_isabet": oran("madde_isabet"),
        "getirme_isabet": oran("getirme_isabet", getirmeli) if getirmeli else None,
        "degisen_n": len(degisen),
        "degisen_guncel": oran("dogru", degisen) if degisen else None,
        "degisen_eski_kural": oran("eski_kural", degisen) if degisen else None,
        "gecikme_ort": sum(sureler) / n if n else None,
        "gecikme_p50": _yuzdelik(sureler, 50),
        "gecikme_p95": _yuzdelik(sureler, 95),
        "token_sn": (sum(k["cikti_token"] for k in tokenli) / sum(k["sure_sn"] for k in tokenli)) if tokenli else None,
    }
