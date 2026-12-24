"""Cari pautan asal bagi berita Google News dan baca artikel untuk mengesahkan lokasi serta jenisnya.

Hanya petikan pendek dan cap kata kunci (untuk menggabungkan laporan yang sama) disimpan. Peraturan robots.txt setiap laman dipatuhi, dan setiap laman dibaca satu demi satu.
The Star tidak dibaca ("baca": false): terma lamannya melarang pengambilan kandungan secara automatik.
"""
import concurrent.futures as cf
import html
import json
import re
import time
import urllib.parse
import urllib.robotparser

from kumpulan import kata_kunci
from lokasi import lokasi_isi
from tapisan import isi_sokong

EJEN_ROBOT = "BeritaPendidikanBot"
JEDA = 1.0  # saat antara dua permintaan ke laman yang sama


def slug(teks):
    return re.sub(r"[\W_]+", "", re.sub(r"&?#?0?39;?|['’‘]", "", teks.lower()))


def slug_url(url):
    bahagian = [b for b in urllib.parse.urlsplit(url).path.split("/") if b and not b.isdigit()]
    return slug(re.sub(r"039", "", bahagian[-1])) if bahagian else ""


def peta_pautan(data, asas):
    """Pulangkan {slug tajuk: url} daripada sitemap, sitemap berita atau halaman senarai artikel."""
    h = data.decode("utf-8", "replace")
    peta = {}
    if "<urlset" in h[:1500]:
        for blok in re.findall(r"<url>(.*?)</url>", h, re.S):
            u = re.search(r"<loc>\s*(.*?)\s*</loc>", blok, re.S)
            if not u:
                continue
            u = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", u[1])).strip()
            t = re.search(r"<news:title>(.*?)</news:title>", blok, re.S)
            if t:
                peta[slug(html.unescape(html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", t[1]))))] = u
            peta[slug_url(u)] = u
    else:
        for u in re.findall(r'href="([^"]+)"', h):
            if re.search(r"/article/\d+/|/20\d\d/\d\d/|/senarai-artikel/", u):
                u = urllib.parse.urljoin(asas, html.unescape(u)).split("?")[0]
                peta[slug_url(u)] = u
    return {k: v for k, v in peta.items() if len(k) >= 12 and v.startswith("https://")}


def cari(tajuk, peta):
    k = slug(tajuk)
    if k in peta:
        return peta[k]
    if len(k) >= 30:  # sesetengah laman memendekkan slug
        for s, u in peta.items():
            if len(s) >= 25 and (k.startswith(s) or s.startswith(k)):
                return u
    return None


def _bersih(x):
    x = html.unescape(re.sub(r"<[^>]+>", " ", x))
    return re.sub(r"\s+", " ", html.unescape(x)).strip()


def nama_penulis(og, h, tajuk):
    """Nama yang dinyatakan sebagai penulis: meta halaman, hujung tajuk, baris "Oleh" dan nota biodata di akhir artikel.

    Nama yang hanya dipetik dalam isi berita tidak dikira.
    """
    teks = re.sub(r"[ \t\r\n\xa0]+", " ", html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(
        r"<(script|style)\b.*?</\1>", " ", h, flags=re.S | re.I)).replace("\n", "¶")))
    calon = [og.get("author", ""), *(t.rsplit(" — ", 1)[1] for t in (tajuk, og.get("og:title", "").replace("\xa0", " ")) if " — " in t)]
    calon += re.findall(r"\b[Oo]leh\s*:?[\s¶]*([^¶]{4,80})", teks)
    calon += re.findall(r"rasmi RTM\.?[\s¶]*([^¶]{4,80})", teks)  # nota akhir ruangan pendapat RTM
    calon += re.findall(r"¶[\s*]*([^¶]{4,160}?),? (?:ialah|adalah|merupakan|is|are) ", teks)
    return [n.strip() for c in calon for n in re.split(r"\s+(?:and|dan|&)\s+|\s*,\s*", c) if n.strip()]


def hurai_artikel(data, tajuk):
    """Pulangkan {"petikan", "seksyen", "lokasi"} daripada halaman artikel, atau None jika bukan artikel itu."""
    h = data.decode("utf-8", "replace")
    og = {}
    for m in re.finditer(r"<meta\s[^>]*>", h):
        n = re.search(r'(?:property|name)="([^"]+)"', m[0])
        c = re.search(r'content="([^"]*)"', m[0], re.S)
        if n and c:
            og.setdefault(n[1].lower(), _bersih(c[1]))
    penulis = nama_penulis(og, h, tajuk)
    seksyen = re.findall(r'"articleSection"\s*:\s*(\[[^\]]*\]|"[^"]*")', h)
    seksyen = re.findall(r'"([^"]+)"', seksyen[0]) if seksyen else []
    if og.get("article:section"):
        seksyen.append(og["article:section"])
    m = re.search(r"&quot;body&quot;:(&quot;.*?(?<!\\)&quot;)[,}]", h, re.S)
    if m:  # Berita Harian, Harian Metro dan NST menyimpan isi artikel sebagai JSON dalam atribut halaman
        try:
            h = json.loads(html.unescape(m[1]), strict=False)
        except ValueError:
            pass
    badan = re.sub(r"<(script|style|nav|footer|aside)\b.*?</\1>", " ", h, flags=re.S | re.I)
    perenggan = [p for p in (_bersih(x) for x in re.findall(r"<p\b[^>]*>(.*?)</p>", badan, re.S)) if len(p) > 40]
    # Perenggan pertama artikel biasanya bermula dengan nama tempat ("IPOH:", "TUMPAT –").
    mula = next((i for i, p in enumerate(perenggan[:25]) if re.match(r"[A-Z][A-Z .'’-]{2,40}\s*(?:,[^:–—]{0,40})?\s*(?::|–|—|--| - )", p)), None)
    if mula is None:
        huraian = og.get("og:description") or og.get("description") or ""
        awal = slug(huraian)[:40]
        mula = next((i for i, p in enumerate(perenggan) if awal and slug(p).startswith(awal)), 0)
    isi = perenggan[mula:mula + 12]
    petikan = isi[0] if isi and re.match(r"[A-Z][A-Z .'’-]{2,40}\s*(?:,|:|–|—|--| - )", isi[0]) else (
        og.get("og:description") or og.get("description") or (isi[0] if isi else ""))
    petikan = re.sub(r"^SAUDARA PENGARANG\s+", "", petikan)
    if not petikan and not isi:
        return None
    return {"petikan": petikan, "seksyen": seksyen, "penulis": penulis, "lokasi": lokasi_isi(tajuk, " ".join(isi) or petikan, seksyen),
            "isi_sokong": isi_sokong(" ".join(isi)), "kandungan": kata_kunci("\n".join(isi))}


class Pembaca:
    def __init__(self, ambil):
        self.ambil, self.robot = ambil, {}

    def dibenarkan(self, url):
        p = urllib.parse.urlsplit(url)
        if p.netloc not in self.robot:
            r = urllib.robotparser.RobotFileParser()
            try:
                r.parse(self.ambil(f"https://{p.netloc}/robots.txt").decode("utf-8", "replace").splitlines())
            except Exception:  # robots.txt tidak dapat dibaca: jangan baca artikel laman itu
                r.disallow_all = True
            self.robot[p.netloc] = r
        return self.robot[p.netloc].can_fetch(EJEN_ROBOT, url)

    def _calon_url(self, b, peta):
        if "news.google.com" not in b["url"]:
            return [b["url"]]
        u = cari(b["tajuk"], peta)
        return [u] if u else []

    def baca_sumber(self, sumber, senarai, had_masa):
        """Baca artikel satu sumber. Mengubah setiap berita dalam `senarai`; pulangkan bilangan yang berjaya."""
        peta, n = {}, 0
        for u in sumber.get("senarai_url", []):
            try:
                if self.dibenarkan(u):
                    data = self.ambil(u)
                    if b"<sitemapindex" in data[:1500]:  # ambil dua fail artikel terbaharu sahaja
                        fail = re.findall(rb"<loc>([^<]*/post-sitemap(\d+)\.xml)</loc>", data)
                        akhir = [f[0].decode() for f in sorted(fail, key=lambda f: int(f[1]))[-2:]]
                        peta.update(peta_pautan(self.ambil(akhir[0]), u))
                        data = self.ambil(akhir[-1])
                    peta.update(peta_pautan(data, u))
            except Exception as e:
                print(f"GAGAL senarai {u}: {type(e).__name__}: {e}")
        for b in senarai:
            if time.monotonic() > had_masa:
                break
            for u in self._calon_url(b, peta):
                try:
                    if not self.dibenarkan(u):
                        continue
                    time.sleep(JEDA)
                    h = hurai_artikel(self.ambil(u), b["tajuk"])
                except Exception:
                    continue
                if h:
                    b.update(url=u, terus=True, disemak=True, lokasi=h["lokasi"], seksyen=h["seksyen"],
                             isi_sokong=h["isi_sokong"], penulis_halaman=h["penulis"], kandungan=h["kandungan"],
                             ringkasan=h["petikan"] or b["ringkasan"])
                    n += 1
                    break
        return n

    def baca(self, senarai, sumber, had_saat):
        had = time.monotonic() + had_saat
        ikut = {}
        for b in senarai:
            ikut.setdefault(b["sumber"], []).append(b)
        with cf.ThreadPoolExecutor(8) as ex:
            kerja = {s: ex.submit(self.baca_sumber, sumber[s], x, had) for s, x in ikut.items()}
        for s, k in kerja.items():
            print(f"BACA  {sumber[s]['nama']}: {k.result()} daripada {len(ikut[s])} artikel")
