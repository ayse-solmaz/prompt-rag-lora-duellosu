<!-- Colab ikinci koşu (27 Aralık 2026): RAG istemine M12 her zaman ekli. İlk iki bölüm sonuclar/tablo.md ile birebir aynıdır; son bölüm sonuclar/*.jsonl dosyalarından hesaplandı. -->

| Model | Yöntem | Politika | Geçerli JSON | Şemaya uygun | Doğruluk | Karar | Geri ödeme | Kargo | Madde isabeti | Getirme isabeti | Değişen sorular: güncel | Değişen sorular: eski kural | Gecikme p50 (sn) | Gecikme p95 (sn) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3.5-2B | Yalnız prompt | v1 | %98 | %98 | %20 | %36 | %58 | %34 | %42 | – | – | – | 4.08 | 5.21 |
| Qwen3.5-2B | RAG | v1 | %98 | %98 | %16 | %32 | %56 | %42 | %34 | %76 | – | – | 3.98 | 4.89 |
| Qwen3.5-2B | LoRA | v1 | %100 | %100 | %38 | %62 | %58 | %50 | %46 | – | – | – | 2.63 | 3.00 |
| Qwen3.5-2B | RAG + LoRA | v1 | %100 | %100 | %38 | %56 | %62 | %46 | %46 | %76 | – | – | 2.78 | 3.06 |
| Qwen3.5-2B | Yalnız prompt | v2 | %98 | %98 | %16 | %36 | %60 | %38 | %38 | – | %7 | %14 | 3.89 | 4.86 |
| Qwen3.5-2B | RAG | v2 | %96 | %96 | %10 | %32 | %56 | %34 | %38 | %80 | %7 | %14 | 3.98 | 4.65 |
| Qwen3.5-2B | LoRA | v2 | %100 | %100 | %42 | %68 | %54 | %56 | %54 | – | %29 | %14 | 2.66 | 3.02 |
| Qwen3.5-2B | RAG + LoRA | v2 | %100 | %100 | %34 | %66 | %64 | %42 | %46 | %80 | %29 | %0 | 2.74 | 2.99 |

## Politika değişince cevabı değişen sorular

güncel = v2 kuralını uyguladı · ESKİ = v1 kuralını tekrarladı · yanlış = ikisi de değil

| Soru | v2'de doğru cevap | Yalnız prompt | RAG | LoRA | RAG + LoRA |
|---|---|---|---|---|---|
| T03 | iade_onay, %90, musteri | yanlış | yanlış | **ESKİ** | yanlış |
| T06 | iade_onay, %100, musteri | yanlış | yanlış | güncel | yanlış |
| T07 | iade_onay, %90, musteri | **ESKİ** | **ESKİ** | yanlış | yanlış |
| T09 | temsilciye_aktar, %0, uygulanmaz | yanlış | yanlış | **ESKİ** | güncel |
| T22 | iade_onay, %100, magaza | güncel | güncel | yanlış | yanlış |
| T23 | iade_onay, %90, magaza | yanlış | yanlış | yanlış | yanlış |
| T26 | iade_onay, %100, musteri | **ESKİ** | yanlış | yanlış | yanlış |
| T35 | temsilciye_aktar, %0, uygulanmaz | yanlış | yanlış | yanlış | güncel |
| T36 | temsilciye_aktar, %0, uygulanmaz | yanlış | **ESKİ** | yanlış | güncel |
| T38 | degisim_onay, %0, musteri | yanlış | yanlış | güncel | yanlış |
| T45 | iade_onay, %90, magaza | yanlış | yanlış | yanlış | güncel |
| T46 | degisim_onay, %0, musteri | yanlış | yanlış | güncel | yanlış |
| T47 | iade_onay, %100, musteri | yanlış | yanlış | güncel | yanlış |
| T48 | iade_onay, %90, musteri | yanlış | yanlış | yanlış | yanlış |

## Temsilciye aktarma (M12) ayrıntısı

| Yöntem | Politika | Doğru aktarılan | Yanlış alarm (aktarılmaması gerekirken) |
|---|---|---|---|
| RAG | v1 | 0/4 | 1 (T21) |
| RAG | v2 | 0/7 | 0 |
| RAG + LoRA | v1 | 2/4 | 3 (T09, T22, T35) |
| RAG + LoRA | v2 | 5/7 | 5 (T10, T21, T22, T38, T42) |
