# Kavrama ve özümseme

Bu belge kodun ne yaptığını anlatmıyor; o iş `kodlar nasıl çalışıyor.md` ve `teori.md`'de. Burada başka bir soruya cevap var: **Bitirme projesini yürütürken aynı anda bu konuyu gerçekten nasıl öğrenirim?**

> **Güncel (6 Aralık):** Bölüm 3.6'ya rezistif artık (D-10) boz-gör'ü eklendi. Bölüm 3.5'e `train.py` için boz-gör denemeleri ve ölçülmüş cevapları, Bölüm 10'a yeni jüri soruları eklendi.
>
> **Güncel (5 Aralık):** Çalışma sırası artık `todo.md` Bölüm 0'da: önce `iz_surme.ipynb` ile hattı tek kayıtla izle (2 oturum), sonra kalan geliştirme işlerini (A–I) yaparken her birinin teorisini öğren. Bu belgedeki yöntem (tahmin et → çalıştır → karşılaştır → yaz) ve Bölüm 10'daki jüri soruları geçerli.

---

## 1. Durumun dürüst bir fotoğrafı

Elinde çalışan bir kod, düzgün bir teori belgesi ve deney sonuçları var. Literatür taraması ve kodun büyük kısmı Claude ile birlikte yapıldı. Bu kötü bir şey değil, ama bir tuzağı var.

**Tuzak: "anladım" hissi.** Düzgün yazılmış bir açıklamayı okurken her cümle mantıklı gelir ve beyin bunu "öğrendim" diye kaydeder. Oysa okurken mantıklı bulmak ile boş bir kâğıda kendin yazabilmek çok farklı şeyler. Bir yemek tarifini okumak ile o yemeği tarife bakmadan yapabilmek arasındaki fark gibi.

**Hedef:** Projenin her kararını üç seviyede kavramak.

| Seviye | Soru | Örnek |
|---|---|---|
| 1. Ne | Bu kod parçası ne yapıyor? | "Gerilimin eksiden artıya geçtiği anları buluyor." |
| 2. Neden | Neden böyle yapılmış? | "Periyotları aynı yerden kesmek için; yoksa spektral sızıntı olur." |
| 3. Ya başka türlü olsaydı? | Bunu yapmasaydık ya da başka yapsaydık ne olurdu? Sıfırdan yazabilir miyim? | "Akımın sıfır geçişini kullansaydık laptopta akım yarım periyot sıfır kaldığı için geçişler yanlış çıkardı. Bunu denedim, şu sonucu aldım." |

Jüri ve danışman genelde 3. seviyeden soru sorar. Bu belgenin amacı seni 3. seviyeye taşımak.

---

## 2. Ana yöntem: boz, gözle, açıkla

Tersine mühendislik, hazır bir şeyi söküp nasıl çalıştığını anlamaktır. Bir saatçi çırağı saati önce söker, bir dişliyi çıkarınca ne olduğunu görür, sonra yerine takar. Bizim projede bunun karşılığı: **çalışan kodda tek bir şeyi bilerek değiştirmek ve sonucun nasıl değiştiğini görmek.**

Her deneme için şu 5 adımı izle:

1. **Seç:** Tek bir parametre ya da satır seç. Aynı anda iki şey değiştirme, yoksa hangisinin etkisi olduğunu bilemezsin.
2. **Tahmin et (önce, yazarak):** "Bunu değiştirirsem şu olur, çünkü…" Bir cümle yeter. Bu adım en önemlisi: tahmin etmeden çalıştırırsan sonuç ne çıkarsa çıksın "evet, beklediğim buydu" dersin.
3. **Çalıştır ve ölç:** Bir sayıya bak (hata yüzdesi, doğruluk, THD) ya da grafiği aç.
4. **Karşılaştır:** Tahminin tuttu mu? Tutmadıysa en değerli an bu: ya teoride bir şeyi yanlış anlamışsın ya da kodda bilmediğin bir şey var.
5. **Kendi cümlenle yaz:** Öğrenme günlüğüne (Bölüm 6) üç satır not al.

### Güvenli bir oyun alanı kur

Asıl projeyi bozmamak için:

1. `sinyal işleme` klasörünün yanına bir kopya aç, adı `oyun alanı` olsun. `data/` klasörünü **kopyalama** (birkaç GB). Sadece `src/`, `scripts/`, `exercises/` ve boş bir `results/` klasörü yeter.
2. Scriptlere veri yolunu asıl klasörden ver:
   ```
   cd "oyun alanı"
   python scripts/01_onisleme.py "../sinyal işleme/data/6170897.zip"
   ```
3. Daha iyisi: `git` kullan. `sinyal işleme` 6 Aralık'tan beri git'te, kopya açmana bile gerek yok. Bozmaya başlamadan `git switch -c boz-gor` ile ayrı bir dal aç, bozduğun her şeyi `git restore .` ile tek komutla geri al, işin bitince `git switch main` ile asıl hâle dön. Bu, mühendislikte de lazım olacak bir alışkanlık.

**Önbellek uyarısı:** 03 ve 04 scriptleri `results/03_oznitelikler.csv` ve `results/04_cooll_oznitelikler.csv` dosyaları varsa ham veriyi hiç okumuyor. `preprocess.py` ya da `features.py`'de bir şey değiştirdiysen bu iki dosyayı oyun alanında silmen gerekir, yoksa değişikliğinin etkisini göremezsin.

---

## 3. Bölüm bölüm boz-gör alıştırmaları

Sıra önemli: her bölüm bir öncekinin üstüne kuruluyor. Her alıştırmada önce `teori.md`'deki ilgili bölümü oku, sonra dene.

**Hazır alıştırmalar:** `exercises/` klasöründe ex01–ex09 arası dokuz alıştırma var (`exercises/README.md`). Bunlar asıl kodu değiştirmeden, sentetik sinyallerle çalışıyor; her birinin başında tahmin soruları, `exercises/CEVAPLAR.md`'de ölçülmüş cevapları var. **Önce onlarla başla.** Aşağıdaki tablolar, onları bitirdikten sonra asıl kodu oyun alanında bozmak içindir.

### 3.1 FFT ve sızıntı — `exercises/ex01_fft_harmonikler.py` (teori.md Bölüm 1, 3, 4)

Bu dosya en güvenli başlangıç noktası, çünkü gerçek veri gerektirmiyor ve saniyeler içinde çalışıyor.

| Değiştir | Önce tahmin et | Neye bak |
|---|---|---|
| `F_REAL = 49.8` → `49.0` | Hata artar mı azalır mı? Neden? | Konsoldaki "pencere yok" sütunu |
| `F_REAL = 49.8` → `50.0` | Hann penceresi bu durumda yardım eder mi, zarar mı verir? | Hann sütunu ile gerçek değeri karşılaştır |
| `N_CYCLES = 10` → `1` | Frekans çözünürlüğü kaç Hz olur? 3. harmonik kaçıncı kutuya düşer? | İlk satırdaki "frekans çözünürlüğü" çıktısı |
| `HARMONICS`'te 3. harmoniğin fazını `np.pi` yap | THD değişir mi? Dalga şekli? | `ex01_zaman.png` |
| `amp[0] /= 2` satırını sil | Hangi değer yanlış çıkar? Bizim sinyalde fark eder mi? | DC kutusu (sinyalde DC yok, bunu da düşün) |

Son alıştırmanın püf noktası: THD faz değişince **değişmez**, çünkü sadece genliklere bakıyor. Ama dalga şekli tamamen değişir. Bu yüzden `features.py`'de göreli harmonik fazları ayrı öznitelik olarak var. Bunu kendin görmek, okumaktan çok daha kalıcı.

### 3.2 Ön işleme — `src/preprocess.py` (teori.md Bölüm 5, 6, 7)

Bunları `01_onisleme.py` ile test et ve `01_temsilci_periyot.png` ile `01_ozet.csv`'ye bak.

| Değiştir | Tahmin et | Neye bak |
|---|---|---|
| `rising_zero_crossings` içinde `EDGE_CYCLES = 3` → `0` | Hangi periyotlar bozulur? (İpucu: D-03) | Son periyotların harmonikleri |
| `config.N_STEADY_CYCLES = 10` → `1` | Gürültü ne kadar artar? (√10 ≈ 3.2 kat beklenir) | Aynı sınıf içindeki kayıtların THD dağılımı |
| `steady_state_slice` içinde `tol=0.03` → `0.10` | Kararlı blok bulunamayan kayıt sayısı artar mı azalır mı? | Konsoldaki "kararlı durum bulunan kayıt oranı" |
| `process_record`'da `rising_zero_crossings(v, …)` → `rising_zero_crossings(i, …)` | Hangi sınıf en çok bozulur? Neden? | `01_temsilci_periyot.png` |
| `apply_hw_filter=True` → `False` | Hangi harmonikler değişir? Yüzde kaç? (teori.md 2.2'deki tablodan hesapla) | `01_harmonikler.png` |

Dördüncü alıştırma "neden gerilim?" sorusunun cevabını sana kendi gözünle gösterecek.

### 3.3 Öznitelikler — `src/features.py` (teori.md Bölüm 4, 8, 9)

| Değiştir | Tahmin et | Neye bak |
|---|---|---|
| `config.N_HARMONICS = 15` → `7`, sonra `25` | Sınıflandırma başarısı değişir mi? (Bölüm 5'teki "neden 15?" tartışmasını oku) | 03 deneyindeki makro F1 |
| `SCALE_FREE` listesinden faz özniteliklerini çıkar | Hangi senaryo etkilenir? | `03_aktarim_sonuclar.csv` |
| Bir kettle ve bir laptop kaydı için `power_quantities`'i elle hesapla | PF, crest, THD tahminlerini yaz | `01_ozet.csv` |

### 3.4 Deneyler — `scripts/02`, `03`, `04` (teori.md Bölüm 2, 10, D-05…D-09)

| Değiştir | Tahmin et | Neye bak |
|---|---|---|
| 02'yi `--olceksiz` ile çalıştır | Hata artar mı? Neden? (D-06) | `02_ortusme_ozet_olceksiz.csv` |
| 03'te `GroupKFold` yerine karıştırılmış `StratifiedKFold` kullan | S1'in skoru ne kadar yükselir? Bu yükseliş neden yanıltıcı? | S1 makro F1 |
| 04'te `FEATURE_SETS`'e yalnızca `ABSOLUTE` kümesini ekle | Gerilim seviyesine bağlı öznitelikler tek başına ne kadar iş görür? | `04_cooll_siniflandirma.csv` |

03'teki alıştırma projenin en önemli dersini veriyor: **değerlendirme yöntemi yanlışsa model çok iyi görünür ama sahada çalışmaz.** COOLL'da rastgele bölme %99.9, cihaz bazlı bölme %59 doğruluk verdi. Jüride bu farkı açıklayabilmen çok değerli.


### 3.5 Ölçüm aracı — `src/train.py` (teori.md T-01)

Bu bölümde bozduğun şey sinyal değil, **ölçüm aracının kendisi**. Amaç, "0.90" gibi bir sayının nereden geldiğini ve ne kadar güvenilir olduğunu sezmek. Her deneme 10–30 saniye sürer. Veri gerekmez; `results/05_oznitelikler_6sinif.csv` git'te var.

Başlangıç kodu (`sinyal işleme` klasöründe, Python ya da Jupyter'de):

```python
import pandas as pd
from src.train import evaluate, summarize, FEATURE_SETS
df = pd.read_csv("results/05_oznitelikler_6sinif.csv")
r = evaluate(df, FEATURE_SETS["hepsi"], model="RF", split="cihaz", seeds=range(5))
print(summarize(r))
```

| # | Değiştir | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `seeds=[0]`, sonra `[3]`, sonra `[7]` | Üç tek ölçüm birbirinden ne kadar farklı çıkar? | `makro_f1_ort` |
| 2 | `make_model` içinde RF'ten `class_weight="balanced"`'ı sil | Rezistif (124 kayıt) saç kurutmaya (306) daha çok mu kayar? | `f1_rezistif`, `makro_f1_ort` |
| 3 | Her kayıt kendi grubu olsun: `df["group"] = df.dataset + "/" + df.rid.astype(str)` | Cihaz bazlı bölmeye ne olur? | `makro_f1_ort` |
| 4 | `make_splitter`'da `StratifiedGroupKFold(...)` yerine `GroupKFold(n_splits=5)` (karıştırmasız) | Standart sapma artar mı, azalır mı? Neden? | `makro_f1_std` |
| 5 | `n_estimators=300` → `30` | Az ağaçlı orman daha mı kötü, daha mı oynak? | ort ve std |

<details><summary><b>Kontrol</b> (5 seed'le ölçüldü, 6 Aralık)</summary>

1. **0.893, 0.875, 0.911.** Aynı model, aynı veri; yalnızca hangi cihazların teste düştüğü farklı. En iyi ile en kötü arasında 0.036 fark var. Tek seed'le iki yöntemi karşılaştırsaydık bu kadarlık bir "iyileşmeyi" şans eseri görebilirdik. 10 seed'in sebebi bu.
2. **Kötüleşmedi:** 0.886 → 0.895, rezistif F1 0.65 → 0.69. Tahmin büyük ihtimalle "dengeleme kalkınca rezistif düşer" idi, ama tutmadı. Dengesizlik burada orta düzeyde (124'e karşı 306) ve rezistif ile saç kurutmanın karışma sebebi sayı değil, gerçekten birbirlerine benzemeleri. Dengeleme, sınıflar ayrılabilirken kalabalığın küçüğü ezdiği durumlarda işe yarar. Burada iki sınıf zaten ayrılamıyor. Ders: bir ayarın "bilinen faydası" her veride ortaya çıkmaz, ölçmek gerekir. Ayar yine de kalıyor (zararsız ve sınıf sayıları kendi verimizde değişecek).
3. **0.998.** Rastgele bölmeyle aynı. Grubu kaydın kendisi yapınca aynı cihazın diğer kayıtları eğitime düşüyor ve model cihazı ezberliyor. Rastgele bölmenin neden yanıltıcı olduğunun koddaki karşılığı tam olarak bu satır.
4. **Std 0.012'den 0.002'ye düştü** (ortalama 0.900). `GroupKFold` karıştırmadığı için her seed'de aynı cihazlar aynı katta; seed yalnızca ormanın kendi rastgeleliğini değiştiriyor. Yani sonuçtaki oynamanın neredeyse tamamı modelden değil, **hangi cihazların teste düştüğünden** geliyor. Bu, T-01'deki kısıtın sayısal kanıtı: oynamanın kaynağı az sayıda cihaz.
5. **0.888 ± 0.015**, 300 ağaçla neredeyse aynı. Ağaç sayısı darboğaz değil. Darboğaz veri: rezistif sınıfta 16 grup var.

Ek gözlem: 5 seed'in ortalaması 0.886, 10 seed'inki 0.900. Bu fark (0.014) T-01'deki "~0.015'ten küçük fark gerçek sayılmaz" kuralının sınırında. Ortalamanın kendisi de oynuyor.

</details>

### 3.6 Rezistif artık — `features.resistive_residual` (teori.md D-10)

Bu bölüm 5. durağın (zor çifti ayırmak) boz-gör'ü. Başlangıç kodu:

```python
import numpy as np
from src import features as ft, train as T
df, V, I = T.load_table(with_cycles=True)          # tablo + temsilci periyotlar
k = np.where((df.label == "rezistif") & (df.dataset == "WHITED"))[0][0]   # bir kettle
print(ft.resistive_residual(V[k], I[k]))
```

| # | Değiştir / dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | Kettle için `artik_rho` ile `artik_rho_lin`'i karşılaştır | Saf dirençte ikisi de ~0 mı çıkar? | iki sayı ve `artik_faz` |
| 2 | ĝ'yi elle hesapla: `v = V[k]-V[k].mean(); i = I[k]-I[k].mean(); (v@i)/(v@v)` ve `np.linalg.lstsq(v[:,None], i)` | Aynı mı çıkar? 1/ĝ neyi verir? | iki sayı |
| 3 | Aynı fonksiyonu bir laptop kaydına uygula | Artık büyük mü küçük mü? Neden? | `artik_rho_lin` |
| 4 | `train.evaluate(..., fine=True)` ile saç kurutmanın düşük kademesini ayrı öğret | Makro F1 ne kadar artar? | `makro_f1_ort` |
| 5 | Kettle akımını FFT ile 4.2° geciktir: `X = np.fft.rfft(I[k]); h = np.arange(len(X)); np.fft.irfft(X*np.exp(-1j*np.deg2rad(4.2)*h), n=256)` | Faz hatası düzeltilince iki artık da sıfıra iner mi? | iki artık |

<details><summary><b>Kontrol</b> (6 Aralık'ta ölçüldü)</summary>

1. **`artik_rho` = 0.0745, `artik_rho_lin` = 0.0109, `artik_faz` = −4.2°.** Saf direnç modelinin artığı sıfır değil, %7.5. Bu neredeyse tamamen ölçüm zincirinin 4.2°'lik faz hatası: sin 4.2° = 0.073. Faz düzeltmeli model bu hatayı yutuyor ve geriye ~%1'lik bir taban kalıyor. Ders: "saf direnç" bile, ölçüm zinciri kusurlu olduğunda saf görünmüyor.
2. **İkisi de 0.03322.** Tek parametreli en küçük kareler gerçekten Σvi/Σv². 1/ĝ = **30.1 Ω**: kettle'ın sıcak direnci. 230 V'ta 230²/30.1 ≈ 1760 W, yani etiketteki 1800 W'a yakın. Bir öznitelikten fiziksel bir sayıya ulaşmak, formülün doğru anlaşıldığının iyi bir testi.
3. **`artik_rho_lin` ≈ 0.81.** Laptop akımının %80'i gerilimle açıklanamıyor: kondansatörlü giriş akımı yalnızca gerilimin tepesinde çekiyor (Bölüm 0.5'teki "kapı" benzetmesi). Artık, THD'ye benzer bir şey ölçüyor ama gerilimin kendi bozulmasını dışarıda bırakarak.
4. **Fark yok:** 0.900 → 0.898. Düşük kademe kayıtları zaten %100 doğru tanınıyordu; hata yüksek kademe ile kettle arasında. Tahmin muhtemelen "biraz artar" idi. Ders: bir iyileştirmeyi denemeden önce hatanın nerede olduğuna bak (karışıklık matrisi).
5. **Hayır.** `artik_rho` 0.0168'e iniyor ama sıfıra inmiyor, `artik_rho_lin` ise 0.0109'dan 0.0168'e **çıkıyor**. Sabit bir zaman gecikmesi her harmoniği h × 4.2° kaydırır. Ölçüm hatası ise harmoniklerde böyle davranmıyor. Kalibrasyonda (iş H) tek bir gecikme yerine harmonik başına faz düzeltmesi gerekmesinin sebebi bu. Bu denemenin cevabı teori.md'de değil, burada bulundu; kendi deneyin gibi düşün.

</details>

### 3.7 "Tanımadım" kapısı — `src/openset.py` (teori.md D-11)

Bu bölüm 6. durağın boz-gör'ü. Başlangıç kodu (tek bir cihaz bazlı kat; ~1 dakika):

```python
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.ensemble import RandomForestClassifier
from src import train as T
from src.openset import GaussianGate, decide, OpenSetClassifier

cols = list(T.FEATURE_SETS["hepsi"])
LOG = ["thd", "crest", "irms", "acilis_tepe", "oturma_s"] + [f"h{k}" for k in range(2, 16)]
log_idx = [cols.index(c) for c in LOG if c in cols]
df = T.load_table(); pool = pd.read_csv("results/08_bilinmeyen_havuz.csv")
classes = sorted(df.label.unique())
X, yn, g = df[cols].values, df.label.values, df.group.values
y = np.array([classes.index(c) for c in yn]); Xp = pool[cols].values
tr, te = next(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(X, y, g))
gate = GaussianGate(log_idx).fit(X[tr], y[tr])
rf = RandomForestClassifier(300, class_weight="balanced", random_state=0).fit(X[tr], y[tr])
```

| # | Değiştir / dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | Bir test laptop'u, bir buzdolabı (havuzdan, `orig_label` "Fridge") ve bir monitör için `gate.distances(x[None])` ve `rf.predict_proba(x[None])` | Hangisi en uzak çıkar? Monitör "yabancı" görünür mü? | en küçük d², log d², RF'nin olasılığı |
| 2 | `GaussianGate([])` ile log dönüşümünü kapat; mesafe skorunun AUROC'unu karşılaştır | Log dönüşümü işe yarıyor mu? | AUROC |
| 3 | `openset.py`'de `LedoitWolf` yerine `sklearn.covariance.EmpiricalCovariance` kullan | Büzme olmadan ne olur? | AUROC ve bilinen test kayıtlarının medyan d²'si |
| 4 | Olasılık skorunun AUROC'u; havuzdaki buzdolaplarına RF ne diyor? | Buzdolabına "emin olmadığını" söyler mi? | ortalama max p, en çok sanılan sınıf |
| 5 | Olasılığı 0.5–0.67 arasında kalan bir kettle/saç kurutma kaydına `decide(..., heater_p=0.67)` ve `heater_p=0.5` | Çıktı nasıl değişir? | metin |
| 6 | `OpenSetClassifier(classes, log_idx, max_loss=m).fit(X[tr], yn[tr], g[tr])`, m = 0, 0.05, 0.10 | Kayıp hakkını ikiye katlayınca yakalama ikiye katlanır mı? | eşik, bilinende "tanımadım" ve doğru oranı, yabancıda "tanımadım" |

<details><summary><b>Kontrol</b> (6 Aralık'ta ölçüldü, seed 0, ilk kat)</summary>

1. **Laptop: en yakın laptop, d² = 11.0 (log 2.4), RF %100 laptop. Buzdolabı: en yakın vantilatör, d² = 67 (log 4.2), RF %39 vantilatör. Monitör: en yakın laptop, d² = 27 (log 3.3), RF %97 laptop.** 31 boyutta bulutun tipik bir üyesinin d²'si ~31 civarında olur; laptop bulutun merkezine yakın. Buzdolabı uzak ve RF kararsız: iki skor da alarm veriyor. Monitör ise **içeride** ve RF neredeyse emin. Elektriksel olarak monitör bir laptop adaptörü; bunu bu özniteliklerle hiçbir eşik yakalayamaz. D-11'in ana bulgusu bu tek satırda.
2. **0.781 → 0.725.** Log dönüşümü mesafe skorunu belirgin iyileştiriyor. Sebep: harmonik oranları ve açılış tepesi gibi öznitelikler çok sağa çarpık; birkaç uç kayıt kovaryansı şişiriyor ve bulut "yayılmış" görünüyor. Log, bulutu Gauss'a yaklaştırıyor.
3. **AUROC 0.781 → 0.829 (yükseldi!), ama bilinen test kayıtlarının medyan d²'si 21 → 206.** Büzme olmadan bulutlar eğitim kayıtlarına **fazla sıkı** oturuyor (aşırı öğrenme). Hiç görülmemiş bilinen cihazlar bile bulutun çok dışında kalıyor. AUROC sıralamaya baktığı için bu ölçek kaymasını görmüyor; bu katta yabancılar daha da dışarıda kaldığı için sıralama iyileşmiş. Tek bir katın sonucu, tek başına karar vermeye yetmez. **Açık soru:** 10 seed'de büzmesiz kapının çalışma noktası nasıl? (todo'ya eklendi.) Ders: AUROC sıralamayı ölçer, skorun anlamını değil.
4. **AUROC 0.668. Buzdolaplarında ortalama max p 0.50, ama 48 kaydın 26'sına vantilatör, 18'ine saç kurutma diyor.** RF kararsız ama yine de bir isim veriyor. Olasılık eşiği bu kararsızlığı yakalar; kararsız olmayan yabancıları (monitör gibi) yakalayamaz.
5. **`heater_p=0.67`: "rezistif ısıtıcı (muhtemelen sac_kurutma, %56)". `heater_p=0.5`: "sac_kurutma".** Aynı tahmin, çekingen söylenmiş hali. Bu iki kayıt zaten doğruydu; bedel bu: doğruların bir kısmı da çekingen söyleniyor.
6. **max_loss = 0: eşik 4.62, bilinende "tanımadım" %0, yabancıda %7. 0.05: eşik 2.83, bilinende %2.8, doğru 0.869 (değişmedi!), yabancıda %27. 0.10: eşik 1.60, bilinende %19, doğru 0.770, yabancıda %48.** İlk 5 puanlık hak "bedava" çıktı: reddedilen bilinen kayıtlar zaten yanlış tahmin edilenlerdi, doğruluk hiç düşmedi. İkinci 5 puan pahalı: bilinen cihazların beşte birine "tanımadım" demeye başlıyor. Takas eğrisi (`08_esik_egrisi.png`) tam bu: solda düz, sonra hızla düşüyor.

</details>

### 3.8 Olay tespiti — `src/events.py` (teori.md D-12)

Bu bölüm 7. durağın boz-gör'ü. Başlangıç kodu (önbellek varsa birkaç saniye):

```python
import importlib.util, numpy as np
from src import events as E
spec = importlib.util.spec_from_file_location("m9", "scripts/09_olay_tespiti.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
df, series = m.build_cache()
truth = [E.oracle_events(s.astype(float)) for s in series]
k = int(df[(df.dataset == "WHITED") & (df.label == "Kettle")].index[0])
x = E.to_log(series[k].astype(float))
print(np.round(series[k][:8], 3), truth[k])
print([(e.kind, e.onset, e.alarm, e.settled) for e in E.ThresholdDetector(h=0.8).run(x)])
```

| # | Değiştir / dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | Yukarıdaki kettle | Olay hangi periyotta, kaç periyot gecikmeyle, kaç periyotta oturur? | `onset`, `alarm`, `settled` |
| 2 | Aynı kettle'da `CusumDetector(nu=0.1, h=0.5)` ile her periyottan sonra `d.gp`'yi yazdır (ilk 12 periyot) | Kumbara yavaş mı dolar, bir anda mı? | g⁺ dizisi |
| 3 | `m.evaluate(E.ThresholdDetector(h=0.8, merge=0), df, series, truth)` ve `m.summarize` | Birleştirme kuralı kapanınca ne değişir? | `yanlis_alarm_saat` |
| 4 | h = 0.3 ve h = 2 ile aynı ölçüm | Eşik 7 kat değişince yakalama ne kadar değişir? | `yakalama_acma`, `yanlis_alarm_saat` |
| 5 | Bir PLAID laptop ve bir PLAID ısıtıcı kaydının son 50 periyodunda RMS'in std'si ve log RMS'in std'si | Hangisi daha "gürültülü"? Log neyi değiştirir? | iki std |

<details><summary><b>Kontrol</b> (6 Aralık'ta ölçüldü)</summary>

1. **RMS: 0.138, 0.138, 0.138, 0.137, 0.926, 7.38 … Doğru cevap: periyot 4. Dedektör: açma, başlangıç 5, alarm 5, oturma 9.** 4. periyot yarım bir periyot (kettle periyodun ortasında açılmış, RMS 0.93). Dedektör o periyodu kaçırıyor, çünkü ilk 5 periyodu tabanı kurmak için kullanıyor ve 4. periyot da o 5'in içinde. Kaydın en başındaki bir kısıt; canlı akışta cihaz takılmadan önce saatlerce taban var. Oturma 4 periyot (80 ms): kettle neredeyse anında oturuyor. Bir de dikkat: bu WHITED kettle'ı "kapalıyken" 0.14 A gösteriyor. Bu bir ölçüm ofseti, kendi donanımımızda kalibrasyonla sıfırlanacak.
2. **0, 0, 0, 0, 0, 3.44, 3.44, 3.44, 3.44, 0, 0, 0.** Kumbara bir anda 3.44'e dolup eşiği (0.5) 7 kat aşıyor; "biriktirme"ye hiç gerek kalmıyor. Sonraki 3 periyot oturma beklendiği için kumbara donuk, oturunca sıfırlanıyor. D-12'nin ana sonucu bu tek satırda: olaylarımız CUSUM'un üstün olduğu "küçük kayma" türünden değil.
3. **Yanlış alarm saatte 50 → 105.** Birleştirme kuralı olmadan iki kademeli açılışlar (mikrodalgada önce lamba sonra magnetron, ısıtıcıda önce fan sonra rezistans) iki ayrı olay sayılıyor. Yakalama hemen hiç değişmiyor (0.963 → 0.966). Dersi: istatistiksel test kadar karar mantığı da önemli.
4. **h = 0.3: yakalama 0.965, yanlış alarm 90 / saat. h = 2: yakalama 0.917, yanlış alarm 34 / saat.** Eşik 7 kat değişince yakalama yalnızca 5 puan değişiyor: olaylar eşiğin çok üstünde. h = 2 (7.4 kat değişim) en küçük yükleri ve kademe değişimlerini kaçırmaya başlıyor.
5. **Laptop: RMS medyanı 0.189 A, std 0.006 A; log std 0.029. Isıtıcı: 11.98 A, std 0.023 A; log std 0.002.** Amper cinsinden ısıtıcının oynaması 4 kat büyük, ama oran olarak laptop 15 kat daha oynak. Log, oranı ölçüyor: bir eşik iki cihazda da aynı anlamı taşıyor ("2.2 kat değişim"). Laptopun %3'lük oynaması CUSUM'da birikip "değişim" alarmı üretiyor; tek periyot eşiğinde hiç birikmiyor.

</details>

### 3.9 Kartın benzetimi — `src/hardware.py` (teori.md D-13)

Bu bölüm 8. durağın ilk işinin (C) boz-gör'ü. Başlangıç kodu (saniyeler):

```python
import numpy as np
from src.hardware import Board
from src import features as ft
b = Board()
t = np.arange(256 * 10) / 12800
def olc(I_rms, b=b):
    i = I_rms * np.sqrt(2) * np.sin(2 * np.pi * 50 * t); v = 325 * np.sin(2 * np.pi * 50 * t)
    im, g = b.measure_current(i, 256); vm = b.measure_voltage(v)
    return ft.feature_vector(vm.reshape(10, 256).mean(0), im.reshape(10, 256).mean(0)), g
```

| # | Değiştir / dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `b.lsb`, `b.amps_per_lsb`, `b.full_scale_peak(1)`, `b.full_scale_peak(8)` | Kâğıtta hesapla: 3.3/4096, sonra 2 tur × 50 mV/A ile böl | dört sayı |
| 2 | `z, _ = b.measure_current(np.zeros(256*50), 256)`; `np.std(z)` ve 10 periyot ortalamasının std'si | Ortalama gürültüyü kaç kat azaltır? | iki std (mA) |
| 3 | `olc(0.02)` ve `olc(8)`: kullanılan kanal ve THD | Saf sinüsün THD'si 0 olmalı; 20 mA'de ne çıkar? | `g`, `thd` |
| 4 | `Board(turns=1)` ile `full_scale_peak(8)` ve `1 / amps_per_lsb[8]` (bir amper kaç basamak) | 1 tur ne kaybettirir? | tepe, basamak sayısı |
| 5 | `results/10_seviye.csv`: 20 ve 200 mA satırlarında makro F1 | THD hatası 0.0005 iken F1 neden 3 puan düşüyor? | `hata_*` sütunları ve D-13 Sezgi 2 |

<details><summary><b>Kontrol</b> (6 Aralık'ta ölçüldü)</summary>

1. **LSB = 0.806 mV. ×1: 8.06 mA/LSB, 16.5 A tepe. ×8: 1.01 mA/LSB, 2.06 A tepe.** 16.5 A tepe, sinüste 11.7 A rms demek: `sistem.md` 4.1'deki "2 turda 2.7 kW" sınırıyla aynı sayı. Kâğıt hesabı ile kodun aynı çıkması, modelin doğru kurulduğunun ilk testi.
2. **Örnek başına 0.66 mA rms, 10 periyot ortalamasından sonra 0.20 mA rms.** Oran 3.3 ≈ √10. Durak 2'deki √N kuralı, burada ölçüm tabanını 3 kat aşağı çekiyor.
3. **20 mA: ×8 kanal, THD 0.003. 8 A: ×1 kanal, THD 0.0001.** Saf sinüste THD'nin 0 yerine 0.003 çıkması, kartın bu akımda koyduğu "sahte harmonik" tabanı. Kettle'ın gerçek THD'si (~0.02) bunun 7 katı, yani hâlâ okunabilir. 8 A'de taban 30 kat daha düşük: ×1'in basamağı 8 kat kaba ama akım 400 kat büyük, sinyalin gürültüye oranı yine çok daha iyi.
4. **1 turda ×8 kanalın taştığı tepe 4.1 A (iki katı), ama bir amper artık ~500 basamak (2 turda ~990).** Laptopun ~1 A'lik akım tepesi ×8'de 2 turda ~990, 1 turda ~500 basamak tutar. 1 tur büyük cihazlarda pay kazandırır, küçüklerde çözünürlük kaybettirir. D-13'e göre 0.3 A'de bu kayıp sınıflandırmada görünmez (≥ 100 mA bandı); 20 mA'lik telefon şarjında görünür.
5. **20 mA: F1 0.870; 200 mA: 0.897. THD hatası 20 mA'de 0.0005, çok küçük.** Bozulan THD değil, küçük harmoniklerin **fazları**: 20 mA'de rezistif yüklerde 7. harmonik fazının hatası 0.04, 200 mA'de 0.003. Genlik ile faz arasındaki fark burada: küçük bir okun boyunu ölçmek kolay, yönünü ölçmek zor.

</details>

### 3.10 Kalibrasyon — `src/calibration.py` (teori.md D-14)

Bu bölüm 8. durağın ikinci işinin (H) boz-gör'ü. Çalıştırmak ~10 dk sürdüğü için Kontrol cevapları `results/11_log.txt` ve `11_kartlar.csv`'den.

| # | Soru / dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | Kalibrasyon gerilimindeki harmonikler (log'un ilk satırı). Kettle hangi harmoniklerde faz ölçümü verir (eşik: temelin %0.3'ü)? | Hangi harmonikler kör kalır? | harmonik listesi |
| 2 | Wattmetrenin V ve I okuması ±%1 hatalı. Kalibrasyondan sonra P hatasının %95 dilimi kaç olur? | ±%1 + ±%1 → ? | `p_%` satırı |
| 3 | Kalibrasyonsuz kartta P hatası neden bu kadar büyük? `11_kartlar.csv`'de hangi kusur sütunu baskın? | ZMPT potu mu, akım trafosu mu? | `v_scale_err`, `sens_err` aralıkları |
| 4 | `correct_phase`'i gerilim yerine akıma uygula (3 kartla) | P, PF ve h7 faz hatası nasıl değişir? | `p_%`, `pf`, `h7_faz_cos` |
| 5 | Kalibrasyonlu kartta h7 faz hatası neden hiç azalmıyor? | Kettle bu hatayı görebilir mi? | D-14 Yorum 2 |

<details><summary><b>Kontrol</b> (6 Aralık'ta ölçüldü)</summary>

1. **Gerilimde 3.: %0.5, 5.: %1.6, 7.: %2.1, 9.: %0.5, 11.: %0.6, 15.: %0.25.** Kettle 1, 3, 5, 7, 9, 11'de ölçüm veriyor. Kör kalanlar bütün çift harmonikler, 13 ve 15. Saç kurutmanın düşük kademesi çift harmoniklerle dolu: kalibrasyonlu P hatasının saç kurutmada en büyük çıkması (%95 dilimi %2.9; diğerlerinde ~%1.5) buradan.
2. **%1.6.** V ve I'nın hataları P = V·I·PF'de toplanıyor: en kötü durumda ±%2, ama ikisi bağımsız ve düzgün dağılımlı olduğu için %95 dilimi biraz altında. Kalibrasyonun kendi hatası ihmal edilebilir; sınır referans cihaz.
3. **ZMPT potu (±%20).** Medyan P hatası %7.6, %95'i %19: tam ZMPT aralığının büyüklüğünde. Akım trafosunun ±%3'ü bunun yanında küçük. Pot ayarlandıktan sonra yapıştırıcıyla sabitlenmeli (recommendations 3b); kalibrasyondan sonra oynarsa bütün güç ölçümü kayar.
4. **P ve PF yine düzeliyor, ama h7 faz hatası medyan 0.044 → 0.079.** Akımı döndürünce ona ZMPT'nin (daha büyük) harmonikler arası faz dağılımını taşıdık. Bu yüzden düzeltme gerilime uygulanıyor.
5. **Çünkü bu, akım trafosunun kendi hatası:** harmonikler arasında farklı faz öncülüğü. Kettle yalnızca iki kanalın farkını gösteriyor; akım zincirinin kendi dağılımını göremiyor. Görmek için akımı bilinen bir dalga şekli (ör. sinyal jeneratörü ile doğrudan akım trafosuna) gerekirdi. Pratik çözüm: modeli kendi kartımızla toplanan veriyle eğitmek.

</details>

### 3.11 Paket formatı — `src/protocol.py`, `src/receiver.py` (teori.md T-02)

Firmware'i yazarken en çok işine yarayacak bölüm. Başlangıç kodu (saniyeler):

```python
import numpy as np
from src import protocol as P, receiver as R
data, sent = R.synthetic_bytes(seconds=2, corrupt=False)   # kartın göndereceği baytlar
p = P.Parser(); pk = p.feed(data); print(len(pk), p.stats)
```

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `len(data) / 2` (2 saniyede kaç bayt/s?) | 1 Mbaud'un yüzde kaçı? (1 bayt = 10 bit) | bayt/s |
| 2 | `data2 = bytearray(data); data2[5000] ^= 1` ile tek bir biti boz, yeniden çöz | Kaç paket kaybolur? | `stats['crc_hatasi']`, `len(pk)` |
| 3 | `P.Parser().feed(data[3:])`: akışın ortasından başla | İlk paket kurtarılabilir mi? | `len(pk)`, `atlanan_bayt` |
| 4 | Bir paketi aradan çıkar: `data[:1036*5] + data[1036*6:]` | Hangi sayaç kaybı görür, kaç örnek? | `kayip_ornek` |

<details><summary><b>Kontrol</b> (6 Aralık'ta ölçüldü)</summary>

1. **2 s'de 103 600 bayt → 51 800 bayt/s.** 1 Mbaud saniyede 100 000 bayt taşır (her bayt 10 bit: başlangıç + 8 veri + bitiş): kullanım ~%52. Kalibrasyon modu (3 kanal) %77.
2. **Tek bir bit bozulunca 1 CRC hatası, 1 paket eksik (100 yerine 99).** Bozuk paket bütünüyle atılıyor; parser bir sonraki sync'ten devam ediyor. Bir sonraki paketin sayacı, kaybın 256 örnek olduğunu söylüyor.
3. **İlk paket kurtarılamaz (99 paket), 1033 bayt atlanıyor.** Sync ortadan başlayınca ilk paketin başı yok; parser bir sonraki `A5 5A`'ya kadar her şeyi atıp oradan hizalanıyor. Seri portu firmware çalışırken açtığında her zaman olan şey bu.
4. **`kayip_ornek` = 256.** Paket sayılarından değil, örnek indeksinden: 5. paket 1280'de bitiyor, sonraki paket 1536'da başlıyor.

</details>

### 3.12 Simülatör — `src/simulator.py` (teori.md T-03)

Başlangıç kodu (her deneme ~10–30 s):

```python
import numpy as np, pandas as pd
from src import simulator as S, events as E, receiver as R
pool = S.ClipPool(seed=1)
def dene(senaryo, jitter=0.002, drop=0.0):
    segs, pk = [], []
    rng = np.random.default_rng(9)
    for _, p in S.packets(S.cycles(S.parse_scenario(senaryo), pool, seed=1, jitter=jitter, segments=segs), S.Board(seed=1)):
        if not (drop and rng.random() < drop):
            pk.append(p)
    b = R.Board(); c = R.Calibration.nominal(b)
    rms = np.full((pk[-1].sample_index + 256) // 256, np.nan)
    for p in pk:
        i, _ = R.to_physical(p, b, c); rms[p.sample_index // 256] = np.sqrt(np.mean((i - i.mean())**2))
    rms = pd.Series(rms).ffill().bfill().to_numpy()
    return S.truth_events(segs), [(e.onset, e.kind) for e in E.ThresholdDetector(h=0.8).run(E.to_log(rms))]
```

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `dene("bos:2,laptop:20,bos:2", jitter=0.05)` ve `jitter=0.2` | Kararlı bölümdeki oynama büyüyünce sahte olay çıkar mı? | bulunan olaylar |
| 2 | `dene("bos:2,rezistif:5,bos:3,laptop:5,bos:2", drop=0.2)` | Paketlerin %20'si kaybolsa olaylar yine bulunur mu? | beklenen ↔ bulunan |
| 3 | `dene("bos:2,laptop:5,rezistif:5,bos:2")`: arada boşluk yok | Laptoptan kettle'a geçiş ne olarak görülür? | olay türü |
| 4 | Simülatörden geçen bir akkor ampul kaydında `process_record`'a açılıştan 3, 10 ve 50 periyot önce başlayan pencere ver | `acilis_tepe` üçünde de aynı mı? | `transient_features` |

<details><summary><b>Kontrol</b> (7 Aralık'ta ölçüldü)</summary>

1. **%5 oynamada hâlâ doğru (açma 100, kapama 1100), %20'de kapama 48 periyot erken (1052).** %20 oynamada RMS bazı periyotlarda çok düşük çıkıyor ve dedektör bunu kapanış sanıyor. Gerçek cihazlar %5'ten çok daha sakin; ama mikrodalga ya da çamaşır makinesi gibi gerçekten dalgalanan yükler (D-12'deki zayıf nokta) tam bu durum.
2. **4 olayın 4'ü bulunuyor, en fazla 1 periyot farkla.** Kayıp periyotlar bir öncekinin değeriyle dolduruluyor. Olaylar 10–1000 kat büyük olduğu için birkaç eksik periyot fark etmiyor.
3. **"degisim" değil "acma" olarak görülüyor (350. periyot).** Laptop 0.7 A, kettle 11 A: 15 kat artış, dedektörün 5× kuralı bunu yeni bir açılış sayıyor. Tek priz, tek cihaz varsayımında doğru davranış: gerçekte cihaz değiştirmek için fişi çekip takmak gerekir.
4. **Hayır: 3 periyotta 1.57, 10 ve 50 periyotta 3.38.** `process_record` ilk ~4 periyodu sıfır geçişini oturtmak için kullanıyor, açılış periyodu pencerenin dışında kalıyor. Canlı hatta pencere açılıştan en az 10 periyot önce başlamalı.

</details>

**Jüri sorusu:** "Simülatörde çalışması gerçekte çalışacağını gösterir mi?" → Hayır, ama hatanın nerede aranacağını gösterir. Simülatör veriyi kartın benzetiminden (D-13) geçiriyor; gerçek kartın gürültüsü daha büyükse ilk sıfır yük kaydı bunu söyleyecek ve aynı testler ölçülen gürültüyle yeniden çalıştırılacak.

### 3.13 Canlı hat — `src/live.py` (teori.md T-04)

Önce bir kez izle (gerçek zamanlı; `--hiz 5` beş kat hızlı):

```
python -m src.live sim
```

Denemeler için başlangıç kodu (her biri ~40 s; tek tohum, 60 takma):

```python
from src import live as L
def dene(**ayar):
    eski = {k: getattr(L, k) for k in ayar}
    for k, v in ayar.items(): setattr(L, k, v)
    r, ozet = L.evaluate(60, seed=0)
    for k, v in eski.items(): setattr(L, k, v)
    return {k: ozet[k] for k in ("dogru", "dogru_veya_hiyerarsik", "yanlis_isim", "tanimadim", "gecikme_medyan_s")}
```

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `dene(MIN_AFTER=15)`: karar 1.2 s yerine ~0.3 s'de | Daha hızlı karar neye mal olur? | doğru, yanlış isim, gecikme |
| 2 | `dene(PRE=3)`: pencere açılıştan yalnızca 3 periyot önce başlasın | T-03'teki açılış tepesi kaybı doğruluğu düşürür mü? | doğru |
| 3 | Aynı senaryoyu, dışarıda tutulan cihazları da görmüş bir modelle (`L.train_model([], 0)`) çalıştır | "Dürüst" ve "ezberlemiş" model arasında kaç puan fark var? | doğru isim oranı |
| 4 | `python -m src.live sim --durum 1` | Priz boşken akım ve güç ne gösterir? Laptop takılınca gerilim değişir mi? | durum satırları |

<details><summary><b>Kontrol</b> (7 Aralık'ta ölçüldü, tohum 0)</summary>

Karşılaştırma için varsayılan: doğru 0.767, hiyerarşik dahil 0.917, yanlış isim 0.083, gecikme 1.2 s.

1. **Gecikme 1.2 → 0.36 s, ama doğru 0.767 → 0.717, yanlış isim 0.083 → 0.117, hiyerarşik dahil 0.917 → 0.833.** Erken karar verilince `kayma_25` (25 periyot sonrası) ve kararlı blok, akım daha oturmadan ölçülüyor. Eğitimdeki kayıtlarla aynı koşullar sağlanmadığı için öznitelikler kayıyor. Demo için 1.2 s'lik bekleme makul bir bedel: insan bunu "anında" algılar.
2. **Değişmedi (0.767).** Bu sette açılış tepesi kararı belirleyen öznitelik değil; laptop, vantilatör ve akkor ampul kararlı durumdan da ayrılıyor. T-03'teki kural yine de doğru: öznitelik değerinin kendisi bozuluyor (akkor ampulde 3.38 → 1.57), yalnızca bu sette sonucu değiştirmiyor. Kendi kettle/saç kurutma kayıtlarımızda açılış özniteliği önemli olabilir (D-09), o yüzden kural kalıyor.
3. **Ezberlemiş model 0.883, dürüst model 0.767: ~12 puan fark.** Model, eğitimde gördüğü cihazı tanıyor. Simülatörde eğitimde olan kayıtları gösterseydik demo olduğundan iyi görünürdü. Bu, rastgele bölme ile cihaz bazlı bölme farkının (T-01: 0.997 ↔ 0.900) canlı hattaki karşılığı.
4. **Priz boşken 0.00 A, 0 W; laptop takılınca gerilim 230 V'tan 120 V'a iniyor.** Boşta ×8 kanal seçiliyor ve ADC gürültüsü (~0.6 LSB ≈ 0.6 mA) ekrana yansımayacak kadar küçük. Gerçek kartın gürültüsü daha büyükse sıfır yük kaydı bunu söyleyecek. Gerilimin 120 V'a inmesi bir hata değil: laptop kaydı PLAID'den (ABD) ve simülatör kaydın kendi gerilimini kullanıyor (T-03 kararı; öznitelikler eğitimdekiyle aynı kalsın diye). Gerçek kartta gerilim hep ~230 V olacak.

</details>

**Jüri sorusu:** "Demodaki cihazı model daha önce görmüş müydü?" → Simülatörlü demoda hayır: her sınıftan 2 cihaz eğitimden çıkarılıp yalnızca onlar gösteriliyor (`holdout_groups`). Görmüş olsaydı doğruluk ~12 puan yüksek ve yanıltıcı olurdu (Kontrol 3).

### 3.14 Veri toplama aracı — `src/collect.py` (teori.md T-05)

Kart gelmeden, simülatörle (her biri ~10 s):

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `python -m src.collect --sim --cihaz bos --sinif bos --tekrar 1 --once 3 --acik 0 --sonra 0 --otomatik` | Sıfır yükte akım kaç mA çıkar? Bu kaç LSB eder? | özet satırındaki A |
| 2 | `python -m src.collect --sim --cihaz kisa --sinif laptop --tekrar 1 --once 2 --acik 0.4 --sonra 2 --otomatik` | Cihaz yalnızca 0.4 s takılı kalırsa araç ne der? | UYARI satırı |
| 3 | Aynı komutu `--acik 4` ile çalıştır, sonra `python -m src.collect ozet` | Özet tablo hangi sayıları gösterir? | `kayitlar/kayitlar.csv` |

<details><summary><b>Kontrol</b> (7 Aralık'ta ölçüldü)</summary>

1. **0.66 mA.** ×8 kanalda 1 LSB = 3.3 V / 4096 / (0.1 V/A × 8) ≈ 1.0 mA, yani ~0.66 LSB: tam olarak benzetime koyduğumuz ADC gürültüsü (D-13). Gerçek kartta bu sayı büyük ihtimalle daha büyük çıkacak. Sonuç 2–5 LSB ise D-13'e göre ölçülebilir en küçük akım ~100 mA olur.
2. **"açılış görülmedi; kapanış görülmedi".** Simülatördeki bu laptop kaydında cihaz kaydın başından ~2 s sonra açılıyor; 0.4 s'lik pencerede açılış hiç olmuyor. Gerçek kayıtta da aynı uyarı çıkar, örneğin fiş tam oturmadıysa. Araç kaydetmeden önce sorar; tekrar almak bir Enter.
3. **Cihaz başına kayıt sayısı, sorunsuz kayıt sayısı, medyan akım ve güç.** Laboratuvarda "laptoptan kaç tane aldık?" sorusunun cevabı burada. Uyarılı kayıtlar `iter_records()` tarafından varsayılan olarak atlanır.

</details>

### 3.15 BLOND — `scripts/12_blond.py` (teori.md D-15)

Bu bölümdeki denemeler ölçülmüş sonuçlara dayanıyor; çalıştırmak 14 GB veri istediği için önce tahmin et, sonra Kontrol'e bak.

| # | Soru | Önce tahmin et |
|---|---|---|
| 1 | D-12'deki "kapalı" seviyesi (0.03 A) BLOND'da olduğu gibi kullanılsaydı kaç açılış bulunurdu? BLOND'un taban gürültüsü ~0.04–0.05 A. | Çok mu, az mı? Neden? |
| 2 | Cihaz başına açılış sınırı (10) olmasaydı laptop sonuçlarına hangi laptop hükmederdi? | Tahmin: kaç açılışın kaçı tek bir cihazdan? |
| 3 | Monitör ve masaüstü PC, "tanımadım" kapısından geçerse ne diye adlandırılır? | Hangi sınıf, neden? |
| 4 | 0.10 A çeken bir laptop adaptörü ile 0.4 A çeken bir laptop: hangisi daha çok "tanımadım" alır? | Neden? |

<details><summary><b>Kontrol</b> (7 Aralık'ta ölçüldü)</summary>

1. **İlk 320 dosyada yalnızca 1 açılış** (eşik soketin tabanına göre yapılınca 441 dosyada 221). Taban 0.03 A'in üstünde olduğu için kapalı soket hiç "kapalı" sayılmıyordu; açılışlar "değişim" (5 kattan az artış) diye sınıflanıyordu. Kendi kartımızda da sıfır yük kaydından sonra bu eşik ölçülen gürültüye göre ayarlanmalı.
2. **Lenovo T420: 195 laptop açılışının 178'i (%91).** Bu laptop şarj durumu değiştikçe akımı 5 kattan fazla zıplatıyor ve her seferinde "açıldı" görünüyor. Sınır olmasaydı sonuç tek bir laptopun sonucu olurdu.
3. **"laptop".** Monitör, PC ve laptop adaptörünün üçü de kondansatör girişli anahtarlamalı güç kaynağı; şebekeden akımı aynı dar darbelerle çekiyorlar. D-11'deki bulgu: öznitelikler cihazın kimliğini değil, yükün fiziğini tanıyor. Ekranda dürüst ifade "laptop (adaptörlü cihaz)".
4. **0.10 A'lik olan.** Kararlı durumda 0.10–0.12 A'lik iki laptop "tanımadım"a kaydı (generic adaptör %67, X230 %33); 0.17 A ve üstündekilerin hepsi "laptop". Akım küçüldükçe taban gürültüsünün payı büyüyor, harmonik oranları bozuluyor, örnek eğitim verisinin dışına düşüyor (D-13).

</details>

**Jüri sorusu:** "Modeliniz yalnızca 60 Hz'lik Amerikan laptoplarıyla mı eğitildi? Türkiye'de çalışır mı?" → 11 farklı Alman laptopunda (230 V / 50 Hz, hiç görülmemiş) RF'nin hepsini laptop olarak tanıdığını gösterdik (D-15). Laptopun akımı çekme biçimi şebekeden bağımsız bir fizik.

### 3.16 Kalibrasyon aracı — `src/calibrate.py` (teori.md T-06)

Kart olmadan, kusurları bilinen sanal bir kartla (~20 s):

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `python -m src.calibrate --sim --otomatik` | Kalibrasyonsuz kart gücü ne kadar yanlış ölçer? Kalibrasyondan sonra ne kalır? | "W" satırı ve en alttaki "P hatası" |
| 2 | Aynısını `--kal-modu-yok` ile çalıştır | Firmware kalibrasyon modunu desteklemeseydi ne kaybederdik? | ×8 kazancı satırı ve uyarılar |
| 3 | Kalan P hatası nereden geliyor? (İpucu: P = V²/R) | V'yi %1 fazla okursan P ne kadar şaşar? | — |

<details><summary><b>Kontrol</b> (7 Aralık'ta ölçüldü)</summary>

1. **Kalibrasyonsuz −18.6% (tohum 3), kalibrasyonlu referansa göre 0.0%; gerçek güce göre +3.2%.** Gerilim kanalının ölçeği (ZMPT potu, ±%20) en büyük hata kaynağı. Kalibrasyon araca verilen referansı birebir tutturuyor. Gerçeğe göre kalan +3.2% ise sanal multimetrenin hatası.
2. **Ofsetler ve ölçekler yine doğru; ×8 kazancı nominal 8 kalıyor (gerçek 7.984), araç uyarıyor.** ×8 yalnızca küçük akımlarda kullanıldığı için laptop gibi 0.3–2 A cihazlarda akım ~%0.2–1.5 hatalı olur. Firmware'e `'C'`/`'N'` komutunu eklemek bu kaybı kapatıyor.
3. **P ≈ V²/R olduğu için V'deki %1 hata P'ye %2 olarak yansır; R'deki %1 hata −%1.** Referans kusursuz verilince P hatası 5 sanal kartın hepsinde %0.00. Yani gerçek kartta güç doğruluğumuz, multimetremizin doğruluğu kadar olacak. Kullanacağın multimetrenin AC gerilim doğruluğu kılavuzunda yazar (tipik ±%0.5–1).

</details>

**Jüri sorusu:** "Güç ölçümünüz ne kadar doğru?" → Sanal kartlarda kalibrasyon referansı birebir tutturuyor; doğruluk referansın doğruluğuyla sınırlı. Wattmetre yerine multimetre (V) ve kettle direnci (R) kullanıldı; hata yaklaşık 2·δV − δR. Gerçek kartla ölçülen değer raporda verilecek.

### 3.17 Güç, enerji ve fatura — `src/energy.py`, canlı hat, panel (teori.md T-07)

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | Panelde Canlı demo → varsayılan senaryo, tohum 0 → Oynat | 1400 W'lık bir ısıtıcı 6 s çalışınca kaç Wh harcar? | "Güç ve enerji" tablosunun ısıtıcı satırları |
| 2 | Aynı sayfada fatura tablosunda laptopun günlük kullanımını 4'ten 8 saate çıkar | Aylık TL tam iki katına mı çıkar? Toplam ne kadar değişir? | "aylık [TL]" sütunu ve "Toplam aylık" |
| 3 | `results/13_enerji_dogrulama_2tur.csv` ve `_1tur.csv`'yi aç, `hata_yuzde` sütununa bak | Hangi cihazlarda enerji eksik ölçülüyor? Sensörden 1 tur geçirince ne olur? | Büyük hatalı satırların `sinif` ve `V` sütunları |

<details><summary><b>Kontrol</b> (7 Aralık'ta ölçüldü)</summary>

1. **Hesap: 1400 W × 6 s ÷ 3600 = 2.33 Wh. Ölçülen 2.23 ve 2.41 Wh** (1396 W × 5.7 s ve 1467 W × 5.9 s). Senaryoda 6 s yazıyor ama cihaz o 6 saniyenin içinde biraz geç açılıyor; süre açılıştan ölçülüyor. Kettle'ın 2.23 Wh'i gerçeğinden (2.31 Wh) %3.6 eksik: bu kayıt 120 V'ta ~13 A çekiyor ve kartın aralığını aşıyor (3. soru).
2. **Evet, tam iki katı: 17.1 TL → 34.2 TL;** toplam 92 TL'den 109 TL'ye çıkıyor. Hesap doğrusal (güç × saat × gün × fiyat). İlginç olan: laptop kettle'dan 30 kat az güç çektiği halde, günde 4 saatle aylık faturada kettle'ın (15 dk) yarısı kadar yer tutuyor. Faturayı güç değil **güç × süre** belirler.
3. **Eksik ölçülenler 120 V'luk ısıtıcılar ve elektrikli süpürgeler.** Isıtıcıların tepe akımı 17–19 A, süpürgelerin açılış tepesi 45–49 A; 2 turla ×1 kanalı en fazla 16.5 A tepe ölçebiliyor. Kesilen tepe, eksik güç demek: 30 oturumun 8'inde hata %0.3–3.6. **1 turla** tam ölçek 33 A: yalnızca süpürgenin açılışı aşıyor, en büyük hata %0.44. Kırpılmayan oturumlarda hata ±%0.01: yöntem doğru, sınır sensör aralığı.

</details>

**Jüri sorusu:** "Faturaya etkiyi nasıl hesaplıyorsunuz, ne kadar doğru?" → Her 20 ms'de aktif gücü (ortalama v·i) hesaplayıp süreyle çarparak enerjiyi topluyoruz. Simülasyonda ölçülen enerji gerçeğinden ±%0.01 sapıyor, yeter ki akım sensörün aralığını aşmasın. Aşarsa eksik ölçüyor; bu yüzden yüksek güçlü cihazlarda sensörden 1 tur geçiyoruz. Gerçek kartta doğruluğu kalibrasyon referansı belirleyecek (T-06). Aylık TL için kullanım süresi bir varsayım, kullanıcı değiştirebiliyor.

### 3.18 Gerilim karışıklığı — `scripts/16_gerilim.py` (teori.md D-16)

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `results/16_karisiklik.csv`'yi aç | Hangi sınıf 230 V'ta neredeyse hiç yok? Bunun gerçek prizde ne riski var? | "cihaz" sütunları |
| 2 | `results/16_sinif_bant.csv` | Saç kurutmanın F1'i 120 V kayıtlarda mı, 230 V kayıtlarda mı yüksek? Neden? | saç kurutma satırı |
| 3 | `results/16_sizinti.csv`, `olceksiz` satırı | Yalnızca dalga şekli (akım, güç yok) şebekeyi ele verebilir mi? Akkor ampulde kaç çıkar? | `akkor_ampul` sütunu |

<details><summary><b>Kontrol</b> (7 Aralık'ta ölçüldü)</summary>

1. **Laptop: 120 V'ta 35 cihaz, 230 V'ta 1.** Model 230 V laptopu neredeyse hiç görmedi. Bu açığı D-15 kapattı: hiç görülmemiş 11 Alman laptopunun hepsini tanıdı. Saç kurutmada da dengesizlik var: 32'ye 11.
2. **120 V'ta 0.95, 230 V'ta 0.83.** 120 V'taki "rezistif" kayıtlar kettle değil, ABD'nin oda ısıtıcıları (7 cihaz); 230 V'ta ise 9 kettle. Model kısmen "120 V'taki ısıtıcı → saç kurutma" demeyi öğrenmiş olabilir; 230 V'ta bu kestirme yok ve saç kurutmalar kettle'larla daha çok karışıyor.
3. **Evet: 0.90, akkor ampulde 1.00.** Akkor ampul saf direnç: akımı gerilimin kopyası. ABD ve Avrupa şebekelerinin gerilim bozulması farklı olduğu için akımın şekli şebekeyi ele veriyor. Ders: akımı ya da gücü çıkarmak şebeke izini silmez. Asıl çözüm, aynı şebekede (bizim prizimizde) farklı cihazlardan veri.

</details>

**Jüri sorusu:** "0.90 gerçek prizde de geçerli mi?" → Hayır, dürüst sayı 0.84. Eğitim verisinin yarısı ABD'den (120 V); yalnız 230 V kayıtlarda ölçünce 0.84 çıkıyor. Şebekenin izi dalga şeklinde bile var, bu yüzden öznitelik seçerek silinemiyor. Bunu kapatmak için kendi prizimizde farklı kettle ve saç kurutmalardan kayıt topladık [kayıtlardan sonra: … sonucu].

### 3.19 Isıtıcı güvenliği — `src/alerts.py` (teori.md T-08)

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | Panel → Canlı demo → "Isıtıcı güvenliği · kısaltılmış süreler" → Oynat | İlk ısıtıcı 80 s kesintisiz çalışıyor, ütü 4 dk açılıp kapanıyor. Hangi uyarı hangi dakikada çıkar? | "Isıtıcı güvenliği" kutuları ve oturum tablosu |
| 2 | `src/alerts.py`'de `Rules.gap_s`'yi 180'den 15'e indir, `python scripts/17_uyari.py` | Ütü senaryosunda ne bozulur? | `utu_unutulmus` satırlarında `oturum` ve `dongu_toplam` |
| 3 | `results/17_direnc_kurali_yabancilar.csv` | Sınıflandırıcının hiç görmediği hangi cihazlar "direnç" kuralına takılıyor? Hiç ısıtmayan bir cihaz var mı? | `orig_label` sütunu |

<details><summary><b>Kontrol</b> (8 Aralık'ta ölçüldü)</summary>

1. **01:04'te "1 dk 01 s süredir hiç kapanmadan çalışıyor" (R1); 04:34'te "3 dk 01 s süredir termostatla açılıp kapanıyor (3 döngü, ütüye benziyor)" (R2); 05:34'te R2'nin tekrarı.** Oturum tablosu: ilk ısıtıcı 1 döngü, "uzun süre kesintisiz çalıştı (kettle değil)"; ütü 4 döngü, "ütüye benziyor". Demo seçeneği yalnızca uyarı sürelerini 10 kat kısaltıyor (1 dk / 3 dk); termostatın kendi süreleri gerçek.
2. **Uyarı hiç gelmez.** 40 dakikalık ütüde (tohum 0, yalnız bu senaryo): `gap_s` = 180 iken 1 oturum, 35 döngü, 2 uyarı; `gap_s` = 15 iken **35 ayrı oturum, her biri 1 döngü, 0 uyarı**. Ütünün kapalı kaldığı süreler 20–60 s olduğu için her döngü yeni bir oturum sayılıyor ve hiçbiri 30 dakikaya ulaşamıyor. `gap_s` termostatın en uzun kapalı kalma süresinden büyük olmalı. Gerçek ütünün bu süresini kendi kaydımızdan ölçeceğiz. (Denedikten sonra değeri 180'e geri al.)
3. **11 tipin hepsi ısıtan bir cihaz:** kahve makinesi, fritöz, fanlı ısıtıcı, tost makinesi, ocak, sandviç makinesi, su ısıtıcısı, boya sökücü (%100), ütü (%80), lazer yazıcı (%40; içinde ısıtıcı var), klima (%2). Ampul, laptop, vantilatör ve süpürgede oran %0. Kural fiziksel olduğu için sınıflandırıcının hiç görmediği ısıtıcıları da yakalıyor.

</details>

**Jüri sorusu:** "Ütüyü kettle'dan ayıramıyorsanız 'ütü açık kaldı' uyarısını nasıl veriyorsunuz?" → İsme değil davranışa bakıyoruz. Dalga şekilleri aynı ama ütü termostatıyla yarım dakikada bir açılıp kapanıyor, kettle bir kez çalışıp susuyor. Aynı güç 3 dakika içinde geri gelirse aynı cihazın döngüsü sayıyoruz. Bir ısıtıcı 30 dakikadır döngü yapıyorsa uyarıyoruz. "Isıtıcı mı?" sorusunu da iki yoldan cevaplıyoruz: sınıflandırıcı ve fizik (güç faktörü ~1, harmonik yok, güç yüksek). Simülasyonda 9/9 uyarı zamanında, 0 yanlış alarm.

### 3.20 PLAID'siz eğitim — `scripts/18_plaidsiz.py` (teori.md D-17)

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `results/18_log.txt` | PLAID'i çıkarınca 230 V'ta hangi sınıf en çok etkilenir? Neden? | `laptop` satırı |
| 2 | Aynı dosyada "laptop hariç" satırı | Laptop sorunu olmasaydı PLAID'siz model daha mı iyi olurdu? | `makro_f1_laptopsuz` farkı ve "kaç seed'de daha iyi" |
| 3 | `yalniz_120` sütunu | Yalnız ABD verisiyle eğitilen model 230 V'ta en çok hangi sınıflarda zorlanır? | akkor ampul, süpürge, vantilatör |

<details><summary><b>Kontrol</b> (11 Aralık'ta ölçüldü)</summary>

1. **Laptop: 0.667 → 0.000.** 230 V'ta yalnızca 1 laptop var. O laptop test katına düşünce eğitimde hiç laptop kalmıyor ve model "laptop" demeyi hiç öğrenemiyor. Ders: model kayıt değil cihaz öğreniyor, bir sınıfta tek cihaz yetmez.
2. **Hayır: 0.877 ↔ 0.869, fark −0.008 ± 0.021, 10 seed'in 6'sında PLAID'siz daha iyi.** Yani yazı-tura. Yalnızca akkor ampulde PLAID'siz model tutarlı biçimde daha iyi (+0.018, 10/10). Kettle'da fark yok (0.694 ↔ 0.681).
3. **Akkor ampul 0.98 → 0.84, süpürge 0.96 → 0.85, vantilatör 0.93 → 0.81.** Ampul saf direnç: akımı gerilimin kopyası, ve ABD ile Avrupa şebekelerinin gerilim bozulması farklı (D-16'daki sızıntı testinde ampul 1.00'dı). Motorlu cihazlar da 50 ve 60 Hz'de farklı dönüyor.

</details>

**Jüri sorusu:** "Prizimiz 230 V iken neden ABD verisi kullandınız?" → Model kayıt değil cihaz öğreniyor ve en çok farklı cihazı PLAID getiriyor (96'nın 46'sı). Ölçtük: PLAID'i çıkarmak 230 V'ta doğruluğu artırmıyor (laptop hariç 0.877 ↔ 0.869), laptop sınıfını ise yok ediyor, çünkü 230 V'ta tek laptop var. Yalnız ABD verisiyle eğitmek de daha kötü (0.768). İki kaynak birbirini tamamlıyor. Gerilim farkının asıl çözümü kendi kayıtlarımız.

### 3.21 230 V canlı demo — `live.holdout_groups(only_230)`, `simulator.blond_clip` (teori.md T-09)

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | Panel → Canlı demo → "Karışık bir gün", tohum 0 → Oynat; sonra "Yalnız 230 V cihazlar"ı kapatıp tekrar Oynat | Hangi modda fatura tablosundaki kettle gücü 230 V'ta gerçekçi çıkar? | "Gerçekte olan" ve "Güç ve enerji" tablolarındaki kayıt adları ve gerilim |
| 2 | `results/19_sinif.csv` | 230 V'ta en çok hangi sınıfta "tanımadım" denir? Laptop neden bu kadar iyi? | `tanimadim` ve `dogru` sütunları |
| 3 | `alerts.Rules.heater_p_min`'i 250'den 0'a indir, `python -m src.alerts` | Hangi kontrol kalır, neden? | Kendini sınama çıktısı (sonra 250'ye geri al) |

<details><summary><b>Kontrol</b> (11 Aralık'ta ölçüldü)</summary>

1. **230 V modunda.** "Gerçekte olan" tablosunda bütün kayıtlar WHITED, COOLL ya da BLOND. Kettle 1.65–2.05 kW, saç kurutma ~1.5 kW, laptop 13–50 W; gerilim 221–231 V. Seçenek kapalıyken çoğu kayıt PLAID'den (120 V) ve güçler Türkiye değerleri değil.
2. **Süpürge (%34) ve akkor ampul (%26).** Ampuldeki "tanımadım"ların hepsi tek bir cihazdan: Philips 40 W, 12/12. Laptop 52/53 doğru. BLOND laptopları eğitimde hiç yok ama laptop sınıfının eğitim verisi zengin (36 cihaz) ve adaptörlerin fiziği ülkeden bağımsız (D-15).
3. **5. kontrol kalır**: sınıflandırıcının 157 W'lık hava soğutucusuna "ısıtıcı" dediği durum. Alt sınır olmadan 700 s çalışan bu cihaz "ısıtıcı kesintisiz çalışıyor" uyarısı alıyor, yani yanlış alarm. Fizik kuralı bu cihazı zaten ısıtıcı saymıyor (güç 500 W'ın altında); yanlış alarmı yalnızca sınıflandırıcı yolu üretiyor.

</details>

**Jüri sorusu:** "Demoda gösterdiğiniz başarı gerçek prizde de geçerli mi?" → Demoyu bilerek prizimize benzetmek için yalnızca 230 V'ta kaydedilmiş, modelin hiç görmediği cihazlarla oynatıyoruz. Bu koşulda 300 takmanın hepsi bulunuyor, %71'ine doğru isim veriliyor, "ısıtıcı" cevabıyla birlikte %78'i doğru. Rastgele seçimde bu oran %94'tü, ama o seçimin çoğu ABD cihazıydı. Dürüst sayı 230 V olanı. Aradaki farkı kendi kayıtlarımızla kapatacağız.

### 3.22 Karar zamanlaması — `live._classify(may_wait)` (teori.md T-10)

| # | Dene | Önce tahmin et | Neye bak |
|---|---|---|---|
| 1 | `src/live.py`'de `MAX_WAIT`'i 200'den 0'a indir; panelde "Dört cihaz", tohum 0 | Vantilatörün TAKILDI satırındaki güç kaç W olur? | Mesaj tablosu |
| 2 | Aynı durumda senaryoyu `bos:3,vantilator:720,bos:3` yap, "Uyarı süreleri" gerçek | 12 dakikalık vantilatörde uyarı çıkar mı? Neden? | "Uyarılar" bölümü |
| 3 | `results/20_karsilastirma.csv` | Bu düzeltme doğruluğu artırdı mı? Neyi değiştirdi? | "Cevabı değişen" ve gecikme satırları |

<details><summary><b>Kontrol</b> (11 Aralık'ta ölçüldü)</summary>

1. **613 W (3.21 A), gecikme 1.20 s** (ölçüldü). Bekleme kapanınca karar yine 1.2. saniyede veriliyor. O anda akım henüz oturmamış olduğu için kararlı blok kalkış tepesinden seçiliyor. Alt sınırın pencere sonuna göre olması tek başına yetmiyor; asıl işi bekleme yapıyor. Alt sınır değişikliği ise beklemeden sonra çalışma akımının elenmemesini sağlıyor. İki düzeltme birlikte gerekli (T-10, teşhis). Denedikten sonra 200'e geri al.
2. **Eski mantıkla (iki değişiklik birden geri alınırsa) evet: 10.1. dakikada "ısıtıcı kesintisiz çalışıyor"** (ölçüldü). Kalkış tepesindeki 619 W, PF 0.98, THD %6 değerleri fizik kuralının üç koşulunu da sağlıyor. Yeni mantıkla uyarı yok.
3. **Doğruluğu değiştirmedi: 600 takmanın hiçbirinde cevap değişmedi.** Değişen, kararın dayandığı ölçüm (gösterilen güç, güvenlik katmanı) ve akımı yavaş oturan az sayıda cihazda gecikme (%90'lık dilim 1.2 → 1.3–1.4 s, en çok 4 s). Ders: Bir ölçüt (doğru cevap oranı) iyi görünürken sistemin başka bir çıktısı yanlış olabilir.

</details>

**Jüri sorusu:** "Cihazı ne zaman tanıyorsunuz? Neden 1.2 saniye?" → Sabit bir süre değil: akım oturunca. Çoğu cihazda bu 1.2 s. Motorlu cihazlar takıldığında kalkış için birkaç kat fazla akım çeker. Önce sabit süreyle karar veriyorduk; bir vantilatörün kalkış tepesi küçük bir ısıtıcıya benzediği için güvenlik katmanı yanlış alarm verebiliyordu. Şimdi akımın sabitlenmesini en fazla 4 s bekliyoruz.

---

## 4. Sıfırdan yazma alıştırmaları

Boz-gör seni 2. seviyeye taşır. 3. seviyeye geçmek için bazı parçaları **koda bakmadan** kendin yazmalısın. Kısa tut, 20–40 satır yeter. Sentetik sinyalle çalış (ex01'deki `make_current` gibi), gerçek veriye gerek yok.

1. **Sıfır geçişi bulucu:** 49.7 Hz'lik, biraz gürültülü bir sinüs üret. Yükselen sıfır geçişlerini kesirli indeksle bul. Bulduğun geçişlerin aralığından frekansı hesapla ve 49.7'ye ne kadar yakın çıktığına bak. Sonra kendi fonksiyonunu `rising_zero_crossings` ile karşılaştır: onun yapıp seninkinin yapmadığı ne var? Gürültüyü artırınca seninki ne zaman bozuluyor?
2. **Periyodu 256 örneğe getirme:** Bulduğun geçişlerle periyotları kes, `np.interp` ile 256 örneğe getir, FFT'sini al. Harmonikler doğru kutuda mı?
3. **Harmonik spektrumu ve THD:** ex01'e bakmadan, `2/N` ölçeklemesini kendin türeterek yaz.
4. **RC filtre:** Sayısal filtreyi yazmadan önce kâğıtta hesapla: 750 Hz'te |H| kaç? Sonra `scipy.signal.freqz` ile koddaki filtrenin cevabını çizdir ve hesabınla karşılaştır.
5. **Grup bazlı bölme:** `StratifiedGroupKFold` kullanmadan, 15–20 satırda kendi "cihaz bazlı 5 kat"ını yaz: grupları karıştır, beşe böl, her kat için o gruplara ait kayıtları test yap. Sonra kendi bölmende hiçbir grubun hem eğitimde hem testte olmadığını bir `assert` ile kontrol et (`train.py`'yi yazarken de aynı kontrol yapıldı). Sınıf oranlarını korumadığın için hangi katta hangi sınıfın hiç olmayabileceğini düşün: `StratifiedGroupKFold`'daki "Stratified" bu sorunu çözüyor.
6. **En küçük kareler:** Sentetik bir sinüs gerilim üret, akımı `v/30` yap ve üstüne %1 gürültü ekle. ĝ'yi önce tek satırda (Σvi/Σv²) bul, sonra `a·v + b·v₉₀` modelini kendi normal denklemlerinle (2×2 matris) çöz. `np.linalg.lstsq` ile karşılaştır. Akımı 3° kaydırınca a ve b nasıl değişiyor? atan2(b, a) kaç çıkıyor?

7. **Mahalanobis kapısı:** İki boyutlu iki sınıf üret: biri yuvarlak (σ = 1, 1), biri uzun ve yatık (σ = 3, 0.3, 30° döndürülmüş). Her sınıfın ortalamasını ve kovaryansını `np.cov` ile hesapla, `np.linalg.inv` ile tersini al, (x−μ)ᵀ Σ⁻¹ (x−μ)'yü yaz. Uzun bulutun ekseni boyunca 3 birim ötedeki nokta ile ona dik 3 birim ötedeki noktanın d²'sini karşılaştır. Öklid mesafesi ikisine aynı der; Mahalanobis neden farklı der? Sonra bir sınıftan yalnızca 5 nokta al: kovaryans ne kadar oynuyor?

8. **CUSUM:** 1000 örneklik beyaz gürültü (σ = 1) üret, 600. örnekten sonra ortalamayı 0.5 artır. Kendi CUSUM'unu yaz (ν = 0.25, h = 5) ve alarm anını bul. Aynı veride "tek örnek > 3" kuralı ne zaman alarm veriyor? Sonra kaymayı 0.5 yerine 5 yap ve tekrarla. Hangi durumda CUSUM açık ara kazanıyor, hangisinde fark kalmıyor? (D-12'nin cevabı bu ikinci durum.)

9. **Kuantalama gürültüsü:** 0–1 arasında düzgün dağılmış 100 000 sayı üret, `np.round` ile yuvarla, hatanın std'sini hesapla. 1/√12 = 0.289 çıkıyor mu? Sonra 12 bitlik bir ADC'ye tam ölçekli bir sinüs ver, SNR'yi hesapla ve 6.02·12 + 1.76 = 74 dB ile karşılaştır. Sinüsün genliğini 10 kat küçült: SNR kaç dB düşer?

10. **Faz kalibrasyonu:** 256 örneklik bir gerilim periyodu üret (temel + %2'lik 5. ve 7. harmonik). Akımı gerilim/30 yap, sonra akımın h. harmoniğini (2/h + 0.2·h) derece döndür (FFT ile). Kettle adımını kendin yaz: ∠I_h − ∠V_h'yi 1, 5, 7'de ölç, a/h + b + c·h'yi uydur. 3. harmonikte (ölçmediğin) tahminin ne kadar doğru? Sonra gerilime 3. harmonik de ekle: tahmin ne kadar iyileşir?

Takıldığın yerde koda bakmak serbest. Ama önce en az 10 dakika kendin dene: o 10 dakikada kafanda oluşan soru, cevabı okuduğunda onu kalıcı yapan şey.

---

## 5. Örnek: "Neden 15. harmonik?" sorusunu tersine mühendislikle çözmek

Bu, yukarıdaki yöntemin nasıl işlediğine dair gerçek bir örnek.

**Dürüst başlangıç:** `config.py`'de `N_HARMONICS = 15` yazıyor ama `teori.md`'de bu sayının nereden geldiğine dair ayrı bir gerekçe yok. Yani bu, ölçülerek kanıtlanmış bir sonuç değil, makul bir tasarım tercihi. Böyle bir sayı gördüğünde jürinin "neden 10 ya da 20 değil?" diye sorabileceğini düşün ve gerekçeyi kendin kur.

**Gerekçe 1 — Bilgi nerede?** Harmonikler cihazın parmak izi. Ama her harmonik eşit bilgi taşımıyor. PLAID + WHITED öznitelik tablosundan (`03_oznitelikler.csv`) medyan değerler, temel genliğe oranla:

| Harmonik | Laptop | Rezistif (kettle/ısıtıcı) | Saç kurutma |
|---|---|---|---|
| 3. | 0.93 | 0.008 | 0.019 |
| 5. | 0.74 | 0.011 | 0.017 |
| 7. | 0.53 | 0.007 | 0.007 |
| 9. | 0.35 | 0.005 | 0.007 |
| 11. | 0.25 | 0.004 | 0.003 |
| 13. | 0.21 | 0.003 | 0.002 |
| 15. | 0.18 | 0.002 | 0.002 |
| Çift harmonikler (2., 4., …) | ~0.01 | ~0 | ~0 |

Laptopta harmonikler yavaş yavaş sönüyor: 3. harmonik temelin %93'ü, 15. harmonik %18'i. Rezistif yükte ise 5. harmonikten sonrası zaten neredeyse sıfır. 15'ten sonra laptopta da değerler küçülmeye devam ediyor. Bilginin büyük kısmı ilk birkaç tek harmonikte.

**Gerekçe 2 — Donanım nereye kadar görebiliyor?** 2.3 kHz'lik RC filtre yüksek harmonikleri giderek kısıyor (teori.md 2.2):

| Harmonik | Frekans (50 Hz) | Geçen genlik | Faz kayması |
|---|---|---|---|
| 15. | 750 Hz | %95 | 18° |
| 40. | 2 000 Hz | %75 | 41° |

15. harmoniğe kadar filtre ölçümü neredeyse bozmuyor. Daha yukarıda hem genlik hem faz belirgin şekilde etkileniyor ve sonuç iki kanalın birbirine ne kadar iyi eşleştiğine bağımlı hale geliyor. Bir cetvel düşün: ilk 15 cm'si net basılmış, sonrası giderek silikleşiyor. Net kısmı kullanmak mantıklı.

**Gerekçe 3 — Az veriyle çok öznitelik riskli.** Her harmonik bir öznitelik demek. Elimizde sınıf başına birkaç yüz kayıt var. Bilgi taşımayan, çoğu gürültü olan öznitelik eklemek modelin tesadüfi desenleri ezberlemesine (aşırı uyum) yol açabilir.

**Gerekçe 4 — Literatür ve standart.** Harmonik tabanlı cihaz tanıma çalışmaları genelde ilk birkaç tek harmoniği kullanıyor (teori.md'deki Srinivasan vd. 2006 ve Gao vd. 2015 atıflarına bak, kendin doğrula). IEC 61000-3-2 standardı ise 40. harmoniğe kadar sınır koyuyor, yani 15 "standart sayı" değil. Raporunda bunu öyle yazmamalısın.

**Sonuç ve senin görevin:** 15, bilgi ile güvenilirlik arasında makul bir orta nokta. Ama şu an bir varsayım. Bunu bir **kanıta** çevirmek için Bölüm 3.3'teki alıştırmayı yap: `N_HARMONICS`'i 7, 11, 15, 25 yapıp 03 deneyinin makro F1'ini karşılaştır. Sonuç düz çıkarsa (yani 7 ile 15 aynı başarıyı veriyorsa) bu da değerli bir bulgu: "7 harmonik yeterli, 15'i güvenlik payıyla seçtik" diyebilirsin. Bunu `teori.md`'ye yeni bir D-10 maddesi olarak yazarsın ve jüri sorusu artık senin deneyinle cevaplanmış olur.

**Güncelleme — deney yapıldı:** `exercises/ex09_harmonik_sayisi.py` bu soruyu gerçek PLAID + WHITED verisiyle (N = 3…15) test ediyor. Sonuç beklenenden ilginç çıktı: üç hedef sınıf için harmonik sayısını artırmak başarıyı **artırmıyor**, cihaz bazlı değerlendirmede düşürüyor (WHITED'da makro F1 ~0.74'ten ~0.46'ya). Laptopu 3. harmonik tek başına ayırıyor; kettle ile saç kurutmanın yüksek harmonikleri ise gürültü düzeyinde ve model bu gürültüyü ezberliyor. Ayrıntı ve yorum: `exercises/CEVAPLAR.md`, ex09. Farklı tohumlarla tekrarlayıp eğilimi doğruladıktan sonra bunu D-10 olarak yazmaya değer.

Bu örnekte yaptığın şey tam olarak tersine mühendislik: hazır bir sayı buldun, nereden geldiğini sorguladın, gerekçesini kendin kurdun ve eksik kalan kısmı deneyle tamamladın.

---

## 6. Öğrenme günlüğü

`teori.md`'deki deney günlüğü (D-01 … D-09) projenin günlüğü. Bir de **senin** günlüğün olsun: `ogrenme_gunlugu.md`. Her boz-gör denemesinden sonra şu şablonu doldur:

```
### 2026-12-05 · EDGE_CYCLES = 0
Tahminim: Son periyotlarda harmonikler biraz bozulur, çünkü filtre kenarda oturmuyor.
Ne oldu: Laptopta 5. harmonik oranı son periyotta %X kaydı, ortalamada %Y.
Neden: filtfilt kaydın sonunu yansıtarak uzatıyor; ilk ve son birkaç periyotta …
Hâlâ anlamadığım: padlen neden 10 periyot?
```

Son satır en önemlisi. "Hâlâ anlamadığım" satırları bir sonraki çalışma oturumunun konusu olur. Biriktikçe bunları Claude'a toplu olarak sorabilirsin.

---

## 7. Literatürü kendin doğrulamak

Literatürü sıfırdan taramana gerek yok. Ama raporuna yazacağın kaynakları **kendin açmış olman** gerekiyor. Bunun için **üç geçiş** yöntemini kullan:

1. **Geçiş 1 (5 dk):** Özet, şekiller ve sonuç. "Bu makale ne iddia ediyor?"
2. **Geçiş 2 (20 dk):** Yöntem bölümü. "Bizim kodda kullandığımız fikir burada gerçekten var mı?"
3. **Geçiş 3 (sadece gerekirse):** Formüller ve ayrıntılar.

Çoğu kaynak için geçiş 1 ve 2 yeterli. Başlangıç listesi:

| Kaynak | Neden önemli | Bizde nerede |
|---|---|---|
| Hart (1992), Proc. IEEE | Alanı başlatan makale; cihazları güç düzleminde ayırma fikri | `features.py` → P, Q |
| Gao vd. (2014), BuildSys | PLAID'i tanıtıyor | `loader.load_plaid` |
| Hassan vd. (2014) ya da De Baets vd. (2018) | Sıfır geçişine hizalama, V-I yörüngesi | `preprocess.py` |
| Kahl vd. (2016) | WHITED | `loader.iter_whited` |
| Picon vd. (2016), arXiv | COOLL ve açılış fazı | `loader.iter_cooll`, 04 deneyi |
| IEC 61000-4-7 (bir uygulama notu üzerinden) | 10 periyot / 200 ms pencere | `config.N_STEADY_CYCLES` |

Her kaynak için bir **kaynak kartı** tut: tek cümlelik iddia + bizde nerede kullanıldığı + doğruladın mı (evet / hayır). Rapor yazarken bu kartlar kaynakça bölümünün iskeleti olur.

---

## 8. Claude ile nasıl çalışmalı?

Claude güçlü bir araç ama yanlış kullanılırsa "anladım" hissini artırır, gerçek anlamayı azaltır. Şu sıralamayı izle:

1. **Önce kendin açıkla, sonra sor.** "Sıfır geçişi neden gerilimden alınıyor?" diye sormak yerine şöyle yaz: "Bence gerilimden alınıyor çünkü X. Doğru mu, eksik ne?" Böylece Claude senin modelindeki boşluğu gösterir, sen de pasif okuyucu olmazsın.
2. **Tahmini Claude'dan önce yap.** Boz-gör denemesinin sonucunu Claude'a sormadan önce kendi tahminini yaz.
3. **Sınav iste.** "Bana preprocess.py'den jüri tarzında 5 soru sor, cevaplarımı değerlendir" de. Sorular zorlayıcı olsun, ezber değil "ya şöyle olsaydı?" türünden.
4. **"Basitçe anlat" yerine "benzetme ve sayıyla anlat" de.** Somut bir sayı (örn. "750 Hz'te %95 geçiyor") soyut bir cümleden çok daha kalıcı.
5. **Kod yazdırırken satır satır açıklama iste,** sonra o kodu kapatıp kendin yeniden yazmayı dene.
6. **Her kaynak atfını doğrula.** Claude'un verdiği bir atfı raporuna koymadan önce kendin aç. Kaynak bulunamıyorsa ya da söylenen şeyi içermiyorsa rapordan çıkar.

**Feynman testi:** Bir konuyu bitirdiğinde, elektronik bilmeyen bir arkadaşına (ya da kendine sesli olarak) 2 dakikada anlat. Takıldığın yer, henüz anlamadığın yerdir.

---

## 9. Projeyle birlikte ilerleyen çalışma ritmi

Öğrenmeyi projeden ayrı bir iş olarak düşünme. Projenin her yeni aşaması yeni bir öğrenme fırsatı.

| Projenin aşaması | Öğrenme işi |
|---|---|
| **Şimdi** (kod ve teori hazır, prototip bekleniyor) | Bölüm 3'teki alıştırmalar, ex01'den başlayarak. Haftada 2–3 oturum, her biri 1–1.5 saat. Her oturumda 2–3 boz-gör denemesi. |
| **Malzemeler gelince** (devre kurulumu) | RC filtrenin kesim frekansını osiloskop ya da sinyal jeneratörüyle ölç. teori.md 2.2'deki hesapla karşılaştır. Fark varsa neden? |
| **İlk gerçek ölçüm** | Kettle'ı ölç ve PLAID'deki ısıtıcı ile karşılaştır: PF, THD, crest aynı mı? Teori, kendi verinde tutuyor mu? |
| **Laptop ölçümü 12.8 / 51.2 kHz** | 02 deneyinin gerçek veride tekrarı. Sonuç ne çıkarsa çıksın D-05'i güncelle. |
| **Model eğitimi** | Kendi kayıtlarınla cihaz bazlı bölme yap. 04'teki %59'un neden düşük olduğunu kendi verinle tartış. |
| **Rapor ve sunum** | Her bölümü teori.md'den kopyalamak yerine kendi günlüğünden ve kendi cümlelerinden yaz. |

Her gerçek ölçüm bir sınavdır: teori "şu çıkmalı" diyor, ölçüm ne diyor? Uyuşmazlık çıkarsa paniğe kapılma. Bu durumlar hem en çok öğrendiğin hem de raporda en değerli görünen kısımlar.

---

## 10. Jüriye hazır mısın? Kontrol listesi

Bu soruların her birine kağıda bakmadan, kendi cümlelerinle 1–2 dakikada cevap verebiliyorsan hazırsın. Parantez içi, cevabın nerede olduğu.

> Ölçülmüş cevaplarıyla birlikte güncel liste: `jüri soruları.md`. Yeni sorular oraya ekleniyor.

- [ ] Neden 12.8 kHz? Neden periyot başına 256 örnek? (teori.md 1.2)
- [ ] Örtüşme nedir, sizin tasarımda ne kadar sorun? Nasıl ölçtünüz? (2.1, D-05)
- [ ] RC filtrenin kesimi neden 2.3 kHz? 6.4 kHz olsa ne olurdu? (2.5)
- [ ] İki kanalda aynı filtre neden şart? (2.3)
- [ ] Spektral sızıntı nedir, nasıl önlediniz? (3.4, D-01)
- [ ] Sıfır geçişini neden gerilimden aldınız? (5.1) — **ve bunu denediniz mi?** (Bölüm 3.2 alıştırması)
- [ ] Neden 10 periyot ortalaması? (7.2)
- [ ] Neden 15 harmonik? (Bu belgenin 5. bölümü + kendi N_HARMONICS deneyin)
- [ ] Saç kurutmada neden 2. harmonik çıkıyor? (4.4)
- [ ] PF ile cos φ₁ arasındaki fark ne? Laptopta neden farklı? (8.2)
- [ ] Amerikan (60 Hz) veriyle eğitilen model Türkiye'de neden çalışsın? (10.2, D-07)
- [ ] Rastgele bölme ile cihaz bazlı bölme arasındaki fark ne? Hangisi doğru, neden? (10.3, D-09)
- [ ] Kettle ile saç kurutmayı nasıl ayırıyorsunuz? Bu ne kadar güvenilir? (D-07, D-08, D-09)
- [ ] Neden bu 6 sınıf? Hangi fiziksel farkı temsil ediyorlar? (10.6)
- [ ] "0.90" ne demek: hangi bölmeyle, kaç seed'le, hangi ölçütle? Neden doğruluk değil de makro F1? (T-01)
- [ ] Standart sapma ile standart hata arasındaki fark ne? İki sonuç arasındaki fark ne zaman gerçek sayılır? (T-01, Bölüm 3.5 Kontrol 1 ve 4)
- [ ] Sonuçlarınızdaki oynama nereden geliyor: modelden mi, veriden mi? Nasıl gösterdiniz? (Bölüm 3.5 Kontrol 4)
- [ ] Kettle ile saç kurutmayı ayırmak için ne denediniz, neden tam olmadı? Şimdiki çözümünüz ne? (D-08, D-09, D-10: hiyerarşik çıktı)
- [ ] Açık veri setlerinin ölçüm faz hatasını nasıl buldunuz, kendi donanımınızda bunu nasıl önleyeceksiniz? (D-10, kettle kalibrasyonu)
- [ ] Prize tanımadığı bir cihaz takılırsa ne olur? "Tanımadım" diyebiliyor mu, ne kadar? (D-11)
- [ ] Monitör takarsak ne der, neden? Bu bir hata mı? (D-11 Yorum 1: öznitelikler yük fiziğini tanımlıyor)
- [ ] Eşiği nasıl seçtiniz? Bilinmeyen cihaz verisini eşik seçiminde kullandınız mı? (D-11, `OpenSetClassifier.fit`)
- [ ] AUROC'u en yüksek yöntemi neden seçmediniz? (D-11 Sonuç 1, Bölüm 3.7 Kontrol 3)
- [ ] "Rezistif ısıtıcı (muhtemelen …)" çıktısı ne kadar dürüst, bedeli ne? (D-11 Sonuç 3)
- [ ] Cihazın takıldığını nasıl anlıyorsunuz? Ne kadar sürede, kaç yanlış alarmla? (D-12)
- [ ] Neden CUSUM değil de basit eşik? CUSUM hangi durumda daha iyi olurdu? (D-12 Yorum 1–2, Bölüm 3.8 Kontrol 2)
- [ ] Takmadan kaç saniye sonra cevap veriyorsunuz, neden o kadar? (D-12 Sonuç 3: oturma süresi)
- [ ] 12 bitlik bir ADC yeterli mi? Ölçebildiğiniz en küçük akım ne, nasıl buldunuz? (D-13)
- [ ] ×8 kanal neden var, ne zaman ×1'e geçiyorsunuz? Kalibrasyonsuz bir ×8 kazancı neyi bozar? (D-13 Sonuç 2)
- [ ] Ölçümünüz ne kadar doğru? Nasıl kalibre ettiniz? Doğruluğu ne sınırlıyor? (D-14: wattmetre)
- [ ] Faz hatasını nasıl ölçtünüz, neden tek bir gecikme değil de harmonik başına? (D-10, D-14 Sezgi 1–2)
- [ ] Sisteminizin en zayıf yanı ne? Daha fazla zamanınız olsa neyi değiştirirdiniz?

Son soru hemen her jüride gelir. Bu soruya dürüst ve somut bir cevap vermek ("cihaz bazlı doğruluğumuz %59, sebebi şu, şunu denerdik") projeyi gerçekten anladığını en iyi gösteren şeydir.
