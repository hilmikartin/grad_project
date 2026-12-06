# Boz-gör alıştırmaları

Bu klasördeki her alıştırma, projenin bir parçasını küçük ve kontrol edilebilir bir ortamda gösteriyor. Hepsi aynı kalıpta:

1. Dosyanın başındaki açıklamayı ve **"ÖNCE TAHMİN ET"** sorularını oku.
2. Her soru için tahminini bir kâğıda ya da öğrenme günlüğüne yaz. Bu adımı atlarsan çalıştırınca çıkan her sonuç sana "zaten beklediğim buydu" gibi gelir.
3. Dosyanın üstündeki **PARAMETRELER** bloğunda istenen değeri değiştir ve çalıştır.
4. Sonucu tahmininle karşılaştır. Ancak bundan sonra `CEVAPLAR.md`'deki ilgili soruya bak.

Alıştırmalar `src/` klasöründeki kodu yalnızca **kullanır**, değiştirmez. Parametreleri istediğin kadar değiştirebilirsin, asıl projeye zarar vermez. Bir parametreyi değiştirdikten sonra bir sonraki soruya geçmeden varsayılan değere geri döndürmeyi unutma: sorular varsayılan ayarlardan başlıyor.

Tüm komutlar `sinyal işleme` klasöründen çalıştırılır:

```
python exercises/ex02_ortusme.py
```

Grafikler `results/` klasörüne `exNN_...png` adıyla kaydedilir.

## Sıra

| # | Dosya | Konu | teori.md | Süre |
|---|---|---|---|---|
| 1 | `ex01_fft_harmonikler.py` | FFT, genlik ölçekleme, THD, spektral sızıntı | 1, 3, 4 | saniyeler |
| 2 | `ex02_ortusme.py` | Örtüşme: yüksek frekanslar nereye katlanıyor? | 1.1, 2.1, 2.2 | saniyeler |
| 3 | `ex03_rc_filtre.py` | RC filtrenin harmoniklere etkisi, kanal eşleşmezliği | 2.2–2.4 | saniyeler |
| 4 | `ex04_sifir_gecis.py` | Sıfır geçişi: saf, kesirli ve projenin yöntemi | 5 | saniyeler |
| 5 | `ex05_periyot_ortalama.py` | Senkron kesme, ortalama, gürültü ve ara harmonikler | 6, 7 | saniyeler |
| 6 | `ex06_cihaz_dalga_sekilleri.py` | Beş cihaz modeli: PF, THD, crest, çift harmonikler | 4, 8, 9 | saniyeler |
| 7 | `ex07_acilis.py` | Açılış akımı ve açılış fazına duyarlılık | D-08, D-09 | ~2 s |
| 8 | `ex08_degerlendirme_tuzagi.py` | Rastgele bölme ile cihaz bazlı bölme | 10.3 | ~25 s (N_CIHAZ = 20'de ~2 dk) |
| 9 | `ex09_harmonik_sayisi.py` | Kaç harmonik yeterli? (gerçek PLAID + WHITED verisi) | 4 | ~1.5 dk |

ex01 ile ex07 arasındakiler ham veri istemiyor, sentetik sinyal üretiyor. ex08 sahte bir veri seti üretiyor. ex09, `results/03_oznitelikler.csv` dosyasını okuyor; bu dosya 03 deneyinin önbelleği, silme.

ex01'in kendi soruları yok. Onun için `kavrama ve özümseme.md` Bölüm 3.1'deki tabloyu kullan. Cevapları yine `CEVAPLAR.md`'de.

## Bir alıştırmayı bitirdiğinde

Kendine şu üç soruyu sor:

- Bu alıştırma, projedeki hangi kod satırının **neden** orada olduğunu gösterdi?
- O satır olmasaydı ne bozulurdu? Bunu bir sayıyla söyleyebiliyor muyum?
- Bu sonucu, konuyu bilmeyen birine 1 dakikada anlatabilir miyim?

Üçüne de evet diyebiliyorsan bir sonrakine geç.
