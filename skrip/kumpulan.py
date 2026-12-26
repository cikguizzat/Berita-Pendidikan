"""Kumpulkan laporan pelbagai portal tentang berita yang sama, termasuk merentas BM dan Inggeris."""
import datetime as dt
import hashlib
import math
import re
from collections import Counter

JURANG = dt.timedelta(hours=48)
HAD = 0.5          # bahasa sama
HAD_SILANG = 0.44  # BM dengan Inggeris: glosari tidak menangkap semua kata
HAD_ISI, HAD_ISI_SILANG = 0.5, 0.35  # persamaan ringkasan apabila tajuk hanya berkongsi dua kata
# Persamaan kandungan artikel, dan bilangan butiran khusus (nama, tempat, angka) yang mesti sama.
HAD_KANDUNGAN, HAD_KANDUNGAN_SILANG, MIN_BUTIRAN, MIN_KATA = 0.6, 0.4, 6, 12
MIN_ARTIKEL = 40  # kekerapan kata belum bermakna jika terlalu sedikit artikel sudah dibaca
ISU_JAM, ISU_MIN, ISU_MAKS = 72, 3, 5
ABAI = set("""dan yang di ke untuk dengan pada dari daripada kepada dalam ini itu oleh bagi telah akan jadi adalah
kes seorang setiap masing kata katanya the and of to in for with on at is are by from as says said a an over after
each watch updated video berita terkini its their his her it be will has have been not but more than that this into
seramai sebanyak lebih hingga sehingga ialah serta atau para tidak masih baharu new case datuk seri dr sri
ia tapi tetapi namun perlu mesti must need needs should was were had""".split())

# Frasa dan kata BM/Inggeris yang membawa maksud sama, ditukar kepada satu konsep.
FRASA = [(re.compile(rf"\b(?:{p})\b"), f" {k} ") for p, k in [
    (r"kementerian pendidikan tinggi|menteri pendidikan tinggi|higher education (?:ministry|minister)", "kpt"),
    (r"kementerian pendidikan|menteri pendidikan|education (?:ministry|minister)|ministry of education|moe", "kpm"),
    (r"bantuan awal persekolahan|early schooling aid|schooling aid|school assistance|bap", "bap"),
    (r"kertas soalan spm|kertas spm|soalan spm|spm papers?|sijil pelajaran malaysia(?: \(spm\))?", "spm"), (r"bilik kebal|exam vaults?|vaults?", "bilikkebal"),
    (r"ikat jamin|jaminan|jamin|bails?|bids", "jamin"), (r"amang seksual(?: fizikal)?|(?:physical )?sexual(?:ly)? assault(?:ing)?", "amang"),
    (r"enam tahun|six[- ]year[- ]olds?|6[- ]year[- ]olds?|at six", "6tahun"), (r"tahun satu|year one", "tahun1"),
    (r"mahkamah tinggi|high court", "mahkamah"), (r"dewan negara", "dewannegara"),
    (r"makanan sekolah|school(?: cooked)? food", "makanansekolah"), (r"tahun depan|next year", "2027"),
    (r"bilik darjah|classrooms?", "bilikdarjah"), (r"pembentukan karakter|character (?:building|development)", "karakter"),
    (r"sukan universiti asean|asean university games", "sua"), (r"anak warga|staff'?s? children|employees'? children", "anakwarga"),
    (r"tikus makmal|guinea pigs?", "tikusmakmal"), (r"back[- ]to[- ]school|kembali ke sekolah", "sekolah"),
    (r"ketua hakim|chief justice'?s?", "ketuahakim"), (r"pindaan|amendments?", "pinda"), (r"smk taman tasik", "tamantasik"),
    (r"perlindungan sosial|social protection", "perlindungansosial"), (r"berhenti sekolah|gives? up spm|lupakan spm", "berhentispm"),
    (r"sciences?|sains", "sains"), (r"projek infrastruktur|infrastruktur", "projek"), (r"\bbil(?:ion)?\b", "bilion"),
    (r"juta|million|mil", "juta"), (r"kaedah buli", "buli"),
    (r"(?:men)?duduki semula", "ulangan"), (r"tiada pilihan|no choice", "tiadapilihan"), (r"kedua-dua|both", "keduadua"),
    (r"tulang belakang|spinal", "tulangbelakang"), (r"buku teks|textbooks?", "buku teks"),
    (r"(?:tingkatan|form) (?=satu|dua|tiga|empat|lima|enam|one|two|three|four|five|six|\d)", "tingkatan"),
]]
SAMA = {}
for baris in """1 satu one|2 dua two|3 tiga three|4 empat four|5 lima five|6 enam six|7 tujuh seven|8 lapan eight|9 sembilan nine
|dis disember december dec|jan januari january|feb februari february|nov november|okt oktober october
|guru teacher teachers cikgu|murid pelajar student students pupil pupils siswa|sekolah school schools schooling persekolahan
|mahasiswa undergraduate undergraduates|universiti university universities varsity ipt|bocor kebocoran leak leaked leaks
|benar dibenar dibenarkan benarkan grant grants granted allow allows allowed lulus passes passed|jamin diikat
|dakwa didakwa charge charged charges tuduhan pertuduhan dituduh plead mendakwa|mahkamah court courts
|palsu fake false|poster posters|pengambilan recruitment recruiting recruit|siasat siasatan probe probes investigates investigate investigating launches
|sprm macc|kartel cartel|tender tenders|bekalan supply|buku books book karya|melayu malay berbahasa|teknologi technology
|dakwaan alleged dakwa|aid bantuan bantu assistance help support baucar voucher vouchers|zakat|belanjawan budget bajet
|pendidikan education educational|akta act acts|kohort cohort|peluang opportunities opportunity access akses|perluas memperluas boost expand expanding opens buka
|anak children child kanak|karakter character|kurikulum curriculum timetable|minit minutes|siap completed completes early
|kebenaran|projek project projects|tertangguh delayed terbengkalai|calon candidates candidate|ulangan ulang resit resits retake retakes
|banjir flood floods|saman sue sues action suit|keluarga family|maut death dies died kematian dead killing|tahfiz religious
|polis police cops|saksi witnesses witness|keterangan statements statement|rekod rekam record rakam|tawaran offers offer
|kembali kembalikan pengembalian return bring|podcast siar audio program|kerjasama partnership collaboration teroka explore exploring kerja
|warga employees staff|jaga care adik siblings|bapa father ayah|protes protesting protest march rally|pemakzulan impeachment impeach
|korea korean|selatan south|sidang sitting|akhir final penghujung|fokus dominate tumpuan|pulau|pinang penang|johor|lebih
|bangunan|dengar hear heard didengar hearing|isnin monday|permohonan application applications appeal appeals|tetapkan sets set
|pengantin|anwar pm perdana|melawat tinjau visits visit lawat|aduan complaint keluhan|makan|belasah pukul assaulting assault
|remaja teen teens teenager teenagers|henry|gurney|dihantar sent|rakan classmate sekelas|peruntukan allocation allocated peruntuk
|manfaat receive benefit terima|mula start starts begin disalur diagihkan distributed disalurkan|percuma free|ringankan
|sumbang menyumbang menyumbangkan sumbangan donate donates donated donation|pembedahan surgery|skoliosis scoliosis|kos cost costs
|tanggung menanggung ditanggung bear bears|penuh sepenuhnya full|hidap menghidap suffering suffers
|buli pembuli dibuli membuli bully bullying bullies|mangsa victim victims|intervensi intervention interventions
|pelaku perpetrator perpetrators|lindungi melindungi protect protects protecting|hukum menghukum punish punishing
|sukar kesukaran difficult difficulty difficulties|keputusan decision|kebakaran terbakar fire|musnah destroys destroyed
|nota notes|rumah home house|peribadi personal|komitmen commitment|bacaan reading readers|bahan material materials|bermutu quality""".replace("\n", "").split("|"):
    k = baris.split()
    for x in k:
        SAMA.setdefault(x, k[0])


def kata(teks):
    t = re.sub(r"(?<=\d)[,.](?=\d)", "", teks.lower().replace("’", "'"))
    for corak, ganti in FRASA:
        t = corak.sub(ganti, t)
    t = re.sub(r"'s\b", "", re.sub(r"(rm)?(\d+)(juta|bil)\b", r"\1\2 \3", re.sub(r"(\d)(bilion|mil)\b", r"\1 \2", t)))
    hasil = set()
    for k in re.findall(r"\w+", t):
        if k in ABAI or (len(k) < 2 and not k.isdigit()):
            continue
        hasil.add(SAMA.get(k, k))
    return hasil


KONSEP = {k.strip() for _, k in FRASA} | set(SAMA.values())
cap = lambda k: hashlib.sha1(k.encode()).hexdigest()[:6]


def kata_kunci(isi):
    """Kata kunci artikel: nama orang dan tempat, angka, dan istilah dalam glosari.

    Disimpan sebagai cap pendek, bukan perkataan, supaya nama dan ayat artikel tidak disalin ke repo awam.
    """
    nama = set()
    # Kata berhuruf besar yang bukan di awal ayat.
    for m in re.finditer(r"(?<![.!?:”\"“‘]\s)(?<!^)\b([A-Z][\w’'-]+)", isi):
        nama |= {SAMA.get(k, k) for k in re.findall(r"\w+", re.sub(r"['’]s\b", "", m[1].lower())) if len(k) > 2 and k not in ABAI}
    k = kata(isi)
    return sorted({cap(x) for x in nama | (k & KONSEP) | {x for x in k if re.fullmatch(r"(rm)?\d{2,}", x)}})


class Banding:
    def __init__(self, berita):
        self.berita = berita
        self.kata = [kata(b["tajuk"]) for b in berita]
        self.isi = [s | kata(b.get("ringkasan") or "") for s, b in zip(self.kata, berita)]
        kerap = Counter(k for s in self.kata for k in s)
        self.berat = {k: math.log(1 + len(berita) / n) for k, n in kerap.items()}
        self.lazim = math.log(1 + len(berita))
        # Berat ikut kekerapan dalam ringkasan: kata biasa seperti "Kuala Lumpur" tidak boleh menyamakan dua berita.
        kerap_isi = Counter(k for s in self.isi for k in s)
        self.berat_isi = {k: math.log(1 + len(berita) / n) for k, n in kerap_isi.items()}
        self.kandungan = [set(b.get("kandungan") or ()) for b in berita]
        self.kerap = Counter(k for s in self.kandungan for k in s)
        self.bil = sum(map(bool, self.kandungan))
        self.berat_kandungan = {k: math.log(1 + self.bil / n) for k, n in self.kerap.items()}
        self.wang = [{cap(k) for k in s if re.fullmatch(r"rm\d+", k)} for s in self.kata]

    def skor_kandungan(self, i, j):
        """Seperti skor(), tetapi berdasarkan isi artikel sahaja. Tajuk boleh berbeza sama sekali."""
        x, y = self.berita[i], self.berita[j]
        if (not self.dibaca(i, j) or abs(x["masa"] - y["masa"]) > JURANG or bool(x.get("luar")) != bool(y.get("luar"))
                or self._wang_berbeza(i, j)):
            return 0
        a, b = self.kandungan[i], self.kandungan[j]
        khusus = sum(self.kerap[k] <= max(MIN_BUTIRAN, 0.06 * self.bil) for k in a & b)
        if khusus < MIN_BUTIRAN:
            return 0
        sama = self.berita[i]["bahasa"] == self.berita[j]["bahasa"]
        return self._dice(a, b, self.berat_kandungan) / (HAD_KANDUNGAN if sama else HAD_KANDUNGAN_SILANG)

    def _dice(self, a, b, berat=None):
        j = lambda s: sum((berat or self.berat).get(k, self.lazim) for k in s)
        return 2 * j(a & b) / (j(a) + j(b)) if a and b else 0

    def skor(self, i, j, abai_lokasi=False):
        """Nisbah persamaan dibahagi had yang berkenaan: 1 atau lebih bermaksud berita yang sama."""
        a, b = self.berita[i], self.berita[j]
        if abs(a["masa"] - b["masa"]) > JURANG or (
                not abai_lokasi and bool(a.get("luar")) != bool(b.get("luar"))):
            return 0
        return 0 if self._wang_berbeza(i, j) else self._skor_tajuk(i, j)

    def dibaca(self, i, j):
        """Kandungan kedua-dua laporan boleh dibandingkan."""
        return self.bil >= MIN_ARTIKEL and min(len(self.kandungan[i]), len(self.kandungan[j])) >= MIN_KATA

    def _wang_berbeza(self, i, j):
        """Jumlah wang dalam tajuk berbeza dan tidak disebut oleh laporan yang satu lagi: dua kes berlainan."""
        x, y = self.wang[i], self.wang[j]
        return bool(self.dibaca(i, j) and x and y and not (x | self.kandungan[i]) & y and not (y | self.kandungan[j]) & x)

    def _skor_tajuk(self, i, j):
        a, b = self.berita[i], self.berita[j]
        sepadan, ada_isi = len(self.kata[i] & self.kata[j]), a.get("ringkasan") and b.get("ringkasan")
        if sepadan == 2 and ada_isi:
            s = self._dice(self.isi[i], self.isi[j], self.berat_isi)
            return s / (HAD_ISI if a["bahasa"] == b["bahasa"] else HAD_ISI_SILANG)
        if sepadan < 3:
            return 0
        s = self._dice(self.kata[i], self.kata[j])
        if ada_isi:
            s = max(s, (s + self._dice(self.isi[i], self.isi[j])) / 2 * 1.1)
        s /= HAD if a["bahasa"] == b["bahasa"] else HAD_SILANG
        if 0.85 <= s < 1 and bool(a.get("ringkasan")) != bool(b.get("ringkasan")):
            # Hampir mencapai had dan satu laporan tiada ringkasan: adakah kata tajuknya terdapat dalam laporan yang satu lagi?
            x, y = (i, j) if b.get("ringkasan") else (j, i)
            jumlah = lambda s: sum(self.berat_isi[k] for k in s)
            if jumlah(self.kata[x] & self.isi[y]) >= 0.7 * jumlah(self.kata[x]):
                return 1
        return s


def samakan_lokasi(berita):
    """Laporan yang belum dibaca mengikut lokasi laporan sama yang sudah disahkan daripada isi artikel."""
    ukur = Banding(berita)
    sah = [i for i, b in enumerate(berita) if b.get("lokasi")]
    for i, b in enumerate(berita):
        if b.get("lokasi") or b["sumber"] in ("kpm", "kpt") or b.get("luar") == "bahagian":
            continue
        s, j = max(((ukur.skor(i, j, True), j) for j in sah), default=(0, 0))
        if s >= 1:
            b.pop("luar", None)
            if berita[j].get("luar"):
                b["luar"] = "laporan lain"
    return berita


BULAN = r"jan(?:uari|uary)?|feb(?:ruari|ruary)?|mac|march|apr(?:il)?|mei|may|june?|jun|julai|july|ogos|aug(?:ust)?|" \
        r"sept?(?:ember)?|okt(?:ober)?|oct(?:ober)?|nov(?:ember)?|dis(?:ember)?|dec(?:ember)?"
TARIKH = re.compile(rf"\b(\d{{1,2}})(?:(?: dan | hingga |-)(\d{{1,2}}))? ({BULAN})\b|\b({BULAN}) (\d{{1,2}})\b", re.I)
SAMA_BULAN = {"mar": "mac", "may": "mei", "aug": "ogo", "oct": "okt", "dec": "dis"}


def tarikh(teks):
    hasil = set()
    for m in TARIKH.finditer(teks):
        b = (m[3] or m[4]).lower()[:3]
        hasil |= {(int(h), SAMA_BULAN.get(b, b)) for h in (m[1], m[2], m[5]) if h}
    return hasil


def kaitkan_kpm(berita):
    """Tambah "rasmi" (id kenyataan KPM) pada berita portal yang melaporkan kenyataan itu."""
    umum = set("kenyataan statement media surat siaran kpm tahun 2026 2027 2028 pendidikan sekolah guru spm".split())
    rasmi = [(b, kata(b["tajuk"]) - umum) for b in berita if b["sumber"] == "kpm"]
    lazim = Counter(k for b in berita for k in kata(b["tajuk"]))
    berat = lambda s: sum(math.log(1 + len(berita) / max(1, lazim[k])) for k in s)
    for b in berita:
        b.pop("rasmi", None)
        if b["sumber"] == "kpm" or b.get("jenis") == "rencana" or b.get("luar"):
            continue
        t = kata(b["tajuk"]) - umum
        padan = [(berat(t & r) / min(berat(t), berat(r)), k["id"]) for k, r in rasmi if len(t & r) >= 2
                 and berat(t & r) >= 5 and abs(b["masa"] - k["masa"]) <= dt.timedelta(days=4)]
        if padan and max(padan)[0] >= 0.35:
            b["rasmi"] = max(padan)[1]
    return berita


def kumpulkan(berita, gabung_manual=(), pisah_manual=()):
    """Tambah "kumpulan" (id laporan utama) dan "utama" bagi berita yang dilaporkan lebih daripada sekali.

    Purata persamaan antara dua kumpulan mesti mencapai had, dan tiada pasangan yang jauh berbeza, supaya dua
    perkembangan berlainan tidak bercantum secara berantai. Tajuk dibandingkan dahulu, kemudian isi artikel. Laporan utama ialah yang paling menyerupai majoriti
    laporan lain; BM, laporan yang ada ringkasan dan laporan yang isinya sudah dibaca diutamakan.
    `gabung_manual`: senarai kumpulan tajuk yang pengurus tetapkan sebagai berita yang sama;
    tajuk pertama menjadi laporan utama. `pisah_manual`: tajuk yang tidak digabung secara automatik, hanya melalui
    `gabung_manual`.
    """
    for b in berita:
        b.pop("kumpulan", None)
        b.pop("utama", None)
        b.pop("tarikh_lain", None)
    calon = [i for i, b in enumerate(berita) if b["sumber"] != "kpm" and b.get("jenis") != "rencana"]
    kunci = lambda t: " ".join(re.findall(r"\w+", t.lower()))
    pisah = {kunci(t) for t in pisah_manual}
    auto = [i for i in calon if kunci(berita[i]["tajuk"]) not in pisah]
    ukur = Banding(berita)
    skor = {}
    for x, i in enumerate(auto):
        for j in auto[x + 1:]:
            if (s := ukur.skor(i, j)) >= 0.55:
                skor[i, j] = s
    nilai = lambda i, j: skor.get((min(i, j), max(i, j)), 0)
    milik = {i: [i] for i in calon}
    for (i, j), s in sorted(skor.items(), key=lambda x: -x[1]):
        a, b = milik[i], milik[j]
        if s < 1 or a is b:
            continue
        silang = [nilai(x, y) for x in a for y in b]
        if min(silang) >= 0.55 and sum(silang) / len(silang) >= 0.85:
            a += b
            for x in b:
                milik[x] = a
    # Kemudian ikut isi artikel. Hanya laporan yang sudah dibaca dibandingkan; yang lain mengikut kumpulannya.
    isi = {}
    for x, i in enumerate(auto):
        for j in auto[x + 1:]:
            if s := ukur.skor_kandungan(i, j):
                isi[i, j] = s
                skor[i, j] = max(s, skor.get((i, j), 0))
    for (i, j), s in sorted(isi.items(), key=lambda x: -x[1]):
        a, b = milik[i], milik[j]
        if s < 1 or a is b:
            continue
        silang = [nilai(x, y) for x in a for y in b if ukur.dibaca(x, y)]
        if min(silang) >= 0.55 and sum(silang) / len(silang) >= 0.85:
            a += b
            for x in b:
                milik[x] = a
    # Semua laporan tentang kenyataan KPM yang sama menjadi satu berita.
    ikut_rasmi = {}
    for i in auto:
        if r := berita[i].get("rasmi"):
            a, b = ikut_rasmi.setdefault(r, milik[i]), milik[i]
            if a is not b:
                a += b
                for x in b:
                    milik[x] = a
    # Akhir sekali, gabungan yang ditetapkan oleh pengurus.
    for tajuk in gabung_manual:
        pilihan = {kunci(t) for t in tajuk}
        ahli = [i for i in calon if kunci(berita[i]["tajuk"]) in pilihan]
        for i in ahli[1:]:
            a, b = milik[ahli[0]], milik[i]
            if a is not b:
                a += b
                for x in b:
                    milik[x] = a
    for g in {id(g): g for g in milik.values()}.values():
        if len(g) < 2:
            continue
        # Jika tarikh dalam tajuk bercanggah, ikut majoriti sumber dan tandakan yang berbeza.
        sebut = {i: tarikh(berita[i]["tajuk"]) for i in g}
        undi = Counter(t for t, _ in {(t, berita[i]["sumber"]) for i in g for t in sebut[i]}).most_common(2)
        if undi and undi[0][1] >= 2 and (len(undi) < 2 or undi[0][1] > undi[1][1] or undi[1][0] in
                                         set.union(*(s for s in sebut.values() if undi[0][0] in s))):
            for i in g:
                if sebut[i] and undi[0][0] not in sebut[i]:
                    berita[i]["tarikh_lain"] = True

        def wakil(i):
            return (-bool(berita[i].get("tarikh_lain")) + sum(nilai(i, j) for j in g if j != i) / (len(g) - 1) + 0.25 * (berita[i]["bahasa"] == "ms")
                    + 0.15 * bool(berita[i].get("ringkasan")) + 0.2 * bool(berita[i].get("disemak")))
        ketua = {kunci(t[0]) for t in gabung_manual if t}
        utama = max(g, key=lambda i: (kunci(berita[i]["tajuk"]) in ketua, wakil(i)))
        berita[utama]["utama"] = True
        for i in g:
            berita[i]["kumpulan"] = berita[utama]["id"]
    return berita


def gabungan_ragu(berita, gabung_manual=()):
    """Kad yang bahagiannya disambung oleh isi artikel sahaja: mungkin dua kisah berbeza, jadi pengurus perlu menyemak.

    Pulangkan senarai kad; setiap kad ialah senarai kisah, dan setiap kisah ialah senarai id laporan. Gabungan dalam
    `gabung_manual` dan laporan tentang kenyataan KPM yang sama dianggap sudah pasti.
    """
    kunci = lambda t: " ".join(re.findall(r"\w+", t.lower()))
    manual = [{kunci(t) for t in g} for g in gabung_manual]
    ukur, kad, hasil = Banding(berita), {}, []
    for i, b in enumerate(berita):
        if b.get("kumpulan"):
            kad.setdefault(b["kumpulan"], []).append(i)

    def pasti(i, j):
        a, b = berita[i], berita[j]
        return (bool(a.get("rasmi")) and a["rasmi"] == b.get("rasmi")
                or any(kunci(a["tajuk"]) in g and kunci(b["tajuk"]) in g for g in manual) or ukur.skor(i, j) >= 0.55)

    for ahli in kad.values():
        baki, kisah = sorted(ahli, key=lambda i: not berita[i].get("utama")), []
        while baki:
            k = [baki.pop(0)]
            for i in k:  # k bertambah semasa gelung: ikut semua sambungan
                sambung = [j for j in baki if pasti(i, j)]
                k += sambung
                baki = [j for j in baki if j not in sambung]
            kisah.append([berita[i]["id"] for i in k])
        if len(kisah) > 1:
            hasil.append(kisah)
    return hasil


def isu_utama(berita, sekarang):
    """Id kumpulan yang dilaporkan paling banyak portal dalam tiga hari terakhir."""
    portal, akhir = {}, {}
    for b in berita:
        k = b.get("kumpulan")
        if k and not b.get("luar") and sekarang - b["masa"] <= dt.timedelta(hours=ISU_JAM):
            portal.setdefault(k, set()).add(b["sumber"])
            akhir[k] = max(akhir.get(k, b["masa"]), b["masa"])
    layak = [k for k in portal if len(portal[k]) >= ISU_MIN]
    return sorted(layak, key=lambda k: (len(portal[k]), akhir[k]), reverse=True)[:ISU_MAKS]
