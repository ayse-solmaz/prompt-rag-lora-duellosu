"""notebooks/duello_colab.ipynb dosyasını proje dosyalarından üretir.

Not defteri tek başına çalışır: proje kodunu, politikaları ve test setini
%%writefile hücreleriyle Colab'a yazar. Kodu değiştirdiğinde bunu yeniden çalıştır:
  python notebook_olustur.py
"""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf

KOK = Path(__file__).resolve().parent
GOMULECEK = [
    "duello/__init__.py", "duello/kurallar.py", "duello/istem.py", "duello/getirici.py",
    "duello/arka_uc.py", "duello/degerlendir.py", "duello/tablo.py", "duello/veri_uretici.py",
    "egitim_verisi_uret.py", "testler/kontrol.py",
    "politika/politika_v1.md", "politika/politika_v2.md", "sema/iade_karari.schema.json", "veri/test.jsonl",
]

GIRIS = """# Prompt, RAG ve LoRA Düellosu

Aynı görev, dört yöntem: müşterinin iade mesajını kurgusal Kozalak Market politikasına göre karara bağla ve JSON üret.

| Yöntem | Model | Sistem mesajında ne var |
|---|---|---|
| Yalnız prompt | taban model | talimat + politikanın tamamı |
| RAG | taban model | talimat + en yakın 5 madde (bge-m3 + FAISS) + M12 |
| LoRA | LoRA'lı model | yalnızca talimat, politika ağırlıklarda |
| RAG + LoRA | LoRA'lı model | talimat + en yakın 5 madde + M12 |

M12 (tutar eşiği) RAG istemine her zaman eklenir: müşteri mesajı tutardan söz etmediği için arama bu maddeyi neredeyse hiç bulmuyordu.

Her yöntem 50 test sorusunda iki kez çalışır: **politika v1** (LoRA'nın eğitildiği) ve **politika v2** (süreler uzadı, kesinti %10'a indi, temsilci eşiği 10.000 TL'ye indi). v2'de RAG'e yalnızca yeni belge verilir. LoRA eski kuralı ezberlediyse son tabloda **ESKİ** diye görünür.

**Başlamadan:** Çalışma zamanı → Çalışma zamanı türünü değiştir → **T4 GPU**. Sonra Çalışma zamanı → Tümünü çalıştır.
Toplam süre T4'te yaklaşık 45–70 dakika (model indirme ve Qwen3.5'in ilk derlemesi dahil)."""

KURULUM = """import torch
assert torch.cuda.is_available(), "GPU yok: Çalışma zamanı türünü T4 GPU yapın."
print(torch.cuda.get_device_name(0))
# Sürümler sabit: her çalıştırmada aynı kod kurulsun.
!pip install -q "unsloth==2026.12.16" "sentence-transformers==6.3.0" "faiss-cpu==1.16.1" "jsonschema==4.26.0"
!pip show transformers | head -2   # Qwen3.5 için 5.x olmalı (import etme: unsloth önce yüklenmeli)"""

AYAR = """MODEL_ID = "unsloth/Qwen3.5-2B"   # diğerleri: "unsloth/Qwen3.5-4B", "unsloth/gemma-4-E2B-it"
GOMME_ID = "BAAI/bge-m3"
K = 5            # RAG'de getirilecek madde sayısı
SABIT = ["M12"]  # RAG istemine her zaman eklenen maddeler (tutar eşiği)
MAX_SEQ = 4096
ETIKET = MODEL_ID.split("/")[-1]"""

MODEL_YUKLE = """# unsloth, transformers'tan önce içe aktarılmalı.
from unsloth import FastModel
model, tokenizer = FastModel.from_pretrained(
    model_name=MODEL_ID, max_seq_length=MAX_SEQ,
    load_in_4bit=False, load_in_16bit=True,   # Qwen3.5'te 4-bit (QLoRA) önerilmiyor
    full_finetuning=False,
)
if "gemma" in MODEL_ID.lower():
    from unsloth.chat_templates import get_chat_template
    tokenizer = get_chat_template(tokenizer, chat_template="gemma-4")   # küçük Gemma 4'te düşünmesiz şablon"""

HAZIRLIK = """import json
from IPython.display import Markdown, display
from duello import SONUC_KLASORU, VERI_KLASORU, tablo
from duello.arka_uc import HFArkaUc
from duello.degerlendir import calistir, ozetle
from duello.getirici import Getirici, st_gomme
from duello.istem import jsonl_oku, mesajlar, politika_metni, test_seti

TEST = test_seti()
gom = st_gomme(GOMME_ID, cihaz="cuda")
getiriciler = {s: Getirici(politika_metni(s), gom, k=K, sabit=SABIT) for s in ("v1", "v2")}
print("vektör deposu:", getiriciler["v1"].motor, "| test sorusu:", len(TEST))

def cikarim_kipi(m):
    try:
        FastModel.for_inference(m)
    except Exception as e:
        print("for_inference atlandı:", e)

def kos(arka_uc, yontemler, surumler=("v1", "v2")):
    for s in surumler:
        for y in yontemler:
            kayit = calistir(TEST, y, s, arka_uc.uret, ETIKET, getiriciler[s],
                             SONUC_KLASORU / f"{ETIKET}__{y}__{s}.jsonl", yazdir=None)
            o = ozetle(kayit)
            print(f"{y:9s} {s}  şemaya uygun %{100*o['sema_gecerli']:.0f}  doğruluk %{100*o['dogruluk']:.0f}"
                  f"  p50 {o['gecikme_p50']:.2f} sn")"""

TABAN = """cikarim_kipi(model)
taban = HFArkaUc(model, tokenizer, max_token=400)
taban.isit()
print(taban.uret(mesajlar("prompt", TEST[0], politika_metni("v1"))).metin)   # bir örnek çıktı
kos(taban, ["prompt", "rag"])"""

VERI = """!python egitim_verisi_uret.py --n 400
from datasets import Dataset
metin_tok = getattr(tokenizer, "tokenizer", tokenizer)
if metin_tok.pad_token is None:
    metin_tok.pad_token = metin_tok.eos_token
metin_tok.padding_side = "right"

def tokenle(o):
    # Eğitimde LoRA yönteminin istemi kullanılır: talimat var, politika yok.
    istem = metin_tok(taban.istem_metni(mesajlar("lora", o)), add_special_tokens=True)["input_ids"]
    cevap = metin_tok(o["cevap"] + metin_tok.eos_token, add_special_tokens=False)["input_ids"]
    ids = (istem + cevap)[:MAX_SEQ]
    etiket = ([-100] * len(istem) + cevap)[:MAX_SEQ]   # kayıp yalnızca JSON cevapta hesaplanır
    return {"input_ids": ids, "attention_mask": [1] * len(ids), "labels": etiket}

ds = Dataset.from_list([tokenle(o) for o in jsonl_oku(VERI_KLASORU / "egitim.jsonl")])
print(len(ds), "örnek · en uzun", max(len(x) for x in ds["input_ids"]), "token")
print(metin_tok.decode([t for t in ds[0]["labels"] if t != -100]))"""

EGIT = """import torch
from transformers import DataCollatorForSeq2Seq, Trainer, TrainingArguments

model = FastModel.get_peft_model(
    model,
    finetune_vision_layers=False, finetune_language_layers=True,
    finetune_attention_modules=True, finetune_mlp_modules=True,
    r=16, lora_alpha=16, lora_dropout=0, bias="none",
    use_gradient_checkpointing="unsloth", random_state=3407,
)
try:
    FastModel.for_training(model)
except Exception as e:
    print("for_training atlandı:", e)

# Karma hassasiyet modelin yüklendiği türe uysun (Qwen3.5 T4'te float32 yüklenir).
_dt = model.get_input_embeddings().weight.dtype
bf16, fp16 = _dt == torch.bfloat16, _dt == torch.float16
print('model türü:', _dt, '| bf16:', bf16, '| fp16:', fp16)
trainer = Trainer(
    model=model, train_dataset=ds,
    data_collator=DataCollatorForSeq2Seq(metin_tok, padding=True, label_pad_token_id=-100),
    args=TrainingArguments(
        per_device_train_batch_size=4, gradient_accumulation_steps=4, num_train_epochs=3,
        learning_rate=2e-4, warmup_steps=5, lr_scheduler_type="linear", weight_decay=0.01,
        optim="adamw_8bit", logging_steps=5, seed=3407, output_dir="lora_cikti", report_to="none",
        save_strategy="no", remove_unused_columns=False, fp16=fp16, bf16=bf16,
    ),
)
trainer.train()"""

LORA = """cikarim_kipi(model)
lora = HFArkaUc(model, tokenizer, max_token=400)
lora.isit()
kos(lora, ["lora", "rag_lora"])"""

TABLO = """display(Markdown(tablo.yaz()))"""

KAYDET = """# Adaptörü ve sonuçları indir.
model.save_pretrained("duello_lora"); metin_tok.save_pretrained("duello_lora")
!zip -qr duello_sonuclar.zip sonuclar duello_lora
from google.colab import files
files.download("duello_sonuclar.zip")

# İsteğe bağlı: LoRA'yı Ollama'da yerelde denemek için GGUF'a çevir (birkaç dakika sürer).
# model.save_pretrained_gguf("duello_gguf", tokenizer, quantization_method="q4_k_m")"""


def main() -> None:
    nb = nbf.v4.new_notebook()
    nb.metadata.update({
        "accelerator": "GPU",
        "colab": {"provenance": [], "gpuType": "T4"},
        "kernelspec": {"name": "python3", "display_name": "Python 3"},
        "language_info": {"name": "python"},
    })
    h = [nbf.v4.new_markdown_cell(GIRIS),
         nbf.v4.new_markdown_cell("## 1. Kurulum"), nbf.v4.new_code_cell(KURULUM),
         nbf.v4.new_markdown_cell("## 2. Proje dosyaları\nBu hücreler kodu, politikaları ve test setini diske yazar. "
                                  "Değiştirmeniz gerekmez; kaynakları `notebook_olustur.py` üretir."),
         nbf.v4.new_code_cell("!mkdir -p duello testler politika sema veri sonuclar")]
    for yol in GOMULECEK:
        icerik = (KOK / yol).read_text(encoding="utf-8")
        h.append(nbf.v4.new_code_cell(f"%%writefile {yol}\n{icerik}"))
    h += [
        nbf.v4.new_code_cell("!python testler/kontrol.py"),
        nbf.v4.new_markdown_cell("## 3. Ayarlar ve model"), nbf.v4.new_code_cell(AYAR), nbf.v4.new_code_cell(MODEL_YUKLE),
        nbf.v4.new_markdown_cell("## 4. RAG dizini ve ölçüm yardımcıları"), nbf.v4.new_code_cell(HAZIRLIK),
        nbf.v4.new_markdown_cell("## 5. Yalnız prompt ve RAG (taban model)"), nbf.v4.new_code_cell(TABAN),
        nbf.v4.new_markdown_cell("## 6. LoRA eğitimi (400 örnek, politika v1)"),
        nbf.v4.new_code_cell(VERI), nbf.v4.new_code_cell(EGIT),
        nbf.v4.new_markdown_cell("## 7. LoRA ve RAG + LoRA"), nbf.v4.new_code_cell(LORA),
        nbf.v4.new_markdown_cell("## 8. Sonuç tablosu\n**Değişen sorular: eski kural** sütunu, politika güncellendiği halde "
                                 "v1 cevabını vermeye devam eden yanıtların oranıdır."),
        nbf.v4.new_code_cell(TABLO),
        nbf.v4.new_markdown_cell("## 9. Kaydet"), nbf.v4.new_code_cell(KAYDET),
    ]
    nb.cells = h
    hedef = KOK / "notebooks" / "duello_colab.ipynb"
    hedef.parent.mkdir(exist_ok=True)
    nbf.write(nb, hedef)
    print(f"Yazıldı: {hedef} ({len(h)} hücre)")


if __name__ == "__main__":
    main()
