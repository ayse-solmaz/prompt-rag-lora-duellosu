"""Yerelde Ollama ile düelloyu çalıştırır.

Örnekler:
  python calistir.py --yontem prompt rag --politika v1 v2
  python calistir.py --yontem lora rag_lora --model duello-lora --politika v1 v2
  python calistir.py --yontem prompt --limit 3        # hızlı deneme

Her (model, yöntem, politika) üçlüsü sonuclar/ altına ayrı bir .jsonl yazar;
en sonda sonuclar/tablo.md ve sonuclar/ozet.csv yeniden üretilir.
"""
from __future__ import annotations

import argparse
import re
import sys

from duello import SONUC_KLASORU, YONTEMLER, tablo
from duello.arka_uc import OllamaArkaUc
from duello.degerlendir import calistir, ozetle
from duello.getirici import Getirici, ollama_gomme
from duello.istem import jsonl_oku, politika_metni, test_seti


def dosya_adi(model: str, yontem: str, surum: str) -> str:
    guvenli = re.sub(r"[^A-Za-z0-9._-]+", "-", model).strip("-")
    return f"{guvenli}__{yontem}__{surum}.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yontem", nargs="+", choices=YONTEMLER, default=["prompt", "rag"])
    ap.add_argument("--politika", nargs="+", choices=["v1", "v2"], default=["v1"])
    ap.add_argument("--model", default="qwen3.5:4b", help="Ollama model adı")
    ap.add_argument("--etiket", default=None, help="Tabloda görünecek model adı (varsayılan: --model)")
    ap.add_argument("--gomme-modeli", default="bge-m3", help="Ollama gömme modeli")
    ap.add_argument("--adres", default="http://127.0.0.1:11434")
    ap.add_argument("--k", type=int, default=5, help="RAG'de getirilecek madde sayısı")
    ap.add_argument("--sabit", nargs="*", default=["M12"],
                    help="RAG istemine her zaman eklenecek maddeler (varsayılan: M12; kapatmak için boş bırak: --sabit)")
    ap.add_argument("--max-token", type=int, default=400)
    ap.add_argument("--limit", type=int, default=None, help="Yalnızca ilk N soruyu çalıştır")
    ap.add_argument("--devam", action="store_true", help="Sonuç dosyası tamamlanmış koşuları atla")
    args = ap.parse_args()

    ornekler = test_seti()[: args.limit] if args.limit else test_seti()
    etiket = args.etiket or args.model
    arka_uc = OllamaArkaUc(args.model, args.adres, max_token=args.max_token)
    print(f"Model yükleniyor: {args.model}")
    arka_uc.isit()

    gom = ollama_gomme(args.gomme_modeli, args.adres) if any(y in ("rag", "rag_lora") for y in args.yontem) else None
    for surum in args.politika:
        getirici = Getirici(politika_metni(surum), gom, k=args.k, sabit=args.sabit) if gom else None
        for yontem in args.yontem:
            yol = SONUC_KLASORU / dosya_adi(etiket, yontem, surum)
            if args.devam and yol.exists() and len(jsonl_oku(yol)) == len(ornekler):
                print(f"\n== {etiket} · {yontem} · politika {surum}: tamamlanmış, atlandı ==")
                continue
            print(f"\n== {etiket} · {yontem} · politika {surum} · {len(ornekler)} soru ==")
            kayitlar = calistir(
                ornekler, yontem, surum, arka_uc.uret, etiket, getirici,
                cikti_yolu=yol,
            )
            o = ozetle(kayitlar)
            print(f"   şemaya uygun %{100 * o['sema_gecerli']:.0f} · doğruluk %{100 * o['dogruluk']:.0f}"
                  f" · p50 {o['gecikme_p50']:.1f} sn")

    print("\n" + tablo.yaz())
    print(f"\nTablo: {SONUC_KLASORU / 'tablo.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
