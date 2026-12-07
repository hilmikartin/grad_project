"""
PLAID veri setini okuyan yükleyici.

PLAID (Plug-Load Appliance Identification Dataset):
  - Pittsburgh (ABD) evlerinde, cihazlar tek tek prize takılarak ölçülmüş.
  - 30 kHz örnekleme, 120 V / 60 Hz şebeke.
  - Her kayıt birkaç saniye ve cihazın açılışını içerir.
  - Kaynak: Medico vd. (2020), "A voltage and current measurement dataset for
    plug load appliance identification in households", Scientific Data 7:49.
    İlk sürüm: Gao vd. (2014), BuildSys.

Dosya yapısı (figshare'deki PLAID 2014 zip'i, 6170897.zip):
  - meta_2014.json: 1074 kayıt; her birinde id, meta.appliance.type (cihaz tipi),
    meta.location (ev), meta.header.sampling_frequency ("30000Hz").
  - 2014.zip (iç zip): 2014/<id>.csv; iki sütun, akım [A] ve gerilim [V], başlık yok.
  - Kayıtlar ~2 s uzunluğunda ve cihazın açılışını (off-on) içerir.

Bu yükleyici zip'i açmadan doğrudan içinden okur ve ilk okumadan sonra
sonucu hızlı yüklemek için .npz önbelleğine yazar.

Neden "location" önemli?
  Aynı evdeki aynı cihazın kayıtları birbirine çok benzer. Eğitim ve testi
  eve göre ayırmazsak model cihaz tipini değil o tek cihazı ezberler.
  Gao vd. (2015) bu yüzden "leave-one-house-out" (LOHO) kullanır; biz de
  GroupKFold'da grup olarak location'ı kullanacağız.
"""

from __future__ import annotations

import io
import json
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class Record:
    rid: int            # kayıt numarası
    label: str          # cihaz tipi, örn. "Hairdryer"
    location: str       # ölçüldüğü ev, örn. "house1"
    fs: float           # örnekleme frekansı [Hz]
    f_grid: float       # şebeke frekansı [Hz]
    v: np.ndarray       # gerilim [V]
    i: np.ndarray       # akım [A]


# Projedeki hedef cihazlara karşılık gelen PLAID sınıfları
PROJECT_CLASSES = {
    "Heater": "rezistif (kettle benzeri)",
    "Hairdryer": "saç kurutma makinesi",
    "Laptop": "laptop adaptörü",
}


def _find_key(obj, key):
    """İç içe dict/list içinde verilen anahtarı ilk bulduğu yerde döndürür."""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = _find_key(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_key(v, key)
            if r is not None:
                return r
    return None


def _parse_fs(val) -> float:
    """'30000Hz' veya 30000 gibi değerleri sayıya çevirir."""
    if val is None:
        return 30000.0
    m = re.search(r"[\d.]+", str(val))
    return float(m.group()) if m else 30000.0


def read_metadata(zf: zipfile.ZipFile) -> dict[int, dict]:
    """Zip içindeki metadata JSON'unu okuyup {id: {...}} sözlüğü döndürür."""
    json_names = [n for n in zf.namelist() if n.lower().endswith(".json")]
    if not json_names:
        raise FileNotFoundError("Zip içinde metadata JSON'u bulunamadı")
    meta = {}
    for name in json_names:
        raw = json.loads(zf.read(name))
        items = raw.items() if isinstance(raw, dict) else ((None, m) for m in raw)
        for key, m in items:
            rid = _find_key(m, "id") if key is None else key
            if rid is None:
                continue
            meta[int(rid)] = {
                "label": str(_find_key(m, "type")),
                "location": str(_find_key(m, "location")),
                "fs": _parse_fs(_find_key(m, "sampling_frequency")),
            }
    return meta


def _csv_index(zf: zipfile.ZipFile) -> dict[int, str]:
    """Kayıt id'sinden zip içindeki CSV yoluna eşleme."""
    out = {}
    for n in zf.namelist():
        m = re.search(r"(\d+)\.csv$", n)
        if m:
            out[int(m.group(1))] = n
    return out


def _read_csv(zf: zipfile.ZipFile, name: str) -> tuple[np.ndarray, np.ndarray]:
    """
    CSV'yi okur ve (v, i) döndürür.

    PLAID'de sütun sırası akım, gerilim. Yine de sürümler arasında farklılık
    olabileceği için genliğe bakarak doğruluyoruz: 120 V şebekede gerilimin
    tepe değeri ~170 V, ev cihazlarının akımı ise en fazla birkaç on amper.
    """
    df = pd.read_csv(io.BytesIO(zf.read(name)), header=None)
    a, b = df.iloc[:, 0].to_numpy(float), df.iloc[:, 1].to_numpy(float)
    if np.std(a) > np.std(b):       # büyük olan gerilimdir
        return a, b
    return b, a


def load_plaid(zip_path: str | Path, labels: list[str] | None = None,
               cache: bool = True) -> list[Record]:
    """
    PLAID zip'ini okur.

    labels verilirse yalnızca o cihaz tiplerini yükler (örn. PROJECT_CLASSES).
    """
    zip_path = Path(zip_path)
    tag = "all" if labels is None else "_".join(sorted(labels))
    cache_path = zip_path.with_name(f"{zip_path.stem}_{tag}.npz")

    if cache and cache_path.exists():
        return _load_cache(cache_path)

    with zipfile.ZipFile(zip_path) as outer:
        meta = read_metadata(outer)
        # figshare'deki PLAID 2014 zip'i (6170897.zip) iç içe:
        #   6170897.zip -> meta_2014.json + 2014.zip -> 2014/1.csv, 2014/2.csv, ...
        inner_zips = [n for n in outer.namelist() if n.lower().endswith(".zip")]
        zf = zipfile.ZipFile(io.BytesIO(outer.read(inner_zips[0]))) if inner_zips else outer
        csvs = _csv_index(zf)
        records = []
        for rid in sorted(meta):
            m = meta[rid]
            if labels is not None and m["label"] not in labels:
                continue
            if rid not in csvs:
                continue
            v, i = _read_csv(zf, csvs[rid])
            records.append(Record(rid, m["label"], m["location"], m["fs"], 60.0, v, i))

    if cache:
        _save_cache(cache_path, records)
    return records


def _save_cache(path: Path, records: list[Record]) -> None:
    np.savez_compressed(
        path,
        rid=np.array([r.rid for r in records]),
        label=np.array([r.label for r in records]),
        location=np.array([r.location for r in records]),
        fs=np.array([r.fs for r in records]),
        f_grid=np.array([r.f_grid for r in records]),
        v=np.array([r.v for r in records], dtype=object),
        i=np.array([r.i for r in records], dtype=object),
    )


def _load_cache(path: Path) -> list[Record]:
    # Not: d["v"] her erişimde tüm diziyi yeniden açar. Bu yüzden her diziyi
    # bir kez okuyup değişkene alıyoruz (ilk sürümde bu, yüklemeyi dakikalarca
    # uzatıyordu).
    with np.load(path, allow_pickle=True) as d:
        a = {k: d[k] for k in d.files}
    return [Record(int(a["rid"][k]), str(a["label"][k]), str(a["location"][k]),
                   float(a["fs"][k]), float(a["f_grid"][k]), a["v"][k], a["i"][k])
            for k in range(len(a["rid"]))]


# ---------------------------------------------------------------------------
# WHITED
# ---------------------------------------------------------------------------
"""
WHITED (Worldwide Household and Industry Transient Energy Data Set):
  - Kahl vd. (2016). Cihazlar tek tek ölçülmüş, 44.1 kHz, kayıt başına ~5 s,
    cihazın açılışını içerir.
  - Dosyalar FLAC ses dosyası: kanal 0 gerilim, kanal 1 akım, [-1, 1] aralığında
    normalize. Gerçek değer = örnek × ölçüm kitinin katsayısı (_readme.txt):
        MK1: gerilim × 1033.64, akım × 61.4835
        MK2: gerilim × 861.15,  akım × 60.200
        MK3: gerilim × 988.926, akım × 60.9562
  - Dosya adı: <Sınıf>_<Model>_<bölge>_<kit>_<zaman damgası>.flac
  - Bölgeler (_readme.txt): r1 Garching, r2 Münih, r3 Gotha (Almanya),
    r4–r5 Bandung (Endonezya), r6 Grieskirchen (Avusturya), r7 Gohrisch
    (Almanya), r8 Burnaby (Kanada). r9 readme'de yok.
  - DİKKAT: Kanada 120 V / 60 Hz. Bu yüzden şebeke frekansı her kayıtta
    gerilim spektrumundan tespit ediliyor.

Bu yükleyici için hazırlanan zip (whited_ana_kayitlar.zip), orijinal
WhiteD.zip'teki DATEN/*.flac ana kayıtlarını ve _readme.txt'yi içeriyor.
Deney klasörleri (sıkıştırma, mp3 vb.) dahil değil.

Grup: WHITED'da aynı cihazın (Sınıf + Model) 10 kaydı var. Değerlendirmede
grup olarak "cihaz" kullanılmalı (leave-one-appliance-out), WHITED'ın kendi
deney notlarında da "generally trained: leave one appliance out" var.
"""

WHITED_FACTORS = {
    "MK1": (1033.64, 61.4835),
    "MK2": (861.15, 60.200),
    "MK3": (988.926, 60.9562),
}

# Yazım farkları: WHITED'da hem "HairDryer" hem "Hairdryer" var
WHITED_ALIASES = {"Hairdryer": "HairDryer"}


def parse_whited_name(name: str) -> dict:
    stem = Path(name).stem
    parts = stem.split("_")
    label = WHITED_ALIASES.get(parts[0], parts[0])
    region = next((p for p in parts if re.fullmatch(r"r\d+", p)), "r?")
    kit = next((p for p in parts if re.fullmatch(r"MK\d+", p)), "MK2")
    model = "_".join(parts[1:parts.index(region)]) if region in parts else parts[1]
    return {"label": label, "model": model, "region": region, "kit": kit,
            "device": f"{label}/{model}"}


def estimate_grid_freq(v: np.ndarray, fs: float) -> float:
    """Gerilim spektrumundaki en büyük tepe 50 Hz'e mi 60 Hz'e mi yakın?"""
    n = min(len(v), int(fs))                       # 1 saniye yeterli
    spec = np.abs(np.fft.rfft(v[:n] - v[:n].mean()))
    f = np.fft.rfftfreq(n, 1 / fs)
    peak = f[np.argmax(spec * (f > 30) * (f < 80))]
    return 50.0 if abs(peak - 50) < abs(peak - 60) else 60.0


def iter_whited(zip_path: str | Path, labels: list[str] | None = None):
    """
    WHITED kayıtlarını tek tek döndüren üreteç (generator).

    Tüm kayıtları belleğe almak 2 GB'ı aşar. Bu yüzden liste yerine üreteç:
    her kayıt işlenip öznitelikleri çıkarıldıktan sonra bellekten atılabilir.
    Record.location alanına cihaz kimliği (Sınıf/Model) yazılır, çünkü WHITED'da
    gruplama cihaz bazında yapılmalı. Bölge bilgisi Record'a ek alan olarak konur.
    """
    import soundfile as sf

    with zipfile.ZipFile(zip_path) as zf:
        names = sorted(n for n in zf.namelist() if n.lower().endswith(".flac"))
        for rid, name in enumerate(names):
            meta = parse_whited_name(name)
            if labels is not None and meta["label"] not in labels:
                continue
            data, fs = sf.read(io.BytesIO(zf.read(name)), dtype="float32")
            kv, ki = WHITED_FACTORS.get(meta["kit"], WHITED_FACTORS["MK2"])
            v = data[:, 0].astype(np.float64) * kv
            i = data[:, 1].astype(np.float64) * ki
            rec = Record(rid, meta["label"], meta["device"], float(fs),
                         estimate_grid_freq(v, fs), v, i)
            rec.region = meta["region"]
            rec.source = Path(name).name
            yield rec


# ---------------------------------------------------------------------------
# COOLL
# ---------------------------------------------------------------------------
"""
COOLL (Controlled On/Off Loads Library):
  - Picon vd. (2016), arXiv:1611.05803. Orléans (Fransa), 230 V / 50 Hz.
  - 42 cihaz, 12 tip, her cihaz 20 kez ölçülmüş = 840 kayıt.
  - 100 kHz örnekleme, kayıt başına 6 s. Cihaz ~0.5. s'de açılıyor,
    ~5. s'de kapanıyor.
  - Her cihazın 20 kaydında açılış anı kontrollü kaydırılmış: 0, 1, ..., 19 ms
    (appliances_and_action_delays.txt). 50 Hz'de 20 ms bir periyot olduğu için
    açılış, gerilim dalgasının bütün fazlarına yayılıyor. Bu, açılış
    özniteliklerinin açılış fazına duyarlılığını ölçmeye imkân veriyor.
  - Dosyalar: scenarioC1_<id>.flac (akım), scenarioV1_<id>.flac (gerilim),
    tek kanal, 16 bit, [-1, 1] aralığına normalize. Gerçek değer =
    örnek × scaleFactors.txt'deki katsayı (satır = id; 1. sütun akım [A],
    2. sütun gerilim [V]).
  - DİKKAT: libsndfile (soundfile) bu dosyalarda ilk 100.000 örnekten sonra
    "flac decoder lost sync" hatası veriyor. ffmpeg dosyanın tamamını hatasız
    çözüyor (D-09). Bu yüzden okuma ffmpeg ile yapılıyor.
  - Yazım: veri setinde "Hair_drayer" yazıyor.

Grup: aynı cihazın 20 kaydı birbirine çok benzer, değerlendirmede grup
"cihaz" olmalı (leave-one-appliance-out).
"""

COOLL_ALIASES = {"Hair_drayer": "HairDryer", "Vacuum_cleaner": "VacuumCleaner",
                 "Hedge_trimmer": "HedgeTrimmer", "Paint_stripper": "PaintStripper"}


def ffmpeg_exe() -> str:
    """
    ffmpeg programının yolu: önce sistemdeki (PATH), yoksa `pip install imageio-ffmpeg` paketinin içindeki.
    İkisi de yoksa ne yapılacağını söyleyen bir hata.
    """
    import shutil
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:                                    # noqa: BLE001
        raise FileNotFoundError("COOLL dosyalarını okumak için ffmpeg gerekiyor. Kurmak için: "
                                "pip install imageio-ffmpeg  (ya da: conda install -c conda-forge ffmpeg)") from None


def read_flac_ffmpeg(path: str | Path) -> np.ndarray:
    """FLAC dosyasını ffmpeg ile int16 olarak çözer, [-1, 1) aralığında döndürür."""
    import subprocess
    out = subprocess.run([ffmpeg_exe(), "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-"],
                         capture_output=True, check=True)
    return np.frombuffer(out.stdout, dtype="<i2").astype(np.float64) / 32768.0


def find_cooll_dirs(root: str | Path) -> tuple[Path, Path]:
    """
    COOLL'un metadata klasörünü ve FLAC klasörünü bulur.

    Veri seti farklı biçimlerde açılabiliyor. Örneğin:
        data/cooll/raw/scenarioC1_1.flac              (ilk ortamdaki düzen)
        data/COOLL Data/COOLL Data/scenarioC1_1.flac  (zip'lerin açıldığı hâl)
    Bu yüzden klasör adları sabit kodlanmıyor:
      - metadata klasörü: root'un kendisi ya da altında
        appliances_and_action_delays.txt dosyasını içeren ilk klasör,
      - FLAC klasörü: varsa <metadata>/raw, yoksa metadata klasörünün altında
        scenarioC1_1.flac dosyasını içeren ilk klasör.
    Dönüş: (metadata_klasörü, flac_klasörü)
    """
    root = Path(root)
    meta_name = "appliances_and_action_delays.txt"
    if (root / meta_name).exists():
        meta_dir = root
    else:
        hits = sorted(root.rglob(meta_name), key=lambda x: len(x.parts))
        if not hits:
            raise FileNotFoundError(f"{root} altında {meta_name} bulunamadı")
        meta_dir = hits[0].parent

    probe = "scenarioC1_1.flac"
    if (meta_dir / "raw" / probe).exists():
        return meta_dir, meta_dir / "raw"
    hits = sorted(meta_dir.rglob(probe), key=lambda x: len(x.parts))
    if not hits:
        raise FileNotFoundError(
            f"{meta_dir} altında {probe} bulunamadı. Current_*.zip ve Voltage_*.zip "
            "dosyaları açılmış olmalı.")
    return meta_dir, hits[0].parent


def cooll_metadata(root: str | Path) -> pd.DataFrame:
    """id, cihaz tipi, cihaz kimliği, açılış gecikmesi ve ölçek katsayıları."""
    root, _ = find_cooll_dirs(root)
    rows = []
    for line in (root / "appliances_and_action_delays.txt").read_text().splitlines():
        if not line.strip():
            continue
        rid, rest = line.split(":")
        m = re.fullmatch(r"(.+)_(\d+)_(\d+)ms", rest.strip())
        typ, num, delay = m.group(1), int(m.group(2)), int(m.group(3))
        rows.append({"rid": int(rid), "orig_label": typ, "label": COOLL_ALIASES.get(typ, typ),
                     "device": f"{typ}_{num}", "delay_ms": delay})
    df = pd.DataFrame(rows).set_index("rid")
    sc = np.loadtxt(root / "scaleFactors.txt")
    df["k_i"] = sc[df.index - 1, 0]
    df["k_v"] = sc[df.index - 1, 1]
    return df


def trim_after_off(v: np.ndarray, i: np.ndarray, fs: float, f_grid: float = 50.0,
                   margin_cycles: int = 2) -> tuple[np.ndarray, np.ndarray]:
    """
    Kaydı cihazın kapandığı andan önce keser.

    Neden? steady_state_slice kararlı bloğu kaydın sonundan geriye doğru arıyor.
    COOLL'da kaydın son saniyesinde cihaz kapalı ve akım ~0. Bu "sıfır akım"
    bölümü de sabit göründüğü için yanlışlıkla kararlı blok seçilebilir.
    """
    n = int(round(fs / f_grid))
    m = len(i) // n
    rms = np.sqrt(np.mean(i[:m * n].reshape(m, n) ** 2, axis=1))
    on_level = np.median(rms[rms > 0.2 * rms.max()])
    on = np.where(rms > 0.2 * on_level)[0]
    end = (on[-1] - margin_cycles) * n if len(on) else len(i)
    return v[:end], i[:end]


def iter_cooll(root: str | Path, labels: list[str] | None = None, trim: bool = True):
    """
    COOLL kayıtlarını tek tek döndüren üreteç.
    root: COOLL verisinin bulunduğu klasör ya da onu içeren herhangi bir üst
    klasör (örn. "data"). Metadata ve FLAC klasörleri find_cooll_dirs ile
    otomatik bulunur; FLAC'ların "raw" adlı klasörde olması gerekmez.
    Record.location = cihaz kimliği (örn. "Drill_3"); ek alanlar: delay_ms, source.
    """
    root, raw = find_cooll_dirs(root)
    meta = cooll_metadata(root)
    for rid, m in meta.iterrows():
        if labels is not None and m.label not in labels:
            continue
        i = read_flac_ffmpeg(raw / f"scenarioC1_{rid}.flac") * m.k_i
        v = read_flac_ffmpeg(raw / f"scenarioV1_{rid}.flac") * m.k_v
        fs = 100_000.0
        if trim:
            v, i = trim_after_off(v, i, fs)
        rec = Record(int(rid), m.label, m.device, fs, 50.0, v, i)
        rec.delay_ms = int(m.delay_ms)
        rec.orig_label = m.orig_label
        rec.source = f"scenario?1_{rid}.flac"
        yield rec


# ---------------------------------------------------------------------------
# Proje sınıfları: üç veri setinin etiketlerini ortak 6 sınıfa eşleme
# ---------------------------------------------------------------------------
"""
Her sınıf fiziksel olarak farklı bir yük tipi (eylem-plani.md 4.1):

  rezistif     saf direnç, tel suya gömülü ya da sıcaklığı sabit   (kettle, ısıtıcı)
  sac_kurutma  rezistif tel + küçük fan motoru                     (saç kurutma)
  laptop       kondansatör girişli anahtarlamalı güç kaynağı (SMPS)
  vantilator   kondansatörlü / endüktif küçük motor
  akkor_ampul  rezistif ama soğuk tel: açılışta ~3 kat akım (D-09)
  supurge      üniversal motor (fırçalı)

Bilerek dışarıda bırakılanlar:
  - WHITED "Heater" (tek cihaz, Heller): 03 deneyinde de kullanılmadı, tutarlılık için.
  - COOLL Lamp_1 ve Lamp_2: PF 0.35–0.56, elektronik lamba (D-09). Akkor değil.
    "Tanımadım" (D-11) testinde bilinmeyen cihaz olarak kullanılabilir.
  - Ütü, tost makinesi: yine rezistif, kettle problemini büyütür.
"""

PROJECT_CLASSES_6 = ["rezistif", "sac_kurutma", "laptop", "vantilator", "akkor_ampul", "supurge"]

PLAID_TO_PROJECT = {"Heater": "rezistif", "Hairdryer": "sac_kurutma", "Laptop": "laptop",
                    "Fan": "vantilator", "Incandescent Light Bulb": "akkor_ampul",
                    "Vacuum": "supurge"}
WHITED_TO_PROJECT = {"Kettle": "rezistif", "HairDryer": "sac_kurutma", "Laptop": "laptop",
                     "Fan": "vantilator", "LightBulb": "akkor_ampul",
                     "VacuumCleaner": "supurge"}
COOLL_TO_PROJECT = {"HairDryer": "sac_kurutma", "Fan": "vantilator", "Lamp": "akkor_ampul",
                    "VacuumCleaner": "supurge"}
COOLL_EXCLUDED_DEVICES = {"Lamp_1", "Lamp_2"}      # elektronik lambalar (D-09)


def project_label(dataset: str, label: str, device: str | None = None) -> str | None:
    """Veri setindeki etiketi proje sınıfına çevirir. Proje dışındaysa None."""
    if dataset == "BLOND":
        return BLOND_TO_PROJECT.get(label)
    if dataset == "PLAID":
        return PLAID_TO_PROJECT.get(label)
    if dataset == "WHITED":
        return WHITED_TO_PROJECT.get(label)
    if dataset == "COOLL":
        if device in COOLL_EXCLUDED_DEVICES:
            return None
        return COOLL_TO_PROJECT.get(label)
    raise ValueError(dataset)


def summary(records: list[Record]) -> pd.DataFrame:
    """Sınıf başına kayıt ve ev sayısı."""
    df = pd.DataFrame({"label": [r.label for r in records],
                       "location": [r.location for r in records]})
    return df.groupby("label").agg(kayit=("location", "size"),
                                   ev=("location", "nunique"))


# ===========================================================================
# BLOND-50 (Kriechbaumer ve Jacobsen, 2018): Almanya'da bir ofis, 230 V / 50 Hz
# ===========================================================================
"""
Dosya yapısı (yalnızca indirdiğimiz parça, `scripts/blond_indir.py`):
  data/blond/appliance_log.xlsx                 hangi tarihte hangi sokette hangi cihaz
  data/blond/<tarih>/medal-<k>/medal-<k>-<zaman>.hdf5
    Her dosya 15 dakika, 6400 örnek/s. Kanallar: voltage, current1…current6 (soket 1–6).
    int16 kod × attrs['calibration_factor'] = V ya da A. Gerilimin ofseti çıkarılmış,
    akımlarda ~-10 LSB'lik (~-0.06 A) bir ofset kalıyor: kanal ortalaması çıkarılıyor.

Kayıtlar sürekli (15 dk), PLAID/WHITED gibi tek açılışlık parçalar değil. Bu yüzden her soket
akımında D-12'nin olay tespiti (`ThresholdDetector(h=0.8)`) çalıştırılıyor ve her "açma" olayından
3 periyot önce başlayan 6 s'lik bir parça bir `Record` oluyor. Grup (`location`) = ünite/model:
aynı kişinin aynı laptopu hep aynı grupta kalsın.
"""

BLOND_FS = 6400
BLOND_TO_PROJECT = {"Laptop": "laptop", "Kettle": "rezistif", "Fan": "vantilator"}


def blond_appliances(xlsx: str | Path) -> pd.DataFrame:
    """
    appliance_log.xlsx → (medal, socket, cls, model, power, start, end) tablosu.
    Sayfa düzeni: 3 satırlık bloklar (tarih + sınıf / saat + model / güç). Hücrede yeni bir sınıf
    adı = o sokete yeni cihaz takıldı; "X" = çıkarıldı; "✓" = değişmedi.
    """
    import datetime as dt
    x = pd.ExcelFile(xlsx)
    rows = []
    end_all = pd.Timestamp("2017-07-01")
    for sheet in x.sheet_names:
        d = pd.read_excel(x, sheet, header=None)
        cur = {k: None for k in range(1, 7)}
        r = 9
        while r + 1 < len(d):
            date = d.iloc[r, 0]
            if pd.isna(date):
                r += 1
                continue
            t = d.iloc[r + 1, 0]
            ts = pd.Timestamp(pd.Timestamp(date).date())
            if isinstance(t, dt.time):
                ts += pd.Timedelta(hours=t.hour, minutes=t.minute)
            for k in range(1, 7):
                cls, mod = d.iloc[r, k], d.iloc[r + 1, k]
                pw = d.iloc[r + 2, k] if r + 2 < len(d) else None
                if isinstance(cls, str) and cls.strip():
                    if cur[k]:
                        rows.append({**cur[k], "end": ts})
                    cur[k] = dict(medal=sheet.lower(), socket=k, cls=cls.strip(), model=str(mod).strip(),
                                  power=pw, start=ts)
                elif isinstance(mod, str) and mod.strip() == "X" and cur[k]:
                    rows.append({**cur[k], "end": ts})
                    cur[k] = None
            r += 3
        rows += [{**c, "end": end_all} for c in cur.values() if c]
    return pd.DataFrame(rows)


def _blond_time(attrs) -> pd.Timestamp:
    return pd.Timestamp(int(attrs["year"]), int(attrs["month"]), int(attrs["day"]), int(attrs["hours"]),
                        int(attrs["minutes"]), int(attrs["seconds"]), int(attrs["microseconds"]))


def blond_socket_appliance(apps: pd.DataFrame, medal: str, socket: int, t: pd.Timestamp):
    m = apps[(apps.medal == medal) & (apps.socket == socket) & (apps.start <= t) & (apps.end > t)]
    return None if m.empty else m.iloc[0]


def iter_blond(root: str | Path, labels: list[str] | None = None, pre_cycles: int = 3,
               post_s: float = 6.0, h: float = 0.8, min_on_a: float = 0.08, paths=None, apps=None):
    """
    BLOND-50 dosyalarındaki açılışları `Record` olarak üretir.
      labels    : BLOND sınıfları (örn. ["Laptop", "Kettle"]); None = hepsi
      min_on_a  : açıldıktan sonraki RMS en az bu kadar olmalı (taban gürültüsü ~0.04 A)
    Ek alanlar: dataset="BLOND", region="DE", medal, socket, model, t (olayın zamanı), noise_a.
    """
    import h5py
    from . import events as ev

    root = Path(root)
    apps = blond_appliances(root / "appliance_log.xlsx") if apps is None else apps
    n = BLOND_FS // 50
    for path in (paths if paths is not None else sorted(root.glob("*/medal-*/*.hdf5"))):
        medal = path.parent.name.lower()
        try:
            f = h5py.File(path, "r")
        except OSError:                                   # yarım inmiş dosya
            continue
        with f:
            t0 = _blond_time(f.attrs)
            v = f["voltage"][:].astype(np.float64) * float(f["voltage"].attrs["calibration_factor"])
            for k in range(1, 7):
                app = blond_socket_appliance(apps, medal, k, t0)
                if app is None or (labels and app.cls not in labels):
                    continue
                ds = f[f"current{k}"]
                try:
                    i = ds[:].astype(np.float64) * float(ds.attrs["calibration_factor"])
                except OSError as e:                      # bozuk inmiş dosya (sağlama tutmadı)
                    print(f"UYARI: {path.name} soket {k} okunamadı ({e}); dosyayı yeniden indir", flush=True)
                    continue
                i -= i.mean()
                rms = ev.cycle_rms_blocks(i, BLOND_FS, 50.0)
                noise = float(np.percentile(rms, 5))
                if rms.max() < noise + min_on_a:          # bu 15 dakikada hiç açılmamış: dedektöre gerek yok
                    continue
                # "Kapalı" seviyesi: D-12'de 0.03 A. BLOND'un gürültü tabanı ~0.04–0.05 A olduğu için, kapalı soket
                # o eşiğin üstünde kalıyor ve açılışlar "değişim" sanılıyordu. Eşik soketin kendi tabanına göre.
                off = float(np.log(max(0.03, 2.5 * noise) + ev.I0))
                for e in ev.ThresholdDetector(h=h, off_level=off).run(ev.to_log(rms)):
                    if e.kind != "acma" or np.exp(e.after) - ev.I0 < min_on_a:
                        continue
                    a = (e.onset - pre_cycles) * n
                    b = a + int(post_s * BLOND_FS)
                    if a < 0 or b > len(i):                # dosya sınırına denk geldi
                        continue
                    r = Record(rid=int(f.attrs["sequence"]) * 1000 + k * 100 + e.onset % 100,
                               label=app.cls, location=f"{medal}/{app.model}", fs=BLOND_FS, f_grid=50.0,
                               v=v[a:b].copy(), i=i[a:b].copy())
                    r.dataset, r.region, r.medal, r.socket, r.model = "BLOND", "DE", medal, k, app.model
                    r.t, r.noise_a = t0 + pd.Timedelta(seconds=e.onset / 50), noise
                    yield r
