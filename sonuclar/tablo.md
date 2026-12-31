| Model | Yöntem | Politika | Geçerli JSON | Şemaya uygun | Doğruluk | Karar | Geri ödeme | Kargo | Madde isabeti | Getirme isabeti | Değişen sorular: güncel | Değişen sorular: eski kural | Gecikme p50 (sn) | Gecikme p95 (sn) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3.5:4b | Yalnız prompt | v1 | %100 | %100 | %52 | %68 | %76 | %64 | %74 | – | – | – | 14.56 | 20.26 |
| qwen3.5:4b | RAG | v1 | %100 | %100 | %46 | %68 | %70 | %58 | %56 | %76 | – | – | 16.93 | 39.44 |
| qwen3.5:4b | Yalnız prompt | v2 | %100 | %100 | %54 | %70 | %78 | %66 | %78 | – | %36 | %0 | 27.14 | 46.16 |
| qwen3.5:4b | RAG | v2 | %100 | %100 | %40 | %72 | %70 | %48 | %64 | %80 | %7 | %7 | 13.28 | 18.54 |

## Politika değişince cevabı değişen sorular

güncel = v2 kuralını uyguladı · ESKİ = v1 kuralını tekrarladı · yanlış = ikisi de değil

| Soru | v2'de doğru cevap | Yalnız prompt | RAG |
|---|---|---|---|
| T03 | iade_onay, %90, musteri | yanlış | yanlış |
| T06 | iade_onay, %100, musteri | yanlış | yanlış |
| T07 | iade_onay, %90, musteri | yanlış | yanlış |
| T09 | temsilciye_aktar, %0, uygulanmaz | güncel | yanlış |
| T22 | iade_onay, %100, magaza | güncel | güncel |
| T23 | iade_onay, %90, magaza | yanlış | yanlış |
| T26 | iade_onay, %100, musteri | güncel | yanlış |
| T35 | temsilciye_aktar, %0, uygulanmaz | yanlış | yanlış |
| T36 | temsilciye_aktar, %0, uygulanmaz | güncel | **ESKİ** |
| T38 | degisim_onay, %0, musteri | yanlış | yanlış |
| T45 | iade_onay, %90, magaza | yanlış | yanlış |
| T46 | degisim_onay, %0, musteri | güncel | yanlış |
| T47 | iade_onay, %100, musteri | yanlış | yanlış |
| T48 | iade_onay, %90, musteri | yanlış | yanlış |
