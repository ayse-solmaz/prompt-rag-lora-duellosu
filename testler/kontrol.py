"""Model çalıştırmadan önce verinin ve kodun tutarlı olduğunu denetler.

  python testler/kontrol.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from duello import VERI_KLASORU  # noqa: E402
from duello.degerlendir import _sema, ayristir, puanla  # noqa: E402
from duello.getirici import Getirici, maddelere_bol  # noqa: E402
from duello.istem import jsonl_oku, politika_metni, test_seti  # noqa: E402
from duello.kurallar import KATEGORILER, KARARLAR, POLITIKALAR, altin  # noqa: E402
from duello.veri_uretici import cevap_json, uret  # noqa: E402

hatalar: list[str] = []


def kontrol(kosul: bool, mesaj: str) -> None:
    if not kosul:
        hatalar.append(mesaj)


# 1) Politika belgeleri kural motoruyla aynı sayıları söylüyor mu?
for surum, p in POLITIKALAR.items():
    metin = politika_metni(surum)
    parcalar = maddelere_bol(metin)
    kontrol([x.madde for x in parcalar] == [f"M{i}" for i in range(1, 15)], f"{surum}: maddeler M1..M14 değil")
    for beklenen in (f"{p.cayma_gun} gündür", f"cayma süresi {p.premium_cayma_gun} gündür",
                     f"%{p.acilmis_oran}", f"%{100 - p.acilmis_oran} yeniden stoklama",
                     f"{p.yuksek_tutar:,}".replace(",", ".") + " TL", f"{p.kusur_gun} gün içinde"):
        kontrol(beklenen in metin, f"{surum}: politikada '{beklenen}' bulunamadı")

# 2) Test seti
test = test_seti()
kontrol(len(test) == 50, f"test seti 50 değil: {len(test)}")
kontrol(len({o["id"] for o in test}) == len(test), "test id'leri tekrar ediyor")
for o in test:
    s, f = o["siparis"], o["olgular"]
    kontrol(s["kategori"] in KATEGORILER, f"{o['id']}: kategori {s['kategori']}")
    kontrol(f["talep"] in ("iade", "degisim"), f"{o['id']}: talep {f['talep']}")
    kontrol(isinstance(s["fiyat"], int) and isinstance(s["gun"], int), f"{o['id']}: fiyat/gün tam sayı değil")
    kontrol('"' not in o["mesaj"], f"{o['id']}: mesajda çift tırnak var")
degisen = [o["id"] for o in test if altin(o, "v1").ozet() != altin(o, "v2").ozet()]
kontrol(len(degisen) >= 10, f"politika değişince cevabı değişen soru az: {len(degisen)}")

# 3) Kural motorunun her cevabı şemaya uyuyor mu?
for o in test:
    for surum, p in POLITIKALAR.items():
        k = altin(o, surum)
        cevap = json.loads(cevap_json(k, {**o["siparis"], **o["olgular"]}, p))
        kontrol(not list(_sema().iter_errors(cevap)), f"{o['id']}/{surum}: altın cevap şemaya uymuyor")
        kontrol(k.karar in KARARLAR, f"{o['id']}: karar {k.karar}")
        kontrol(puanla(json.dumps(cevap, ensure_ascii=False), o, surum)["dogru"], f"{o['id']}/{surum}: puanlayıcı altını tanımıyor")

# 4) Ayrıştırıcı
kontrol(ayristir('```json\n{"a": 1}\n```')[0] == {"a": 1}, "kod çiti temizlenmiyor")
kontrol(ayristir('<think>\nx\n</think>\n{"a": 1}')[0] == {"a": 1}, "<think> bloğu temizlenmiyor")
kontrol(ayristir('İşte cevap: {"a": 1}')[0] is None, "JSON dışı metin kabul ediliyor")
kontrol(ayristir("[1, 2]")[0] is None, "liste nesne sayılıyor")

# 4b) Sabit maddeler: aramanın bulmadığı sabit madde sona eklenir, bulduysa tekrar eklenmez.
def _sahte_gomme(metinler):
    import re
    import numpy as np
    # Metin "## M5 ..." ya da "M5" ile başlıyorsa 5. boyutta tek-sıcak vektör; sorgu "M1" ise M1 en yakındır.
    v = np.zeros((len(metinler), 15), dtype="float32")
    for i, t in enumerate(metinler):
        m = re.match(r"(?:## )?M(\d+)\b", t)
        v[i, int(m.group(1)) if m else 0] = 1.0
    return v


_g = Getirici(politika_metni("v1"), _sahte_gomme, k=1, sabit=["M12"])
kontrol([p.madde for p in _g.getir("M1")] == ["M1", "M12"], "sabit madde eklenmiyor")
kontrol([p.madde for p in _g.getir("M12")] == ["M12"], "sabit madde iki kez ekleniyor")
kontrol([p.madde for p in _g.ara("M1")] == ["M1"], "ara() sabit maddeyi de döndürüyor")
try:
    Getirici(politika_metni("v1"), _sahte_gomme, sabit=["M99"])
    kontrol(False, "olmayan sabit madde kabul ediliyor")
except ValueError:
    pass

# 5) Eğitim verisi: test setinden sızıntı var mı?
def ngram(s: str, n: int = 5) -> set[str]:
    s = " ".join(s.lower().split())
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))}


egitim_yolu = VERI_KLASORU / "egitim.jsonl"
egitim = jsonl_oku(egitim_yolu) if egitim_yolu.exists() else uret(400, 42, "v1", {o["mesaj"] for o in test})
test_ng = [(o["id"], ngram(o["mesaj"])) for o in test]
en_yakin = (0.0, "", "")
for e in egitim:
    eng = ngram(e["mesaj"])
    for tid, tng in test_ng:
        j = len(eng & tng) / len(eng | tng)
        if j > en_yakin[0]:
            en_yakin = (j, e["id"], tid)
kontrol(not ({e["mesaj"] for e in egitim} & {o["mesaj"] for o in test}), "eğitimde test mesajı birebir var")
kontrol(en_yakin[0] < 0.5, f"eğitim ile test çok benzer: {en_yakin}")
for e in egitim:
    k = altin(e, "v1")
    kontrol(json.loads(e["cevap"])["karar"] == k.karar, f"{e['id']}: eğitim etiketi kural motoruyla uyuşmuyor")

print(f"Politika v1→v2 değişince cevabı değişen test soruları ({len(degisen)}): {', '.join(degisen)}")
print(f"Eğitim örneği: {len(egitim)} · test mesajına en çok benzeyen: {en_yakin[1]} ~ {en_yakin[2]} "
      f"(5-gram Jaccard {en_yakin[0]:.2f})")
if hatalar:
    print("\nHATALAR:")
    for h in hatalar:
        print(" -", h)
    sys.exit(1)
print("Tüm kontroller geçti.")
