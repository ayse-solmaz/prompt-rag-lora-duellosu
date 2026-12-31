"""veri/egitim.jsonl dosyasını üretir (varsayılan 400 örnek, politika v1).

  python egitim_verisi_uret.py
  python egitim_verisi_uret.py --n 500 --tohum 7
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

from duello import VERI_KLASORU
from duello.istem import test_seti
from duello.veri_uretici import uret


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--tohum", type=int, default=42)
    args = ap.parse_args()
    if not 300 <= args.n <= 500:
        print("Uyarı: önerilen aralık 300-500 örnek.")

    test_mesajlari = {o["mesaj"] for o in test_seti()}
    ornekler = uret(args.n, args.tohum, "v1", test_mesajlari)
    yol = VERI_KLASORU / "egitim.jsonl"
    with yol.open("w", encoding="utf-8") as f:
        for o in ornekler:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")

    kararlar = Counter(json.loads(o["cevap"])["karar"] for o in ornekler)
    maddeler = Counter(json.loads(o["cevap"])["dayanak_maddeler"][0] for o in ornekler)
    print(f"{len(ornekler)} örnek yazıldı: {yol}")
    print("Karar dağılımı:", dict(kararlar))
    print("Birincil madde dağılımı:", dict(sorted(maddeler.items(), key=lambda x: int(x[0][1:]))))


if __name__ == "__main__":
    main()
