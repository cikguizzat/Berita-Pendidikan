"""Jana fail kalendar (.ics) bagi setiap Tarikh Penting yang sah: laman/tarikh.json -> laman/kalendar/*.ics.

Dijalankan oleh workflow sebelum laman diterbitkan. Nama fail mesti sepadan dengan failKalendar() dalam laman/app.js.
"""
import datetime as dt
import json
import pathlib
import re

LAMAN = pathlib.Path(__file__).resolve().parent.parent / "laman"
KUMPULAN = {"Kumpulan A": "Kedah, Kelantan dan Terengganu", "Kumpulan B": "negeri lain dan Wilayah Persekutuan"}


def nama_fail(t, x):
    return re.sub(r"[^a-z0-9]+", "-", f"{x['mula']} {t['tajuk']} {x.get('untuk', '')}".lower()).strip("-") + ".ics"


def _teks(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _lipat(baris):
    """RFC 5545: baris tidak melebihi 75 bait, tanpa memotong aksara."""
    keping, kini = [], ""
    for a in baris:
        if len((kini + a).encode()) > 74:
            keping.append(kini)
            kini = ""
        kini += a
    return "\r\n ".join(keping + [kini])


def ics(t, x):
    mula = dt.date.fromisoformat(x["mula"])
    tamat = dt.date.fromisoformat(x.get("tamat") or x["mula"])
    untuk = x.get("untuk", "")
    tajuk = t["tajuk"] + (f" ({untuk})" if untuk else "")
    butiran = [f"{untuk}: {KUMPULAN[untuk]}." if untuk in KUMPULAN else "", t.get("nota", ""),
               *(f"Sumber: {s['nama']} {s['url']}" for s in t["sumber"])]
    ingat = ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + _teks(tajuk)]
    baris = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Berita Pendidikan//Tarikh Penting//MS", "METHOD:PUBLISH",
             "BEGIN:VEVENT", f"UID:{nama_fail(t, x)[:-4]}@berita-pendidikan", f"DTSTAMP:{mula:%Y%m%d}T000000Z",
             f"DTSTART;VALUE=DATE:{mula:%Y%m%d}", f"DTEND;VALUE=DATE:{tamat + dt.timedelta(days=1):%Y%m%d}",
             "SUMMARY:" + _teks(tajuk), "DESCRIPTION:" + _teks("\n".join(b for b in butiran if b)), "TRANSP:TRANSPARENT",
             *ingat, "TRIGGER:-PT15H", "END:VALARM"]  # 9 pagi sehari sebelum bermula
    if tamat > mula:
        baris += [*ingat, "TRIGGER;RELATED=END:-PT15H", "END:VALARM"]  # 9 pagi pada hari terakhir
    return "\r\n".join(map(_lipat, baris + ["END:VEVENT", "END:VCALENDAR"])) + "\r\n"


def jana(senarai, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for t in senarai:
        for x in t["tempoh"] if t.get("sah") else ():
            (folder / nama_fail(t, x)).write_bytes(ics(t, x).encode())


if __name__ == "__main__":
    jana(json.loads((LAMAN / "tarikh.json").read_text()), LAMAN / "kalendar")
