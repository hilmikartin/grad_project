"""
BLOND-50'den yalnızca gereken dosyaları indir (TUM dataserv, Nextcloud paylaşımı m1375836).

Sinyal işleme klasöründen çalıştır:
  python scripts/blond_indir.py deneme        # 1 dosya: medal-1, 14 Mart 2017 sabah 8 civarı (önce bunu)
  python scripts/blond_indir.py liste         # 14 Mart klasörlerinde kaç dosya, ne kadar yer (indirmeden)
  python scripts/blond_indir.py plan1         # 14 Mart, 13 ünite, 07:15–13:00 (asıl paket, 14 laptop, ~9 GB)
  python scripts/blond_indir.py plan2         # 14 Mart, medal-13'ün bütün günü (kettle, ~3 GB)
  python scripts/blond_indir.py plan3         # 8 Kasım 2016, medal-5/7/15, 07:15–13:00 (3 laptop daha, ~2 GB)

Erişim: önce WebDAV, olmazsa FTP (kullanıcı adı ve şifre m1375836). Sayfada başka bir şifre yazıyorsa
sonuna ekle: --sifre XXXX
Daha hızlı indirmek için aynı anda birkaç dosya: --paralel 4
Klasör listeleri ilk seferde data/blond/.liste_<tarih>.json'a kaydedilir; yeniden almak için: --yenile

İndirilenler: data/blond/<tarih>/<ünite>/...  Yarıda kalırsa aynı komutu yeniden çalıştır; inmiş dosyaları
atlar, yarım kalanı kaldığı yerden sürdürür. Yalnızca Python'un kendi kütüphanelerini kullanır.
"""
from __future__ import annotations

import base64
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = "https://dataserv.ub.tum.de"
TOKEN = "m1375836"
ROOT = "/BLOND/BLOND-50"
OUT = Path(__file__).resolve().parents[1] / "data" / "blond"

# Nextcloud'un genel paylaşımı için olası WebDAV adresleri (sürüme göre biri çalışır)
ENDPOINTS = [
    (f"{BASE}/public.php/dav/files/{TOKEN}", None),
    (f"{BASE}/public.php/dav/files/{TOKEN}", ("anonymous", TOKEN)),
    (f"{BASE}/public.php/webdav", (TOKEN, "")),
    (f"{BASE}/public.php/webdav", (TOKEN, TOKEN)),
]
FTP_HOST = "dataserv.ub.tum.de"
FTP_ROOTS = ["/BLOND/BLOND-50", "/BLOND-50", f"/{TOKEN}/BLOND/BLOND-50", "BLOND/BLOND-50"]

PLANS = {
    "plan1": ("2017-03-14", [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14], ("07:15", "13:00")),
    "plan2": ("2017-03-14", [13], ("00:00", "24:00")),
    "plan3": ("2016-11-08", [5, 7, 15], ("07:15", "13:00")),
}

PROPFIND = (b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop>'
            b'<d:getcontentlength/><d:resourcetype/></d:prop></d:propfind>')


def _req(url, auth, method="GET", headers=None, data=None):
    h = {"X-Requested-With": "XMLHttpRequest", "OCS-APIRequest": "true", **(headers or {})}
    if auth:
        h["Authorization"] = "Basic " + base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
    return urllib.request.Request(url, data=data, method=method, headers=h)


def _quote(path):
    return urllib.parse.quote(path)


def listdir(base, auth, path):
    """[(ad, boyut_bayt, klasör_mü)]"""
    req = _req(base + _quote(path), auth, "PROPFIND", {"Depth": "1", "Content-Type": "application/xml"}, PROPFIND)
    with urllib.request.urlopen(req, timeout=60) as r:
        root = ET.fromstring(r.read())
    ns = {"d": "DAV:"}
    out = []
    for resp in root.findall("d:response", ns)[1:]:            # ilki klasörün kendisi
        href = urllib.parse.unquote(resp.find("d:href", ns).text.rstrip("/"))
        name = href.rsplit("/", 1)[-1]
        is_dir = resp.find(".//d:resourcetype/d:collection", ns) is not None
        size = resp.find(".//d:getcontentlength", ns)
        out.append((name, int(size.text) if size is not None and size.text else 0, is_dir))
    return out


class FTPBackend:
    """dataserv'in FTP erişimi (kullanıcı adı = şifre = veri seti numarası). Yolları ROOT'a göre çevirir."""

    def __init__(self, ftp, root):
        self.ftp, self.root = ftp, root

    @classmethod
    def open(cls, date, password):
        import ftplib
        errors = []
        for tls in (True, False):
            try:
                ftp = ftplib.FTP_TLS(FTP_HOST, timeout=60) if tls else ftplib.FTP(FTP_HOST, timeout=60)
                ftp.login(TOKEN, password)
                if tls:
                    ftp.prot_p()
            except Exception as e:                           # noqa: BLE001
                errors.append(f"ftp{'s' if tls else ''}://{TOKEN}@{FTP_HOST}: {e}")
                continue
            for r in FTP_ROOTS:
                try:
                    ftp.cwd(f"{r}/{date}")
                    ftp.cwd("/")
                    return cls(ftp, r), errors
                except Exception as e:                       # noqa: BLE001
                    errors.append(f"ftp{'s' if tls else ''} {r}/{date}: {e}")
            try:
                errors.append("FTP kökünde görünenler: " + ", ".join(ftp.nlst()[:20]))
            except Exception:                                # noqa: BLE001
                pass
        return None, errors

    def _p(self, path):
        return self.root + path[len(ROOT):]

    def listdir(self, path):
        p, out = self._p(path), []
        try:
            for name, facts in self.ftp.mlsd(p, facts=["type", "size"]):
                if name in (".", ".."):
                    continue
                out.append((name, int(facts.get("size", 0) or 0), facts.get("type") == "dir"))
            return out
        except Exception:                                    # noqa: BLE001 — MLSD yoksa NLST + SIZE
            for full in self.ftp.nlst(p):
                name = full.rstrip("/").rsplit("/", 1)[-1]
                try:
                    out.append((name, self.ftp.size(f"{p}/{name}") or 0, False))
                except Exception:                            # noqa: BLE001
                    out.append((name, 0, True))
            return out

    def download(self, remote, dest: Path, size):
        if dest.exists() and dest.stat().st_size == size:
            return "var"
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_suffix(dest.suffix + ".part")
        have = part.stat().st_size if part.exists() else 0
        with open(part, "ab" if have else "wb") as f:
            self.ftp.retrbinary(f"RETR {self._p(remote)}", f.write, blocksize=1 << 20, rest=have or None)
        part.replace(dest)
        return "indi"


class DAVBackend:
    def __init__(self, base, auth):
        self.base, self.auth = base, auth

    def listdir(self, path):
        return listdir(self.base, self.auth, path)

    def download(self, remote, dest, size):
        return download(self.base, self.auth, remote, dest, size)


def connect(date, password=TOKEN):
    """Çalışan erişim yolunu bul: önce WebDAV, olmazsa FTP."""
    errors = []
    for base, auth in ENDPOINTS:
        try:
            listdir(base, auth, f"{ROOT}/{date}")
            print("Bağlandı (WebDAV):", base)
            return DAVBackend(base, auth)
        except Exception as e:                               # noqa: BLE001 — sıradakini dene
            errors.append(f"{base} {auth[0] + ':' + ('***' if auth[1] else '(boş)') if auth else ''}: {e}")
    be, errs = FTPBackend.open(date, password)
    errors += errs
    if be:
        print("Bağlandı (FTP):", FTP_HOST, be.root)
        return be
    sys.exit("Sunucuya bağlanılamadı. Denenenler:\n  " + "\n  ".join(errors)
             + "\nBu çıktıyı Claude'a gönder.")


def file_minutes(name):
    """'medal-6-2017-03-25T17-22-09.4998T+0100-0016925.hdf5' → 17*60+22 (yerel saat)."""
    m = re.search(r"\d{4}-\d{2}-\d{2}T(\d{2})-(\d{2})-(\d{2})", name)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def _hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def select(files, window):
    lo, hi = _hm(window[0]), _hm(window[1])
    return sorted((n, s) for n, s, d in files if not d and n.endswith(".hdf5")
                  and (t := file_minutes(n)) is not None and lo <= t < hi)


def unit_dir(entries, k):
    names = {n.lower(): n for n, _, d in entries if d}
    return names.get(f"medal-{k}")


def gb(b):
    return f"{b / 1e9:.2f} GB"


def download(base, auth, remote, dest: Path, size):
    if dest.exists() and dest.stat().st_size == size:
        return "var"
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    have = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    for attempt in range(5):
        try:
            with urllib.request.urlopen(_req(base + _quote(remote), auth, headers=headers), timeout=120) as r:
                mode = "ab" if have and r.status == 206 else "wb"
                with open(part, mode) as f:
                    while chunk := r.read(1 << 20):
                        f.write(chunk)
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            print(f"    bağlantı koptu ({e}), yeniden deneniyor…", flush=True)
            time.sleep(5 * (attempt + 1))
            have = part.stat().st_size if part.exists() else 0
            headers = {"Range": f"bytes={have}-"} if have else {}
    else:
        return "HATA"
    part.replace(dest)
    return "indi"


def listing(be, date, units, refresh=False):
    """Ünite klasörlerinin dosya listesi. Bir kez sunucudan alınır, sonra diskten (data/blond/.liste_<tarih>.json)."""
    import json
    cache = OUT / f".liste_{date}.json"
    data = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() and not refresh else {}
    need = [k for k in units if f"medal-{k}" not in data]
    if need:
        top = be.listdir(f"{ROOT}/{date}")
        dirs = {k: unit_dir(top, k) for k in need}
        print(f"Sunucudan {len(need)} klasörün listesi alınıyor…", flush=True)

        def one(k):
            return k, (be.listdir(f"{ROOT}/{date}/{dirs[k]}") if dirs[k] else None), dirs[k]
        if isinstance(be, DAVBackend):
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(8) as ex:
                res = list(ex.map(one, need))
        else:
            res = [one(k) for k in need]
        for k, files, d in res:
            data[f"medal-{k}"] = {"dir": d, "files": files}
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(data), encoding="utf-8")
    return data


def gather(be, date, units, window, refresh=False):
    data = listing(be, date, units, refresh)
    todo = []
    for k in units:
        ent = data[f"medal-{k}"]
        if ent["dir"] is None:
            print(f"  medal-{k}: bu tarihte klasör yok, atlandı")
            continue
        d = ent["dir"]
        sel = select([tuple(f) for f in ent["files"]], window)
        todo += [(f"{ROOT}/{date}/{d}/{n}", OUT / date / d / n, s) for n, s in sel]
        print(f"  {d}: {len(sel)} dosya, {gb(sum(s for _, s in sel))}")
    return todo


def run(todo, be, yes, workers=1):
    total = sum(s for *_, s in todo)
    left = sum(s for _, p, s in todo if not (p.exists() and p.stat().st_size == s))
    print(f"Toplam {len(todo)} dosya, {gb(total)}; inecek {gb(left)}. Hedef: {OUT}")
    if not yes and input("İndirilsin mi? (e/h) ").strip().lower() not in ("e", "evet", "y"):
        return
    t0, done = time.time(), 0
    workers = workers if isinstance(be, DAVBackend) else 1      # FTP bağlantısı paylaşılamaz
    if workers > 1:
        print(f"Aynı anda {workers} dosya indiriliyor.")
    from concurrent.futures import ThreadPoolExecutor, as_completed
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(be.download, remote, dest, size): (dest, size) for remote, dest, size in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            dest, size = futs[fut]
            st = fut.result()
            done += size if st == "indi" else 0
            rate = done / max(time.time() - t0, 1e-6) / 1e6
            print(f"  [{i}/{len(todo)}] {st:4s} {dest.parent.name}/{dest.name[:40]}  ({rate:.1f} MB/s)", flush=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in ("deneme", "liste", *PLANS):
        print(__doc__)
        return
    cmd, yes = argv[0], "--evet" in argv
    password = argv[argv.index("--sifre") + 1] if "--sifre" in argv else TOKEN
    workers = int(argv[argv.index("--paralel") + 1]) if "--paralel" in argv else 1
    date = "2016-11-08" if cmd == "plan3" else "2017-03-14"
    refresh = "--yenile" in argv
    be = connect(date, password)
    if cmd == "deneme":
        top = be.listdir(f"{ROOT}/{date}")
        print("Bu tarihteki klasörler:", ", ".join(n for n, _, d in top if d))
        d = unit_dir(top, 1)
        files = [(n, s) for n, s, isdir in be.listdir(f"{ROOT}/{date}/{d}") if not isdir]
        n, s = min(files, key=lambda f: abs((file_minutes(f[0]) or 0) - 8 * 60))
        print(f"Örnek dosya: {n} ({gb(s)}); {d} klasöründe {len(files)} dosya, toplam {gb(sum(x for _, x in files))}")
        run([(f"{ROOT}/{date}/{d}/{n}", OUT / date / d / n, s)], be, True)
        return
    if cmd == "liste":
        top = be.listdir(f"{ROOT}/{date}")
        for n, _, d in top:
            if d:
                fs = [s for _, s, isdir in be.listdir(f"{ROOT}/{date}/{n}") if not isdir]
                print(f"  {n}: {len(fs)} dosya, {gb(sum(fs))}")
        return
    date, units, window = PLANS[cmd]
    run(gather(be, date, units, window, refresh), be, yes, workers)


if __name__ == "__main__":
    main()
