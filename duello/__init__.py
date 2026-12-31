"""Prompt, RAG ve LoRA düellosu: aynı iade görevini dört yolla çözüp karşılaştırır."""
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
POLITIKA_KLASORU = KOK / "politika"
VERI_KLASORU = KOK / "veri"
SEMA_YOLU = KOK / "sema" / "iade_karari.schema.json"
SONUC_KLASORU = KOK / "sonuclar"

YONTEMLER = ("prompt", "rag", "lora", "rag_lora")
