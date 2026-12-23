"""Jejak isu dan cadangan tarikh, semuanya daripada berita yang sudah dikumpul."""
import datetime as dt
import re

MYT = dt.timezone(dt.timedelta(hours=8))
SEHARI = 2  # peristiwa portal yang dipaparkan bagi setiap hari dalam garis masa
BULAN = {n: i for i, ns in enumerate(("jan januari january", "feb februari february", "mac mar march", "apr april", "mei may",
                                      "jun june", "jul julai july", "ogos ogo aug august", "sep sept september",
                                      "okt oktober oct october", "nov november", "dis disember dec december"), 1) for n in ns.split()}
TARIKH = re.compile(r"\b(\d{1,2}) (" + "|".join(sorted(BULAN, key=len, reverse=True)) + r")\b(?: (20\d\d))?", re.I)
TINDAKAN = re.compile(r"mula|dibuka|ditutup|tutup|tarikh|permohonan|mohon|semakan|pendaftaran|daftar|berlangsung|disalur|diumum|"
                      r"jadual|begin|start|open|clos|deadline|appl|regist", re.I)
MAHKAMAH = re.compile(r"mahkamah|sebutan|jamin|didakwa|tuduh|court|bail|charge|direman", re.I)


def _masa(b):
    m = b["masa"]
    return m if isinstance(m, dt.datetime) else dt.datetime.fromisoformat(m.replace("Z", "+00:00"))


def _hari(b):
    return _masa(b).astimezone(MYT).date().isoformat()


def _ringkas(b):
    return {k: b[k] for k in ("tajuk", "url", "sumber", "bahasa")}


def _satu_portal(g, wakil):
    ada, lain = {wakil["sumber"]}, []
    for b in g:
        if b["sumber"] not in ada:
            ada.add(b["sumber"])
            lain.append(_ringkas(b))
    return lain


def tentang(isu, b):
    return not b.get("luar") and all(re.search(c, b["tajuk"], re.I) for c in isu["mesti"])


def jejak(berita, senarai):
    """Garis masa setiap isu, terbaharu dahulu: kenyataan KPM dan peristiwa yang paling banyak dilaporkan setiap hari."""
    hasil = []
    for isu in senarai:
        url, padan = set(), []
        for b in [b for b in berita if tentang(isu, b)] + isu.get("tambah", []):
            if b["url"] not in url:
                url.add(b["url"])
                padan.append(b)
        laporan = [b for b in padan if b.get("jenis") != "rencana"]
        if not laporan:
            continue
        kumpulan = {}
        for b in sorted(laporan, key=_masa):
            kumpulan.setdefault(b.get("kumpulan") or b["url"], []).append(b)
        hari = {}
        for g in kumpulan.values():
            hari.setdefault(_hari(g[0]), []).append(g)  # tarikh laporan pertama
        garis = []
        for h in sorted(hari, reverse=True):
            rasmi = [g for g in hari[h] if g[0]["sumber"] == "kpm"]
            portal = sorted((g for g in hari[h] if g[0]["sumber"] != "kpm"), key=lambda g: -len({b["sumber"] for b in g}))
            peristiwa = []
            for g in rasmi + portal[:SEHARI]:
                w = next((b for b in g if b.get("utama")), g[0])
                peristiwa.append({**_ringkas(w), "lain": _satu_portal(g, w)})
            garis.append({"tarikh": h, "peristiwa": peristiwa, "lagi": sum(map(len, portal[SEHARI:]))})
        hasil.append({"id": isu["id"], "tajuk": isu["tajuk"], "terang": isu["terang"], "laporan": len(laporan),
                      "portal": len({b["sumber"] for b in laporan}), "hari": garis,
                      "rencana": [{**_ringkas(b), "tarikh": _hari(b), **({"penulis": b["penulis"]} if b.get("penulis") else {})}
                                  for b in sorted(padan, key=_masa, reverse=True) if b.get("jenis") == "rencana"][:5]})
    return hasil


def cadangan_tarikh(berita, sekarang, maks=20):
    """Tarikh akan datang yang disebut dalam berita, untuk disemak pengurus sebelum dimasukkan ke laman/tarikh.json."""
    ini, hasil = sekarang.astimezone(MYT).date(), {}
    for b in berita:
        teks = b["tajuk"] + " " + b.get("ringkasan", "")
        if b.get("luar") or b.get("jenis") == "rencana" or MAHKAMAH.search(teks) or not TINDAKAN.search(teks):
            continue
        for h, bln, thn in TARIKH.findall(teks):
            try:
                t = dt.date(int(thn or ini.year), BULAN[bln.lower()], int(h))
                if not thn and (ini - t).days > 180:  # "10 Januari" yang disebut pada bulan Disember
                    t = t.replace(year=t.year + 1)
            except ValueError:
                continue
            if 0 < (t - ini).days <= 365:
                hasil.setdefault((t.isoformat(), b.get("kumpulan") or b["id"]), {**_ringkas(b), "tarikh": t.isoformat()})
    return [hasil[k] for k in sorted(hasil)][:maks]
