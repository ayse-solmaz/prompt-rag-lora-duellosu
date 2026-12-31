| Model | Yöntem | Politika | Geçerli JSON | Şemaya uygun | Doğruluk | Karar | Geri ödeme | Kargo | Madde isabeti | Getirme isabeti | Değişen sorular: güncel | Değişen sorular: eski kural | Gecikme p50 (sn) | Gecikme p95 (sn) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3.5-2B | Yalnız prompt | v1 | %98 | %98 | %20 | %36 | %58 | %34 | %42 | – | – | – | 4.02 | 5.05 |
| Qwen3.5-2B | RAG | v1 | %96 | %96 | %14 | %32 | %56 | %38 | %36 | %76 | – | – | 3.99 | 5.01 |
| Qwen3.5-2B | LoRA | v1 | %100 | %100 | %38 | %62 | %58 | %50 | %44 | – | – | – | 2.66 | 3.08 |
| Qwen3.5-2B | RAG + LoRA | v1 | %100 | %100 | %44 | %62 | %68 | %52 | %52 | %76 | – | – | 2.80 | 3.32 |
| Qwen3.5-2B | Yalnız prompt | v2 | %98 | %98 | %16 | %36 | %60 | %38 | %38 | – | %7 | %14 | 3.93 | 4.99 |
| Qwen3.5-2B | RAG | v2 | %96 | %94 | %12 | %32 | %54 | %42 | %36 | %80 | %7 | %0 | 3.99 | 5.16 |
| Qwen3.5-2B | LoRA | v2 | %100 | %100 | %42 | %68 | %54 | %56 | %52 | – | %29 | %14 | 2.70 | 3.08 |
| Qwen3.5-2B | RAG + LoRA | v2 | %100 | %100 | %34 | %68 | %64 | %46 | %46 | %80 | %21 | %14 | 2.82 | 2.99 |

## Politika değişince cevabı değişen sorular

güncel = v2 kuralını uyguladı · ESKİ = v1 kuralını tekrarladı · yanlış = ikisi de değil

| Soru | v2'de doğru cevap | Yalnız prompt | RAG | LoRA | RAG + LoRA |
|---|---|---|---|---|---|
| T03 | iade_onay, %90, musteri | yanlış | yanlış | **ESKİ** | yanlış |
| T06 | iade_onay, %100, musteri | yanlış | yanlış | güncel | güncel |
| T07 | iade_onay, %90, musteri | **ESKİ** | yanlış | yanlış | yanlış |
| T09 | temsilciye_aktar, %0, uygulanmaz | yanlış | yanlış | **ESKİ** | **ESKİ** |
| T22 | iade_onay, %100, magaza | güncel | güncel | yanlış | güncel |
| T23 | iade_onay, %90, magaza | yanlış | yanlış | yanlış | yanlış |
| T26 | iade_onay, %100, musteri | **ESKİ** | yanlış | yanlış | yanlış |
| T35 | temsilciye_aktar, %0, uygulanmaz | yanlış | yanlış | yanlış | yanlış |
| T36 | temsilciye_aktar, %0, uygulanmaz | yanlış | yanlış | yanlış | **ESKİ** |
| T38 | degisim_onay, %0, musteri | yanlış | yanlış | güncel | yanlış |
| T45 | iade_onay, %90, magaza | yanlış | yanlış | yanlış | güncel |
| T46 | degisim_onay, %0, musteri | yanlış | yanlış | güncel | yanlış |
| T47 | iade_onay, %100, musteri | yanlış | yanlış | güncel | yanlış |
| T48 | iade_onay, %90, musteri | yanlış | yanlış | yanlış | yanlış |
