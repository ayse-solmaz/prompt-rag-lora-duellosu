"""sonuclar/*.jsonl dosyalarını tek bir karşılaştırma tablosunda toplar."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from . import SONUC_KLASORU, YONTEMLER
from .degerlendir import ozetle

YONTEM_ADI = {"prompt": "Yalnız prompt", "rag": "RAG", "lora": "LoRA", "rag_lora": "RAG + LoRA"}

SUTUNLAR = [
    ("model", "Model"),
    ("yontem", "Yöntem"),
    ("politika", "Politika"),
    ("json_gecerli", "Geçerli JSON"),
    ("sema_gecerli", "Şemaya uygun"),
    ("dogruluk", "Doğruluk"),
    ("karar", "Karar"),
    ("yuzde", "Geri ödeme"),
    ("kargo", "Kargo"),
    ("madde_isabet", "Madde isabeti"),
    ("getirme_isabet", "Getirme isabeti"),
    ("degisen_guncel", "Değişen sorular: güncel"),
    ("degisen_eski_kural", "Değişen sorular: eski kural"),
    ("gecikme_p50", "Gecikme p50 (sn)"),
    ("gecikme_p95", "Gecikme p95 (sn)"),
]
YUZDE_ALANLARI = {"json_gecerli", "sema_gecerli", "dogruluk", "karar", "yuzde", "kargo", "madde_isabet",
                  "getirme_isabet", "degisen_guncel", "degisen_eski_kural"}


def kayitlari_oku(klasor: Path = SONUC_KLASORU) -> list[dict]:
    kayitlar = []
    for yol in sorted(Path(klasor).glob("*.jsonl")):
        with yol.open(encoding="utf-8") as f:
            kayitlar += [json.loads(s) for s in f if s.strip()]
    return kayitlar


def satirlar(kayitlar: list[dict]) -> list[dict]:
    gruplar = defaultdict(list)
    for k in kayitlar:
        gruplar[(k["model"], k["yontem"], k["politika"])].append(k)
    sira = {y: i for i, y in enumerate(YONTEMLER)}
    sonuc = []
    for (model, yontem, politika), grup in sorted(gruplar.items(), key=lambda x: (x[0][2], x[0][0], sira.get(x[0][1], 99))):
        sonuc.append({"model": model, "yontem": yontem, "politika": politika, **ozetle(grup)})
    return sonuc


def _bicim(anahtar: str, deger) -> str:
    if deger is None:
        return "–"
    if anahtar == "yontem":
        return YONTEM_ADI.get(deger, deger)
    if anahtar in YUZDE_ALANLARI:
        return f"%{round(100 * deger)}"
    if isinstance(deger, float):
        return f"{deger:.2f}"
    return str(deger)


def markdown(satir_listesi: list[dict]) -> str:
    bas = "| " + " | ".join(ad for _, ad in SUTUNLAR) + " |"
    ayrac = "|" + "|".join("---" for _ in SUTUNLAR) + "|"
    govde = ["| " + " | ".join(_bicim(a, s.get(a)) for a, _ in SUTUNLAR) + " |" for s in satir_listesi]
    return "\n".join([bas, ayrac, *govde])


def degisen_sorular(kayitlar: list[dict]) -> str:
    """Politika v2'de cevabı değişen her soru için her yöntem ne dedi:
    güncel (v2 kuralı), ESKİ (v1 kuralı, ezber) veya yanlış."""
    v2 = [k for k in kayitlar if k["politika"] == "v2" and k["degisen_soru"]]
    if not v2:
        return ""
    sira = {y: i for i, y in enumerate(YONTEMLER)}
    sutunlar = sorted({(k["model"], k["yontem"]) for k in v2}, key=lambda x: (x[0], sira.get(x[1], 99)))
    hucre = {(k["id"], k["model"], k["yontem"]): ("güncel" if k["dogru"] else "**ESKİ**" if k["eski_kural"] else "yanlış")
             for k in v2}
    altin = {k["id"]: k["altin"] for k in v2}
    coklu_model = len({m for m, _ in sutunlar}) > 1
    ad = lambda m, y: f"{YONTEM_ADI.get(y, y)} ({m})" if coklu_model else YONTEM_ADI.get(y, y)
    satir = ["| Soru | v2'de doğru cevap | " + " | ".join(ad(m, y) for m, y in sutunlar) + " |",
             "|---|---|" + "|".join("---" for _ in sutunlar) + "|"]
    for sid in sorted(altin):
        a = altin[sid]
        satir.append(f"| {sid} | {a[0]}, %{a[1]}, {a[2]} | "
                     + " | ".join(hucre.get((sid, m, y), "–") for m, y in sutunlar) + " |")
    return "\n".join(satir)


def yaz(klasor: Path = SONUC_KLASORU) -> str:
    kayitlar = kayitlari_oku(klasor)
    satir_listesi = satirlar(kayitlar)
    if not satir_listesi:
        return "Henüz sonuç yok."
    md = markdown(satir_listesi)
    ayrinti = degisen_sorular(kayitlar)
    if ayrinti:
        md += ("\n\n## Politika değişince cevabı değişen sorular\n\n"
               "güncel = v2 kuralını uyguladı · ESKİ = v1 kuralını tekrarladı · yanlış = ikisi de değil\n\n" + ayrinti)
    (Path(klasor) / "tablo.md").write_text(md + "\n", encoding="utf-8")
    with (Path(klasor) / "ozet.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satir_listesi[0].keys()))
        w.writeheader()
        w.writerows(satir_listesi)
    return md
