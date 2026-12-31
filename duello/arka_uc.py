"""Model arka uçları. Hepsi aynı arayüzü sunar:

    uret(mesajlar) -> Uretim(metin, sure_sn, cikti_token)

Süre, isteğin gönderilmesinden cevabın tamamının gelmesine kadar geçen
duvar saati süresidir (tek istek, akış yok). Örnekleme kapalıdır (greedy).
"""
from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class Uretim:
    metin: str
    sure_sn: float
    cikti_token: int | None = None


class OllamaArkaUc:
    """Yerelde çalışan Ollama sunucusu (varsayılan 127.0.0.1:11434)."""

    def __init__(self, model: str, adres: str = "http://127.0.0.1:11434", max_token: int = 400,
                 zaman_asimi: float = 300, baglam: int = 4096):
        # baglam: 4096 politikanın tamamına (~1.500 token) ve cevaba yeter.
        # 8192 seçmek bu makinede her isteği ~5 kat yavaşlattı.
        if not adres.startswith(("http://", "https://")):
            raise ValueError("adres http:// veya https:// ile başlamalı")
        self.model = model
        self.adres = adres.rstrip("/")
        self.max_token = max_token
        self.zaman_asimi = zaman_asimi
        self.baglam = baglam
        self._think_destekli = True

    def _istek(self, mesajlar: list[dict]) -> dict:
        import requests

        govde = {
            "model": self.model,
            "messages": mesajlar,
            "stream": False,
            "options": {"temperature": 0, "seed": 0, "num_predict": self.max_token, "num_ctx": self.baglam},
        }
        if self._think_destekli:
            govde["think"] = False  # Qwen3.5 gibi modellerde düşünme modunu kapat
        r = requests.post(f"{self.adres}/api/chat", json=govde, timeout=self.zaman_asimi)
        if r.status_code == 400 and "think" in r.text and self._think_destekli:
            self._think_destekli = False  # düşünme modu olmayan model
            return self._istek(mesajlar)
        r.raise_for_status()
        return r.json()

    def uret(self, mesajlar: list[dict], deneme: int = 3) -> Uretim:
        """Takılan isteği yeniden dener; gecikmeye yalnızca başarılı denemenin süresi yazılır."""
        import requests

        for i in range(deneme):
            bas = time.perf_counter()
            try:
                cevap = self._istek(mesajlar)
            except (requests.Timeout, requests.ConnectionError):
                if i == deneme - 1:
                    raise
                print(f"    istek {self.zaman_asimi:.0f} sn içinde dönmedi, yeniden deneniyor ({i + 2}/{deneme})")
                continue
            return Uretim(cevap["message"]["content"], time.perf_counter() - bas, cevap.get("eval_count"))
        raise RuntimeError("ulaşılamaz")

    def isit(self) -> None:
        """Modeli belleğe yükler; ilk isteğin yükleme süresi gecikmeye karışmasın."""
        self._istek([{"role": "user", "content": "merhaba"}])


class HFArkaUc:
    """Colab'da Unsloth / transformers ile yüklenmiş model ve tokenizer."""

    def __init__(self, model, tokenizer, max_token: int = 400):
        self.model = model
        # Görsel-dil modellerinde (Qwen3.5, Gemma 4) tokenizer bir processor'dır.
        self.isleyici = tokenizer
        self.tok = getattr(tokenizer, "tokenizer", tokenizer)
        self.max_token = max_token

    def istem_metni(self, mesajlar: list[dict]) -> str:
        ayar = dict(tokenize=False, add_generation_prompt=True, enable_thinking=False)
        try:
            metin = self.tok.apply_chat_template(mesajlar, **ayar)
        except (ValueError, AttributeError):
            # Sohbet şablonu tokenizer'da değil processor'da: içerik parça listesi ister.
            yapili = [{"role": m["role"], "content": [{"type": "text", "text": m["content"]}]} for m in mesajlar]
            metin = self.isleyici.apply_chat_template(yapili, **ayar)
        return bos_temizle(metin, self.tok)

    def uret(self, mesajlar: list[dict]) -> Uretim:
        import torch

        metin = self.istem_metni(mesajlar)
        girdi = self.tok(metin, return_tensors="pt", add_special_tokens=True).to(self.model.device)
        bas = time.perf_counter()
        with torch.inference_mode():
            cikti = self.model.generate(
                **girdi, max_new_tokens=self.max_token, do_sample=False, use_cache=True,
                pad_token_id=self.tok.pad_token_id or self.tok.eos_token_id,
            )
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        sure = time.perf_counter() - bas
        yeni = cikti[0][girdi["input_ids"].shape[1]:]
        return Uretim(self.tok.decode(yeni, skip_special_tokens=True), sure, int(yeni.shape[0]))

    def isit(self) -> None:
        self.uret([{"role": "user", "content": "merhaba"}])


def bos_temizle(metin: str, tok) -> str:
    """Sohbet şablonu <bos> ekliyorsa ve tokenizer da ekleyecekse ikincisini önle."""
    bos = getattr(tok, "bos_token", None)
    if bos and metin.startswith(bos):
        deneme = tok("a", add_special_tokens=True)["input_ids"]
        if deneme and deneme[0] == tok.bos_token_id:
            return metin[len(bos):]
    return metin
