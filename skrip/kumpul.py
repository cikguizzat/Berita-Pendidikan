"""Kumpul berita pendidikan daripada sumber sahih dan tulis laman/data/berita.json.

Hanya guna pustaka standard Python. Jalankan: python3 skrip/kumpul.py
"""
import concurrent.futures as cf
import datetime as dt
import email.utils
import hashlib
import html
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from artikel import Pembaca
from isu import cadangan_tarikh, jejak
from jenis import rencana, seksyen_rencana
from kumpulan import gabungan_ragu, isu_utama, kaitkan_kpm, kumpulkan, samakan_lokasi
from lokasi import dari_bahagian, dari_malaysia, luar_negara
from tapisan import (BUKAN_ISU_LUAR, ISU_LUAR, KAITAN_PERANG, KATEGORI, PERANG, TIADA_SOKONGAN, bahasa, hiburan,
                     nilai)

AKAR = pathlib.Path(__file__).resolve().parent.parent
FAIL_SUMBER = AKAR / "skrip" / "sumber.json"
FAIL_PILIHAN = AKAR / "skrip" / "rencana_pilihan.json"
FAIL_ISU = AKAR / "skrip" / "isu.json"
FAIL_DATA = AKAR / "laman" / "data" / "berita.json"
FAIL_KANDUNGAN = AKAR / "data" / "kandungan.json"  # cap kata kunci artikel; tidak diterbitkan di laman
DIR_ARKIB = AKAR / "laman" / "data" / "arkib"
SIMPAN_HARI = 30  # paparan utama; berita lebih lama kekal dalam arkib bulanan
MASA_BACA = 240  # saat setiap larian untuk membaca artikel; bakinya disambung pada larian berikutnya
ISI_HARI, ISI_BIL = 4, 10  # artikel lama tanpa kata kunci: dibaca semula sedikit demi sedikit (hari, bilangan setiap sumber)
SIMPAN_DITOLAK = 14  # hari; untuk semakan sahaja
MAKS_BAIT = 5_000_000
UTC = dt.timezone.utc
MYT = dt.timezone(dt.timedelta(hours=8))
BULAN = {b: i for i, b in enumerate("jan feb mac apr mei jun jul ogo sep okt nov dis".split(), 1)}
# Halaman tag, arkib dan seksyen yang kadangkala muncul dalam Google News.
BUKAN_ARTIKEL = re.compile(r"\barchives?\b(?: - page .*)?$|^portal rasmi", re.I)
EJEN = "Mozilla/5.0 (compatible; BeritaPendidikanBot/1.0)"


def ambil(url):
    try:
        return _ambil(url)
    except (urllib.error.URLError, TimeoutError):  # termasuk 429 dan 5xx: cuba sekali lagi
        time.sleep(5)
        return _ambil(url)


def _ambil(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": EJEN, "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read(MAKS_BAIT + 1)
    if len(data) > MAKS_BAIT:
        raise ValueError("suapan terlalu besar")
    return data


def bersih(teks, had=None):
    teks = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(teks or "")))
    teks = re.sub(r"\s+", " ", teks).strip()
    if had and len(teks) > had:
        teks = teks[:had].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"
    return teks


def masa(teks):
    if not teks:
        return None
    try:
        t = email.utils.parsedate_to_datetime(teks.strip())
    except (ValueError, TypeError):
        try:
            t = dt.datetime.fromisoformat(teks.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    return (t if t.tzinfo else t.replace(tzinfo=UTC)).astimezone(UTC)


def url_selamat(url):
    url = (url or "").strip()
    p = urllib.parse.urlsplit(url)
    if p.scheme == "http":
        url = "https" + url[4:]
    url = re.sub(r"[?&]utm_[^#]*$", "", url)
    return url if p.scheme in ("http", "https") and p.hostname else None


def padan_domain(url, sumber):
    hos = (urllib.parse.urlsplit(url or "").hostname or "").lower()
    for s in sumber:
        if any(hos == d or hos.endswith("." + d) for d in s["domain"]):
            return s
    return None


def _tag(el):
    return el.tag.rsplit("}", 1)[-1].lower()


# Aksara kawalan yang tidak dibenarkan dalam XML, termasuk yang ditulis sebagai rujukan nombor.
BUKAN_XML = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
RUJUKAN_ROSAK = re.compile(r"&#(?:0*(?:[0-8]|1[1-24-9]|2\d|3[01])|x0*(?:[0-8bcef]|1[0-9a-f]));", re.I)
AMPERSAN = re.compile(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);)", re.I)


def baca_xml(data):
    """Pulangkan semua elemen suapan. Suapan yang rosak dibaiki dan dibaca satu berita demi satu berita."""
    try:
        return list(ET.fromstring(data).iter())
    except ET.ParseError:
        teks = BUKAN_XML.sub("", data.decode("utf-8", "replace"))
        # Kandungan CDATA dibiarkan kerana "&" sah di dalamnya.
        teks = "".join(b if b.startswith("<![CDATA[") else AMPERSAN.sub("&amp;", RUJUKAN_ROSAK.sub("", b))
                       for b in re.split(r"(<!\[CDATA\[.*?\]\]>)", teks, flags=re.S))
        akar = re.search(r"<(rss|rdf:RDF)\b[^>]*>", teks)
        hasil = []
        for m in re.finditer(r"<item\b.*?</item>", teks, re.S) if akar else ():
            try:
                hasil += ET.fromstring(f"{akar[0]}{m[0]}</{akar[1]}>").iter()
            except ET.ParseError:  # hanya berita ini yang ditinggalkan
                continue
        if not hasil:
            raise
        return hasil


def hurai(data, sumber, tetap=None, tanda=""):
    """Hurai RSS. `tetap` = sumber suapan terus; None = Google News (sumber dibaca daripada <source>).

    `tanda` = "luar" atau "rencana": suapan ini hanya melabel berita bahagian itu, tidak menambah berita.
    """
    hasil = []
    for item in baca_xml(data):
        if _tag(item) != "item":
            continue
        m = {}
        for anak in item:
            m.setdefault(_tag(anak), anak)
        teks = lambda k: (m[k].text or "") if k in m else ""
        tajuk, pautan, ringkasan = bersih(teks("title")), url_selamat(teks("link")), ""
        if tetap:
            # Suapan terus mesti memaut ke domain sumber itu sendiri.
            s = tetap if padan_domain(pautan, [tetap]) else None
            ringkasan = bersih(teks("description"), 220)
        else:
            s = padan_domain(m["source"].get("url") if "source" in m else "", sumber)
            tajuk = re.sub(r"\s+[-|–]\s+" + re.escape(bersih(teks("source"))) + r"$", "", tajuk)
            tajuk = re.sub(r"\s*\|\s*Sinar \w+$", "", tajuk)
            if s and not artikel(tajuk, s):
                continue
        t = masa(teks("pubdate") or teks("date"))
        kategori = [a.text or "" for a in item if _tag(a) == "category"]
        if t and tetap:
            t += dt.timedelta(hours=tetap.get("anjakan_jam", 0))
        if s and tajuk and pautan and t:
            if re.search(r" - Page \d+$", tajuk):  # halaman indeks, bukan berita
                continue
            hasil.append({"tajuk": tajuk, "url": pautan, "sumber": s["id"], "ringkasan": ringkasan,
                          "masa": t, "terus": bool(tetap), "tanda_sahaja": bool(tanda),
                          "hiburan": hiburan(pautan, kategori),
                          "bahagian_luar": tanda == "luar" or dari_bahagian(pautan, kategori),
                          "seksyen_rencana": "bahagian rencana" if tanda == "rencana" else seksyen_rencana(kategori)})
    return hasil


def hurai_kpm(data, s):
    """Pengumuman, kenyataan media, surat siaran dan berita di laman utama moe.gov.my.

    Bahagian lain (contohnya ucapan orang awam) sengaja tidak dibaca. Laman ini memberi tarikh tanpa jam.
    """
    h = data.decode("utf-8", "replace")
    blok = [re.split(r"</p>", b, maxsplit=1)[0] for b in re.split(r'<div class="tab-post item', h)[1:]]
    blok += [m[0] for m in re.finditer(r'<a href="[^"]+" splwpk-news=.*?</a>', h, re.S)]
    hasil = []
    for b in blok:
        a = re.search(r'<a href="([^"]+)"', b)
        teks = bersih(b[a.start():]) if a else ""
        t = re.search(r"(\d{1,2}) ([A-Z][a-z]{2}) (20\d\d)$", teks)
        if not t or t[2].lower() not in BULAN:
            continue
        tajuk = re.sub(r"\s*\bPENTING$", "", teks[:t.start()].strip()).replace("...", "…")
        pautan = url_selamat(urllib.parse.urljoin("https://www.moe.gov.my/", a[1]))
        if tajuk and padan_domain(pautan, [s]):
            hasil.append({"tajuk": tajuk, "url": pautan, "sumber": s["id"], "ringkasan": "", "terus": True,
                          "masa": dt.datetime(int(t[3]), BULAN[t[2].lower()], int(t[1]), tzinfo=MYT).astimezone(UTC),
                          "tanpa_jam": True})
    if not hasil:
        raise ValueError("struktur laman KPM mungkin telah berubah")
    return hasil


def huruf_besar(tajuk):
    kata = [k for k in re.findall(r"[^\W\d_]+", tajuk) if len(k) > 3]
    return len(kata) >= 4 and sum(k[0].isupper() for k in kata) / len(kata) > 0.9


def artikel(tajuk, s):
    if BUKAN_ARTIKEL.search(tajuk) or len(tajuk.split()) < 4:
        return False
    return not (s.get("tolak_huruf_besar") and huruf_besar(tajuk))


def kunci(tajuk):
    return " ".join(re.findall(r"\w+", tajuk.lower()))


def asal_luar(b, manual=False):
    """Bukti berita ini berlaku di luar negara: "bahagian", "isi" atau "tajuk"; None bagi berita Malaysia."""
    if b["sumber"] in ("kpm", "kpt"):
        return None
    if b.get("bahagian_luar") or manual:
        return "bahagian"
    if b.get("lokasi"):  # isi artikel sudah dibaca dan memberi jawapan
        if b["lokasi"] != "luar" or dari_malaysia(b["ringkasan"]):
            return None
        # Rencana tempatan sering memetik kajian luar negara: tajuk atau ringkasannya mesti turut menyebut tempat asing.
        if b.get("jenis") == "rencana" and not (luar_negara(b["tajuk"], b["ringkasan"], b["url"]) or luar_negara(b["ringkasan"])):
            return None
        return "isi"
    return "tajuk" if luar_negara(b["tajuk"], b["ringkasan"], b["url"]) else None


def gabung(calon, sekarang, luar_manual=(), terima_manual=(), ditolak=None, buang_manual=(), tapis_luar=True):
    """Tapis, buang berita berulang dan lama, susun terkini dahulu.

    Berita longgar yang gagal tapisan ditambah ke senarai `ditolak` (jika diberi) bersama sebabnya.
    """
    terima, buang = {kunci(t) for t in terima_manual}, {kunci(t) for t in buang_manual}
    # Salinan dengan awalan atau akhiran, contohnya "[VIDEO] ...", turut dibuang. Tajuk pendek terlalu umum untuk ini.
    salinan = [x for x in buang if len(x.split()) >= 6]
    had = sekarang - dt.timedelta(days=SIMPAN_HARI)
    diterima, ikut_tajuk, ikut_url, set_sumber = [], set(), set(), {}
    # Satu salinan dalam bahagian luar negara sudah memadai untuk semua salinan bertajuk sama.
    luar = {kunci(b["tajuk"]) for b in calon if b.get("bahagian_luar")} | {kunci(t) for t in luar_manual}
    manual = {kunci(t) for t in luar_manual}
    pendapat = {kunci(b["tajuk"]): b["seksyen_rencana"] for b in calon if b.get("seksyen_rencana")}

    def tolak(b, k, sebab):
        if ditolak is not None and b["masa"] >= sekarang - dt.timedelta(days=SIMPAN_DITOLAK):
            ikut_tajuk.add(k)
            ditolak.append({**b, "sebab": sebab})

    # Artikel yang sudah dibaca, kemudian pautan terus, diutamakan berbanding pautan Google News.
    for b in sorted(calon, key=lambda b: (not b.get("disemak"), not b["terus"], b["masa"])):
        b["masa"] = min(b["masa"], sekarang)
        k = kunci(b["tajuk"])
        if b.get("tanda_sahaja"):  # carian bahagian luar negara hanya melabel, tidak menambah berita
            continue
        if b["masa"] < had or k in ikut_tajuk or b["url"] in ikut_url:
            continue
        kat, sebab = nilai(b["tajuk"], b["ringkasan"], k in terima)
        if sebab == TIADA_SOKONGAN and b.get("isi_sokong"):  # isi artikel membuktikan kaitan dengan pendidikan
            kat, sebab = nilai(b["tajuk"], b["ringkasan"], True)
        if k in buang or any(f" {x} " in f" {k} " for x in salinan):
            kat, sebab = None, "dibuang oleh pengurus"
        elif k not in terima and (b.get("hiburan") or hiburan(b["url"])):
            kat, sebab = None, "bahagian hiburan" if kat or sebab else None
        elif b["sumber"] == "kpm":  # laman rasmi: sentiasa diterima
            kat = ["kementerian"] + [k for k in kat or [] if k != "kementerian"]
        if kat is None:
            if sebab:
                tolak(b, k, sebab)
            continue
        b = {**b, "bahagian_luar": k in luar, "seksyen_rencana": pendapat.get(k)}
        b["jenis"] = "kpm" if b["sumber"] == "kpm" else "rencana" if rencana(b) else "berita"
        b["luar"] = asal_luar(b, k in manual)
        if tapis_luar and b["luar"] and b["jenis"] == "berita" and k not in terima and not ISU_LUAR.search(b["tajuk"]):
            tolak(b, k, BUKAN_ISU_LUAR)
            continue
        if b["luar"] and k not in terima and PERANG.search(b["tajuk"]) and not KAITAN_PERANG.search(f"{b['tajuk']} {b['ringkasan']}"):
            tolak(b, k, "serangan perang di luar negara")
            continue
        kata = set(k.split())
        lama = set_sumber.setdefault(b["sumber"], [])
        if any(len(kata & x) / len(kata | x) >= 0.85 for x in lama):
            continue
        lama.append(kata)
        ikut_tajuk.add(k)
        ikut_url.add(b["url"])
        diterima.append({**b, "kategori": kat})
    return sorted(diterima, key=lambda b: b["masa"], reverse=True)


def simpan_arkib(berita, sekarang, direktori):
    """Simpan setiap berita dalam fail bulannya (waktu Malaysia) dan pulangkan indeks bulan, terbaharu dahulu.

    Berita yang masih dalam tempoh paparan utama sentiasa mengikut `berita`, supaya pembetulan label dan
    tapisan turut masuk ke arkib. Berita yang lebih lama tidak lagi diubah.
    """
    had = sekarang - dt.timedelta(days=SIMPAN_HARI)
    bulanan = {}
    for b in berita:
        bulanan.setdefault(masa(b["masa"]).astimezone(MYT).strftime("%Y-%m"), []).append(b)
    direktori.mkdir(parents=True, exist_ok=True)
    fail = {f.stem: f for f in direktori.glob("????-??.json")}
    indeks = []
    for bulan in sorted(set(bulanan) | set(fail), reverse=True):
        f = direktori / f"{bulan}.json"
        asal = f.read_text("utf-8") if f.exists() else ""
        baharu = bulanan.get(bulan, [])
        ada = {kunci(b["tajuk"]) for b in baharu}
        lama = [b for b in (json.loads(asal)["berita"] if asal else [])
                if masa(b["masa"]) < had and kunci(b["tajuk"]) not in ada]
        semua = sorted(baharu + lama, key=lambda b: b["masa"], reverse=True)
        teks = json.dumps({"bulan": bulan, "berita": semua}, ensure_ascii=False, indent=1) + "\n"
        if teks != asal:
            f.write_text(teks, "utf-8")
        if semua:
            indeks.append({"bulan": bulan, "bil": len({b.get("kumpulan") or b["id"] for b in semua})})
    return indeks


def id_berita(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def perlu_kandungan(berita, sekarang):
    """Artikel terbaharu yang sudah dibaca sebelum kata kunci disimpan, beberapa setiap sumber supaya portal tidak terbeban."""
    bil, hasil = {}, []
    for b in berita:
        if b.get("disemak") and "kandungan" not in b and b["jenis"] == "berita" and sekarang - b["masa"] <= dt.timedelta(days=ISI_HARI):
            bil[b["sumber"]] = bil.get(b["sumber"], 0) + 1
            if bil[b["sumber"]] <= ISI_BIL:
                hasil.append(b)
    return hasil


GELARAN = re.compile(r"^(?:(?:associate professor|professor|assoc|prof|dr|ts|madya|datuk|datin|dato|seri)\b[.' ]*)+")


def penulis_pilihan(nama, senarai):
    """Padankan nama penulis pada halaman artikel dengan senarai penulis pilihan (gelaran diabaikan)."""
    ringkas = lambda n: GELARAN.sub("", " ".join(n.lower().split()).strip(" .*")).strip()
    ada = {ringkas(n) for n in nama or ()}
    return next((p for p in senarai if ringkas(p) in ada), None)


def tambah_pilihan(berita, pilihan):
    """Tambah tulisan pilihan yang kekal dalam tab Rencana walaupun lebih lama daripada tempoh paparan."""
    ada = {b["url"] for b in berita} | {kunci(b["tajuk"]) for b in berita}
    baharu = [{"id": hashlib.sha1(p["url"].encode()).hexdigest()[:12], **p, "bahasa": bahasa(p["tajuk"], "ms"), "jenis": "rencana",
               "kategori": nilai(p["tajuk"], "", True)[0], "disemak": True}
              for p in pilihan if p["url"] not in ada and kunci(p["tajuk"]) not in ada]
    return sorted(berita + baharu, key=lambda b: b["masa"], reverse=True)


def senarai_suapan(konfig):
    for s in konfig["sumber"]:
        for url in s.get("rss", []):
            yield "Suapan " + s["nama"], url, s
        if "laman" in s:
            yield "Laman " + s["nama"], s["laman"], s
    # Satu carian bagi setiap sumber dan kumpulan kata kunci, dihadkan kepada domain sumber.
    for s in konfig["sumber"]:
        if s.get("google") is False:
            continue
        tapak = " OR ".join("site:" + d for d in s["domain"])
        for i, c in enumerate(konfig["carian"][s["bahasa"]], 1):
            yield f"Google News {s['nama']} {i}", google(c, tapak, konfig["tempoh"], s["bahasa"]), None
    for tanda in ("luar", "rencana"):
        for tapak, bhs in konfig["carian_" + tanda]:
            c = ("students OR schools OR teachers OR university OR education" if bhs == "en"
                 else "pelajar OR murid OR sekolah OR guru OR universiti OR pendidikan")
            yield f"Tanda {tanda} {tapak}", google(c, "site:" + tapak, konfig["tempoh"], bhs), None
    # Topik yang jarang muncul (JPN, PPD): cari di semua media sekali gus, 30 hari ke belakang.
    semua = " OR ".join("site:" + d for s in konfig["sumber"] if s.get("google") is not False for d in s["domain"])
    for c, tapak, bhs in konfig.get("carian_penulis", ()):
        yield f"Google News penulis {tapak}", google(c, tapak, f"{SIMPAN_HARI}d", bhs), None
    # Berita pilihan pengurus yang tidak mengandungi kata kunci biasa: cari dengan tajuknya.
    for tajuk, tapak, bhs in konfig.get("carian_tajuk", ()):
        yield f"Google News tajuk {tapak}", google(f'intitle:"{tajuk}"', tapak, f"{SIMPAN_HARI}d", bhs), None
    for i, c in enumerate(konfig["carian_khas"], 1):
        yield f"Google News khas {i}", google(c, semua, f"{SIMPAN_HARI}d", "ms"), None


def google(c, tapak, tempoh, bahasa):
    hl, ceid = ("ms", "MY:ms") if bahasa == "ms" else ("en-MY", "MY:en")
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        # Google tidak menyokong laluan ("site:domain/bahagian") di dalam kurungan.
        {"q": f"({c}) {f'({tapak})' if ' OR ' in tapak else tapak} when:{tempoh}", "hl": hl, "gl": "MY", "ceid": ceid})


def iso(t):
    return t.isoformat().replace("+00:00", "Z")


def main():
    konfig = json.loads(FAIL_SUMBER.read_text("utf-8"))
    sumber = konfig["sumber"]
    sah = {s["id"]: s for s in sumber}
    sekarang = dt.datetime.now(UTC).replace(microsecond=0)

    def proses(kerja):
        nama, url, tetap = kerja
        try:
            data = ambil(url)
            if tetap and url == tetap.get("laman"):
                return nama, hurai_kpm(data, tetap), None
            return nama, hurai(data, sumber, tetap, nama.split()[1] if nama.startswith("Tanda ") else ""), None
        except Exception as e:  # satu sumber gagal tidak boleh menghentikan yang lain
            return nama, [], f"{type(e).__name__}: {e}"

    calon, berjaya, gagal = [], 0, []
    with cf.ThreadPoolExecutor(4) as ex:
        for nama, item, ralat in ex.map(proses, senarai_suapan(konfig)):
            print(f"{'GAGAL' if ralat else 'OK':5} {nama}: {ralat or len(item)}")
            calon += item
            if ralat:
                gagal.append(nama)
            else:
                berjaya += 1
    if not calon:
        # Jangan tanda sebagai "dikemas kini" jika tiada apa-apa diterima.
        print("Tiada berita diterima daripada mana-mana sumber; data lama dikekalkan.", file=sys.stderr)
        return 1

    if FAIL_DATA.exists():
        lama = json.loads(FAIL_DATA.read_text("utf-8"))
        kandungan = json.loads(FAIL_KANDUNGAN.read_text("utf-8")) if FAIL_KANDUNGAN.exists() else {}
        # Berita yang ditolak dinilai semula setiap kali, supaya pembetulan peraturan terus berkesan.
        for b in lama["berita"] + lama.get("ditolak", []):
            if b["sumber"] in sah:
                calon.append({**b, "masa": masa(b["masa"]),
                              "terus": "news.google.com" not in b["url"],
                              **({"kandungan": kandungan[i].split()} if (i := id_berita(b["url"])) in kandungan else {}),
                              "bahagian_luar": b.get("luar") == "bahagian"})

    ditolak, manual = [], (konfig["luar_manual"], konfig.get("terima_manual", ()))
    buang = konfig.get("buang_manual", ()), konfig.get("tapis_luar", True)
    diterima = gabung(calon, sekarang, *manual, ditolak, *buang)
    # Baca artikel yang belum disemak, kemudian nilai semula dengan maklumat daripada isinya.
    belum = [b for b in diterima if not (b.get("disemak") and "isi_sokong" in b) and sah[b["sumber"]].get("baca", True)]
    belum += [b for b in ditolak if b["sebab"] == TIADA_SOKONGAN and "isi_sokong" not in b
              and sah[b["sumber"]].get("baca", True)]
    # Lokasi yang diteka daripada tajuk sahaja mungkin salah: baca artikelnya sebelum memutuskan.
    belum += [b for b in ditolak if b["sebab"] == BUKAN_ISU_LUAR and not b.get("disemak") and sah[b["sumber"]].get("baca", True)]
    belum += perlu_kandungan([b for b in diterima if sah[b["sumber"]].get("baca", True) and b not in belum], sekarang)
    Pembaca(ambil).baca(belum, sah, MASA_BACA)
    for b in belum:
        b["ringkasan"] = bersih(b["ringkasan"], 220)
        if p := penulis_pilihan(b.get("penulis_halaman"), konfig.get("penulis_pilihan", ())):
            b["penulis"] = p
        b["seksyen_rencana"] = b.get("seksyen_rencana") or seksyen_rencana(b.get("seksyen"))
        b["hiburan"] = b.get("hiburan") or hiburan(b["url"], b.get("seksyen"))
        b["bahagian_luar"] = b["bahagian_luar"] or dari_bahagian(b["url"], b.get("seksyen", ()))
    semua, ditolak = diterima + ditolak, []
    diterima = gabung(semua, sekarang, *manual, ditolak, *buang)
    berita = [{
        "id": id_berita(b["url"]),
        "tajuk": b["tajuk"], "url": b["url"], "sumber": b["sumber"],
        "masa": b["masa"],
        "ringkasan": b["ringkasan"],
        "bahasa": bahasa(b["tajuk"], sah[b["sumber"]]["bahasa"]),
        "kategori": b["kategori"],
        "jenis": b["jenis"],
        # "bahagian" kekal pada larian berikutnya; yang lain dinilai semula setiap kali.
        **({"luar": b["luar"]} if b["luar"] else {}),
        **({"penulis": b["penulis"]} if b.get("penulis") else {}),
        **({"disemak": True} if b.get("disemak") else {}),
        **({"isi_sokong": b["isi_sokong"]} if "isi_sokong" in b else {}),
        **({"lokasi": b["lokasi"]} if b.get("lokasi") else {}),
        **({"seksyen_rencana": b["seksyen_rencana"]} if b.get("seksyen_rencana") else {}),
        **({"tanpa_jam": True} if b.get("tanpa_jam") else {}),
        **({"kandungan": b["kandungan"]} if "kandungan" in b else {}),
    } for b in diterima]
    samakan_lokasi(berita)
    kaitkan_kpm(berita)
    kumpulkan(berita, konfig.get("gabung_manual", ()), konfig.get("pisah_manual", ()))
    ragu = gabungan_ragu(berita, konfig.get("gabung_manual", ()))
    FAIL_KANDUNGAN.parent.mkdir(exist_ok=True)
    FAIL_KANDUNGAN.write_text(json.dumps({b["id"]: " ".join(b.pop("kandungan")) for b in sorted(berita, key=lambda b: b["id"])
                                          if "kandungan" in b}, indent=0) + "\n", "utf-8")
    isu = isu_utama(berita, sekarang)
    for b in berita:
        b["masa"] = iso(b["masa"])
    ditolak = [{"tajuk": b["tajuk"], "url": b["url"], "sumber": b["sumber"], "masa": iso(b["masa"]),
                "ringkasan": b["ringkasan"], "sebab": b["sebab"],
                **({"luar": "bahagian"} if b.get("bahagian_luar") else {}),
                **{k: b[k] for k in ("disemak", "hiburan", "isi_sokong", "lokasi", "seksyen_rencana", "penulis") if b.get(k) is not None}}
               for b in sorted(ditolak, key=lambda b: b["masa"], reverse=True)]

    FAIL_DATA.parent.mkdir(parents=True, exist_ok=True)
    arkib = simpan_arkib(berita, sekarang, DIR_ARKIB)
    berita = tambah_pilihan(berita, json.loads(FAIL_PILIHAN.read_text("utf-8")))
    senarai_isu = json.loads(FAIL_ISU.read_text("utf-8"))
    # Garis masa isu dibina daripada arkib juga, supaya permulaan isu tidak hilang selepas 30 hari.
    lama = [b for f in sorted(DIR_ARKIB.glob("????-??.json")) for b in json.loads(f.read_text("utf-8"))["berita"]]
    FAIL_DATA.write_text(json.dumps({
        "dikemaskini": iso(sekarang),
        "suapan": {"berjaya": berjaya, "gagal": gagal},
        "sumber": [{"id": s["id"], "nama": s["nama"]} for s in sumber],
        "kategori": [{"id": k, "nama": n} for k, n, _ in KATEGORI],
        "arkib": arkib,
        "isu": isu,
        "jejak": jejak(berita + lama, senarai_isu),
        "gabungan_ragu": ragu,
        "cadangan_tarikh": cadangan_tarikh(berita, sekarang),
        "berita": berita,
        "ditolak": ditolak,
    }, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(berita)} berita disimpan ({sum(bool(b.get('disemak')) for b in berita)} dibaca), {len(ditolak)} ditapis keluar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
