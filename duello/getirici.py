"""RAG: politikayı maddelere böler, gömer ve soruya en yakın k maddeyi getirir.

Vektör deposu olarak FAISS kullanılır (IndexFlatIP, kosinüs benzerliği).
FAISS kurulu değilse aynı hesabı numpy ile yapar; 14 maddelik bir belgede
iki yol da birebir aynı sonucu verir.

Sabit maddeler: Bazı kurallar sorunun metnine benzemez ama her soruda geçerlidir
(ör. M12 tutar eşiği: müşteri tutardan söz etmez). Bunlar aramadan bağımsız olarak
her zaman istemin sonuna eklenir; arama zaten bulduysa tekrar eklenmez.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np

GommeFn = Callable[[Sequence[str]], np.ndarray]

_MADDE_BASLIGI = re.compile(r"^## (M\d+)\b.*$", re.MULTILINE)


@dataclass(frozen=True)
class Parca:
    madde: str   # "M5"
    metin: str   # "## M5 — Kusurlu ürünler\n..."


def maddelere_bol(politika: str) -> list[Parca]:
    """Her '## Mx' başlığı bir parça. Başlıktan önceki giriş kısmı dizine girmez."""
    eslesmeler = list(_MADDE_BASLIGI.finditer(politika))
    if not eslesmeler:
        raise ValueError("politikada '## M1' biçiminde madde başlığı bulunamadı")
    parcalar = []
    for i, e in enumerate(eslesmeler):
        son = eslesmeler[i + 1].start() if i + 1 < len(eslesmeler) else len(politika)
        parcalar.append(Parca(e.group(1), politika[e.start():son].strip()))
    return parcalar


def _normalize(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype="float32")
    return v / np.clip(np.linalg.norm(v, axis=1, keepdims=True), 1e-12, None)


class Getirici:
    def __init__(self, politika: str, gom: GommeFn, k: int = 4, sabit: Sequence[str] = ()):
        self.parcalar = maddelere_bol(politika)
        self.k = min(k, len(self.parcalar))
        adlar = {p.madde: p for p in self.parcalar}
        bilinmeyen = [m for m in sabit if m not in adlar]
        if bilinmeyen:
            raise ValueError(f"sabit maddeler politikada yok: {bilinmeyen}")
        self.sabit = [adlar[m] for m in dict.fromkeys(sabit)]
        self._gom = gom
        vektorler = _normalize(gom([p.metin for p in self.parcalar]))
        try:
            import faiss  # type: ignore

            self._dizin = faiss.IndexFlatIP(vektorler.shape[1])
            self._dizin.add(vektorler)
            self.motor = "faiss"
        except ImportError:
            self._dizin = None
            self._vektorler = vektorler
            self.motor = "numpy"

    def ara(self, sorgu: str) -> list[Parca]:
        """Yalnızca vektör araması: soruya en yakın k madde."""
        q = _normalize(self._gom([sorgu]))
        if self._dizin is not None:
            _, idx = self._dizin.search(q, self.k)
            sira = idx[0].tolist()
        else:
            skor = (self._vektorler @ q[0])
            sira = np.argsort(-skor)[: self.k].tolist()
        return [self.parcalar[i] for i in sira]

    def sabitle(self, bulunan: list[Parca]) -> list[Parca]:
        """Aramanın sonucuna, içinde olmayan sabit maddeleri ekler."""
        return bulunan + [p for p in self.sabit if p not in bulunan]

    def getir(self, sorgu: str) -> list[Parca]:
        return self.sabitle(self.ara(sorgu))


def ollama_gomme(model: str = "bge-m3", adres: str = "http://127.0.0.1:11434", zaman_asimi: float = 120) -> GommeFn:
    import requests

    def gom(metinler: Sequence[str]) -> np.ndarray:
        r = requests.post(f"{adres}/api/embed", json={"model": model, "input": list(metinler)}, timeout=zaman_asimi)
        r.raise_for_status()
        return np.asarray(r.json()["embeddings"], dtype="float32")

    return gom


def st_gomme(model_kimligi: str = "BAAI/bge-m3", cihaz: str | None = None) -> GommeFn:
    """Colab için sentence-transformers ile gömme."""
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_kimligi, device=cihaz)

    def gom(metinler: Sequence[str]) -> np.ndarray:
        return model.encode(list(metinler), normalize_embeddings=True, convert_to_numpy=True)

    return gom
