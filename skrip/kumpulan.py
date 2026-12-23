"""Kumpulkan laporan pelbagai portal tentang berita yang sama."""
import datetime as dt
import math
import re
from collections import Counter

JURANG = dt.timedelta(hours=48)
HAD = 0.5
ABAI = set("""dan yang di ke untuk dengan pada dari daripada kepada dalam ini itu oleh bagi telah akan jadi adalah
kes seorang setiap masing kata katanya the and of to in for with on at is are by from as says said a an over after
each watch updated video berita terkini""".split())
SAMA = {"tiga": "3", "three": "3", "dua": "2", "two": "2", "empat": "4", "four": "4", "lima": "5", "five": "5",
        "enam": "6", "six": "6", "disember": "dis", "december": "dec", "januari": "jan", "january": "jan",
        "dibenarkan": "benar", "dibenar": "benar", "benarkan": "benar", "diikat": "ikat", "teachers": "teacher",
        "students": "student", "schools": "school", "pelajar": "murid"}


def kata(tajuk):
    t = re.sub(r"(?<=\d)[,.](?=\d)", "", tajuk.lower())
    return {SAMA.get(k, k) for k in re.findall(r"\w+", t) if k not in ABAI and (len(k) > 1 or k.isdigit())}


def kumpulkan(berita):
    """Tambah b["kumpulan"] = id laporan terbaharu bagi berita yang dilaporkan lebih daripada sekali.

    Tajuk dibanding mengikut perkataan, jadi laporan BM dan Inggeris kekal berasingan. Setiap laporan mesti
    menyerupai SEMUA ahli kumpulan, supaya dua perkembangan berlainan tidak bercantum secara berantai.
    """
    set_kata = [kata(b["tajuk"]) for b in berita]
    kerap = Counter(k for s in set_kata for k in s)
    berat = {k: math.log(1 + len(berita) / n) for k, n in kerap.items()}

    def jumlah(s):
        return sum(berat[k] for k in s)

    def sama(i, j):
        a, b = set_kata[i], set_kata[j]
        if berita[i]["bahasa"] != berita[j]["bahasa"] or abs(berita[i]["masa"] - berita[j]["masa"]) > JURANG:
            return 0
        if "kpm" in (berita[i]["sumber"], berita[j]["sumber"]):  # setiap surat siaran KPM berdiri sendiri
            return 0
        if len(a & b) < 3:
            return 0
        return 2 * jumlah(a & b) / (jumlah(a) + jumlah(b))

    kumpulan = [[i] for i in range(len(berita))]
    skor = {(i, j): x for i in range(len(berita)) for j in range(i + 1, len(berita)) if (x := sama(i, j)) >= HAD}
    milik = {i: g for i, g in enumerate(kumpulan)}
    for (i, j), _ in sorted(skor.items(), key=lambda x: -x[1]):
        a, b = milik[i], milik[j]
        if a is not b and all((min(x, y), max(x, y)) in skor for x in a for y in b):
            a += b
            for x in b:
                milik[x] = a
    for b in berita:
        b.pop("kumpulan", None)
    for g in {id(g): g for g in milik.values()}.values():
        if len(g) > 1:
            utama = max(g, key=lambda i: berita[i]["masa"])
            for i in g:
                berita[i]["kumpulan"] = berita[utama]["id"]
    return berita
