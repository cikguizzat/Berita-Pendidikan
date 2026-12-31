import datetime as dt
import json
import pathlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skrip"))
from kumpul import UTC, artikel, gabung, hurai, hurai_kpm, penulis_pilihan, perlu_kandungan, simpan_arkib, tambah_pilihan, url_selamat  # noqa: E402
from artikel import cari, hurai_artikel, nama_penulis, peta_pautan  # noqa: E402
from kalendar import ics, jana, nama_fail  # noqa: E402
from isu import cadangan_tarikh, jejak  # noqa: E402
from jenis import rencana  # noqa: E402
from kumpulan import kaitkan_kpm, kata_kunci, kumpulkan, samakan_lokasi, tarikh  # noqa: E402
from lokasi import lokasi_isi, luar_negara  # noqa: E402
from tapisan import ISU_LUAR, bahasa, isi_sokong, kategorikan, nilai  # noqa: E402

BH = {"id": "bharian", "nama": "Berita Harian", "bahasa": "ms", "domain": ["bharian.com.my"]}


def rss(tajuk, sumber="https://www.bharian.com.my", pautan="https://news.google.com/x"):
    return (f'<rss><channel><item><title>{tajuk}</title><link>{pautan}</link>'
            f'<pubDate>Tue, 22 Dec 2026 01:00:00 GMT</pubDate>'
            f'<source url="{sumber}">Berita Harian</source></item></channel></rss>').encode()


def berita(tajuk, **k):
    return {"tajuk": tajuk, "url": "https://a.my/" + tajuk, "sumber": "bharian", "ringkasan": "",
            "masa": dt.datetime(2026, 12, 22, tzinfo=UTC), "terus": False, **k}


class Tapisan(unittest.TestCase):
    def test_topik_diminta(self):
        self.assertIn("kementerian", kategorikan("KPM umum takwim baharu"))
        self.assertIn("jpn", kategorikan("Jabatan Pendidikan Negeri Kedah sahkan kes buli"))
        self.assertIn("ppd", kategorikan("Pejabat Pendidikan Daerah Kulim siasat aduan"))
        self.assertIn("guru", kategorikan("Penempatan guru interim bermula Januari"))
        self.assertIn("murid", kategorikan("Murid tahun satu terima bantuan"))

    def test_jpn_pendaftaran_ditolak(self):
        self.assertIsNone(kategorikan("JPN buka kaunter MyKad hujung minggu"))
        self.assertNotIn("jpn", kategorikan("JPN bantu pelajar tiada MyKad"))

    def test_singkatan_jpn(self):
        self.assertIn("jpn", kategorikan("JPWPKL sedia terima 28,432 murid tahun satu bagi sesi 2027"))
        self.assertIn("jpn", kategorikan("JPNS Urges Schools To Strengthen Preparedness Amid Flood Risks"))
        self.assertIsNone(kategorikan("JPN proses permohonan dalam sehari"))

    def test_kata_longgar_perlu_sokongan(self):
        for t in ("Takaful IKHLAS tawar perlindungan perjalanan sempena cuti sekolah, musim perayaan",
                  "America Business Forum: Shakira mengumumkan 33 sekolah untuk Colombia",
                  "WCE jangka lebih 160,000 kenderaan sempena Krismas, cuti sekolah"):
            kat, sebab = nilai(t)
            self.assertIsNone(kat, t)
            self.assertTrue(sebab, t)
        for t in ("Kos persediaan sekolah cecah RM1,000 seorang", "KPM umum cuti sekolah",
                  "Kes pelajar serang guru ditunda 20 Januari", "400 kanak-kanak terima baucar persekolahan"):
            self.assertIsNotNone(kategorikan(t), t)

    def test_guru_samar(self):
        self.assertIsNone(kategorikan("Guru silat menang pingat emas"))
        self.assertIsNone(kategorikan("Cikgu Ahmad tanding kerusi Parlimen"))

    def test_pendidikan_tinggi_bukan_kpm(self):
        k = kategorikan("Menteri Pendidikan Tinggi lancar dana")
        self.assertIn("ipt", k)
        self.assertNotIn("kementerian", k)

    def test_bukan_pendidikan(self):
        self.assertIsNone(kategorikan("Harga minyak turun lima sen"))

    def test_bahasa(self):
        self.assertEqual(bahasa("Teachers to get new allowance", "ms"), "en")
        self.assertEqual(bahasa("Guru akan terima elaun baharu", "en"), "ms")


    def test_tragedi_tanpa_kaitan_ditolak(self):
        for t in ("Mahkamah naikkan jumlah jaminan pelajar Bangladesh dalam kes pandu laju hingga sebabkan kematian",
                  "Pelajar UiTM lemas ketika mandi sungai bersama tiga rakan",
                  "Guru ditahan polis selepas nahas rempuh mati dua beradik",
                  "Malaysia crowned overall champions at Asean University Games",
                  "AWS dan Elitery Memperkasa Lebih 17,000 Pelajar di 25 Universiti"):
            self.assertIsNone(kategorikan(t), t)
        for t in ("Pelajar tahfiz maut: Keluarga saman sekolah", "SPM bocor: 3 guru dibenar diikat jamin RM30,000 seorang",
                  "Murid maut nahas bas sekolah", "Ayub mahu angkat berat jadi pilihan sukan di sekolah",
                  "MACC probes alleged school cooked food tender cartel"):
            self.assertIsNotNone(kategorikan(t), t)

    def test_akta_dan_perundangan(self):
        for t in ("Dewan Negara lulus pindaan Akta Pendidikan bagi kemasukan kohort enam tahun",
                  "Dewan Negara passes Education Act amendments allowing six-year-old cohort to enter Year One"):
            self.assertIn("akta", kategorikan(t), t)
        self.assertIn("akta", kategorikan("Shouting match erupts in Dewan Rakyat over proposal to teach Confucius in schools"))
        self.assertNotIn("akta", kategorikan("6,000 Pelajar Dalam Parlimen Tambun Terima Bantuan"))

    def test_rencana(self):
        for t, s, u in (("Pelajar makin lalai?", "utusan", "https://a.my/rencana/x/"),
                        ("[KOLUMNIS] Pendidikan 2027", "awani", "https://a.my/x"),
                        ("Why MOE must act — Faizanah Abdul Alim Sidique", "malaymail", "https://a.my/x")):
            self.assertTrue(rencana({"tajuk": t, "sumber": s, "url": u}), t)
        self.assertTrue(rencana({"tajuk": "Guru pembina insan tidak hanya penghabis silibus", "sumber": "hmetro",
                                 "url": "https://www.hmetro.com.my/addin/2026/12/1452051/x"}))
        self.assertFalse(rencana({"tajuk": "Poster palsu – KPM", "sumber": "kosmo", "url": "https://a.my/x"}))


class Artikel(unittest.TestCase):
    def test_cari_pautan(self):
        p = peta_pautan(b"<urlset><url><loc>https://a.my/nasional/2026/12/guru-baharu-lapor-diri-esok/</loc></url></urlset>", "")
        self.assertEqual(cari("Guru baharu lapor diri esok", p), "https://a.my/nasional/2026/12/guru-baharu-lapor-diri-esok/")
        self.assertIsNone(cari("Guru lama lapor diri esok", p))

    def test_isi_dalam_json(self):
        h = hurai_artikel(b"""<meta name="og:description" content="Oleh Penulis"><x data="{&quot;body&quot;:&quot;&lt;p&gt;Oleh
            Penulis&lt;\\/p&gt;&lt;p&gt;KULAI: Ibu bapa &lt;a href=\\&quot;x\\&quot;&gt;menghantar&lt;\\/a&gt; anak ke sekolah itu semalam.&lt;\\/p&gt;&quot;,&quot;y&quot;:1}">""", "x")
        self.assertEqual((h["lokasi"], h["isi_sokong"]), ("my", True))
        self.assertTrue(h["petikan"].startswith("KULAI"))

    def test_lokasi_daripada_isi(self):
        h = hurai_artikel(b"<p>SEOUL: Thousands of South Korean students are set to rally in Seoul on Wednesday.</p>", "x")
        self.assertEqual(h["lokasi"], "luar")
        self.assertTrue(h["petikan"].startswith("SEOUL"))
        self.assertEqual(lokasi_isi("", "TUMPAT: Seorang guru dari Kelantan melawat Jakarta"), "my")
        self.assertIsNone(lokasi_isi("", "Nilai murni perlu diterapkan dalam kalangan pelajar"))
        self.assertEqual(gabung([berita("Murid terima anugerah", lokasi="luar", disemak=True)],
                                dt.datetime(2026, 12, 23, tzinfo=UTC), tapis_luar=False)[0]["luar"], "isi")


class Lokasi(unittest.TestCase):
    def test_luar(self):
        for a in [("Empat remaja berdepan tuduhan bunuh pelajar", "JAKARTA: Pihak berkuasa Indonesia mendakwa"),
                  ("Universiti Jepun perkenal kuota khas pelajar lelaki",),
                  ("Pelajar tikam guru", "", "https://www.bharian.com.my/dunia/asia/2026/12/1/x"),
                  ("Court deals Trump setback in effort to ban foreign students at Harvard",),
                  ("Google setuju bayar AS$1 bilion, benarkan sekolah sekat ciri AI",)]:
            self.assertTrue(luar_negara(*a), a)

    def test_malaysia(self):
        for a in [("UniMAP jalin kerjasama dengan dua universiti terkemuka Korea Selatan",),
                  ("Murid tahun satu terima bantuan", "KOTA BHARU: Seramai 200 murid"),
                  ("KPT janji bantu misi pertahan kejuaraan di Kemboja",),
                  ("Pelajar kaum India terima biasiswa",),
                  ("Guru Bahasa Jepun diperlukan segera di sekolah",),
                  ("Teachers tell us what they need",),
                  ("Dua pelajar Jepun lawat sekolah", "KUANTAN – Dua pelajar"),
                  ("Teen gives up SPM to care for siblings as father battles cancer",)]:
            self.assertFalse(luar_negara(*a), a)


class Kumpul(unittest.TestCase):
    def test_nama_sumber_dibuang_dari_tajuk(self):
        self.assertEqual(hurai(rss("Guru baharu lapor diri - Berita Harian"), [BH])[0]["tajuk"], "Guru baharu lapor diri")

    def test_domain_luar_ditolak(self):
        for jahat in ("https://contoh.com", "https://bharian.com.my.jahat.com", "https://xbharian.com.my"):
            self.assertEqual(hurai(rss("Guru", jahat), [BH]), [])

    def test_suapan_rosak_dibaiki(self):
        def item(tajuk, n):
            return (f"<item><title>{tajuk}</title><link>https://www.bharian.com.my/{n}</link>"
                    "<pubDate>Tue, 22 Dec 2026 01:00:00 GMT</pubDate></item>").encode()
        kepala = b'<?xml version="1.0" encoding="UTF-8"?><rss xmlns:dc="http://purl.org/dc/elements/1.1/"><channel>'
        d = (kepala + item("Guru \x0bbaharu", 1) + item("Ibu & bapa bantu sekolah", 2) + item("Murid &#8; gembira", 3)
             + item("Cikgu", 4).replace(b"Cikgu", b"Cikgu \xff Ali") + item("Skor < 5 dalam kelas", 5)
             + item("<![CDATA[Guru & murid]]>", 6) + b"</channel></rss>")
        self.assertEqual([b["tajuk"] for b in hurai(d, [], BH)],
                         ["Guru baharu", "Ibu & bapa bantu sekolah", "Murid gembira", "Cikgu \ufffd Ali", "Guru & murid"])

    def test_bukan_suapan_tetap_gagal(self):
        for d in (b"<html><p>Ralat & sekatan</html>", b"", b"<rss><channel>"):
            with self.assertRaises(ET.ParseError):
                hurai(d, [], BH)

    def test_kumpulan_silang_bahasa(self):
        """Kes sebenar 23 dan 24 Disember 2026: berita yang sama bercantum, berita Fadhlina yang lain kekal berasingan."""
        KL, FS = "KUALA LUMPUR: ", "Datuk Seri Fadhlina Sidek"
        kes = [
            ("buku", "ms", "Fadhlina sumbang buku karya sendiri", KL + f"Menteri Pendidikan, {FS} menyumbangkan buku-buku karya beliau kepada lebih 150 kanak-kanak sebagai komitmen peribadi untuk memperluas akses kanak-kanak kepada bahan bacaan bermutu, di…"),
            ("buku", "en", "Education Minister Fadhlina donates books to over 150 young readers using royalties from her own children’s books", f"KUALA LUMPUR, Dec 24 — Education Minister {FS} has donated books she authored to more than 150 children as a personal commitment to expanding children’s access to quality reading materials and…"),
            ("bedah", "ms", "Fadhlina tanggung kos pembedahan RM20,000 pelajar hidap skoliosis", f"NIBONG TEBAL – Menteri Pendidikan, {FS} akan menanggung sepenuhnya kos pembedahan tulang belakang berjumlah RM20,000 bagi membantu seorang pelajar Tingkatan Tiga Sekolah Menengah Kebangsaan (SMK)…"),
            ("bedah", "en", "Fadhlina to bear full cost of student's RM20,000 scoliosis surgery", f"NIBONG TEBAL: Education Minister {FS} will bear the full RM20,000 cost of spinal surgery for a Form Three student suffering from scoliosis here."),
            ("buli", "ms", "Intervensi kes buli mesti tangani kedua-dua pihak - Fadhlina", "Kuala Lumpur: Intervensi kes buli mesti menangani kedua-dua pihak, iaitu mangsa dan pelaku, dan bukan sekadar menumpukan usaha melindungi mangsa atau menghukum mereka yang bertanggungjawab, kata Menteri Pendidikan…"),
            ("buli", "en", "Fadhlina: Don't just protect bullying victims, help bullies too", KL + f"Bullying interventions must address both victims and perpetrators, rather than focusing solely on protecting victims or punishing those responsible, says Education Minister {FS}."),
            ("buli", "ms", "Intervensi kes buli perlu libatkan mangsa, pembuli - Fadhlina", ""),
            ("ulang", "ms", "Keputusan duduki semula SPM: Ia sukar, tapi saya tiada pilihan - Fadhlina", KL + f"Menteri Pendidikan, {FS}, berkata keputusan mewajibkan calon Sijil Pelajaran Malaysia (SPM) menduduki semula peperiksaan susulan kertas soalan bocor adalah amat sukar dilakukan."),
            ("ulang", "en", "'It was difficult, but I had no choice,' says Fadhlina on SPM resit", KL + f"Education Minister {FS} said the decision to require Sijil Pelajaran Malaysia (SPM) candidates to retake the affected papers following a question paper leak was extremely difficult…"),
            ("ulang", "ms", "Arah calon ulang SPM keputusan sukar, namun perlu - Fadhlina", ""),
            ("bakar", "ms", "Calon SPM buntu buku teks, nota musnah dalam kebakaran", "Port Dickson: Seorang calon sedang menduduki Sijil Pelajaran Malaysia (SPM) berdepan kesukaran apabila semua buku teks dan nota yang digunakan untuk menghadapi peperiksaan itu musnah apabila rumah didiami bersama…"),
            ("bakar", "en", "Fire destroys SPM candidate's revision notes days before exams", "PORT DICKSON: An SPM candidate is facing difficulties preparing for his remaining papers after all his textbooks and revision notes were destroyed when his family's home in Taman PD Utama here caught fire on Monday."),
        ]
        # Berita lain memberi kekerapan kata yang munasabah, seperti dalam data sebenar.
        lain = [berita(f"Topik{i} perkara{i} acara{i}", ringkasan=f"KUALA LUMPUR: Butiran{i} hal{i} {FS}") for i in range(60)]
        h = kumpulkan([berita(t, id=str(i), bahasa=bh, ringkasan=r, sumber=f"s{i}") for i, (_, bh, t, r) in enumerate(kes)]
                      + [{**b, "id": f"L{i}", "bahasa": "ms"} for i, b in enumerate(lain)])
        dapat = {}
        for (k, *_), b in zip(kes, h):
            dapat.setdefault(k, set()).add(b.get("kumpulan"))
        self.assertTrue(all(len(v) == 1 and None not in v for v in dapat.values()), dapat)
        self.assertEqual(len(set.union(*dapat.values())), 5)
        self.assertFalse(any(b.get("kumpulan") for b in h[len(kes):]))

    def test_kumpulan_ikut_kandungan(self):
        FS = "Menteri Pendidikan Datuk Seri Fadhlina Sidek"
        kes = [
            ("bilik", "1,000 murid di Johor nikmati kemudahan baharu", "Seramai 1,000 murid di SK Taman Rinting, Masai dan SK Kota Tinggi menerima 38 bilik darjah bernilai RM20.75 juta. Menteri Besar Datuk Onn Hafiz Ghazi hadir bersama Azizul Bachok."),
            ("bilik", "Projek bernilai RM20.75 juta siap sepenuhnya", "Projek 38 bilik darjah berharga RM20.75 juta itu di Taman Rinting, Masai dan Kota Tinggi, kata Onn Hafiz Ghazi. Turut hadir Azizul Bachok. Ia menampung 1,000 murid."),
            ("buli", "Fadhlina mahu tindakan segera", f"Semasa di Kuala Lumpur, {FS} berkata kes buli di Sekolah Sri Aman, Petaling melibatkan 12 murid. Hadir sama Azman Adnan dan Rosni Harun."),
            ("buku", "Fadhlina beri sumbangan", f"Semasa di Kuala Lumpur, {FS} menyerahkan 150 naskhah di Sunway Mall anjuran BookXcess. Hadir sama Emila Yusof dan Lim Guan."),
            ("tipu1", "Guru pesara rugi RM987,782 dalam skim pelaburan saham palsu", "Mangsa di Batu Pahat memindahkan wang ke akaun Maju Bina di Yong Peng, kata Shahrulanuar Mushaddat. Polis Johor menyiasat 14 transaksi selepas aduan di Rengit dan Senggarang."),
            ("tipu2", "Guru pesara rugi RM619,040 dalam skim pelaburan saham palsu", "Mangsa di Kuching memindahkan wang ke akaun Jaya Niaga di Bintulu, kata Mancha Ata. Polis Sarawak menyiasat 23 transaksi selepas aduan di Padungan dan Satok."),
        ]
        h = [berita(t, id=str(i), bahasa="ms", sumber=f"s{i}", kandungan=kata_kunci(isi)) for i, (_, t, isi) in enumerate(kes)]
        h += [berita(f"Topik{i} perkara{i}", id=f"L{i}", bahasa="ms", kandungan=kata_kunci(
            f"Semasa di Kuala Lumpur, {FS} hadir. " + " ".join(f"di Tempat{i}x{k}" for k in range(12)))) for i in range(40)]
        g = {k: b.get("kumpulan") for (k, *_), b in zip(kes[1:], kumpulkan(h)[1:])}
        self.assertEqual((h[0]["kumpulan"], g["bilik"]), (h[1]["kumpulan"],) * 2)
        self.assertEqual([g[k] for k in ("buli", "buku", "tipu1", "tipu2")], [None] * 4)
        self.assertFalse(any("fadhlina" in k for b in h for k in b["kandungan"]))  # cap sahaja, bukan nama

    def test_kandungan_diisi_sedikit_demi_sedikit(self):
        kini = dt.datetime(2026, 12, 23, tzinfo=UTC)
        b = [berita(str(i), jenis="berita", disemak=True) for i in range(15)]
        lama = berita("lama", jenis="berita", disemak=True, sumber="nst", masa=kini - dt.timedelta(days=9))
        ada = berita("ada", jenis="berita", disemak=True, sumber="nst", kandungan=[])
        self.assertEqual(len(perlu_kandungan([*b, lama, ada], kini)), 10)

    def test_sekolah_malaysia_menyebut_negara_lain(self):
        for t in ("Guru Besar SK Lui Timor dilantik Visiting Scholar di universiti China!", "Murid SK Rumbia menang pertandingan di Jepun",
                  "Guru besar terima anugerah di Singapura", "Sekolah Kebangsaan Giok terima pelawat dari Korea Selatan",
                  "Sekolah kebangsaan di sempadan Thailand dinaik taraf"):
            self.assertFalse(luar_negara(t), t)
        for t in ("South Korea's top court upholds SK chairman Chey's divorce settlement", "SK Hynix funds university labs in China",
                  "Guru besar Universitas Indonesia dilantik di Jakarta", "SK Group opens school in Vietnam"):
            self.assertTrue(luar_negara(t), t)

    def test_glosari_carian(self):
        s = (pathlib.Path(__file__).resolve().parent.parent / "laman" / "glosari.js").read_text("utf-8")
        baris = [b.split(", ") for b in s.split("`")[1].strip().split("\n")]
        for b in baris:
            self.assertGreater(len(b), 1, b)
            for i in b:
                self.assertRegex(i, r"^[a-z0-9]+(?:[ -][a-z0-9]+)*$")  # istilah terus masuk ke ungkapan nalar
        semua = [i for b in baris for i in b]
        self.assertEqual(len(semua), len(set(semua)))

    def test_fail_kalendar(self):
        t = {"tajuk": "Cuti; Penggal, 1", "nota": "Semua sekolah. " * 9, "sah": True, "sumber": [{"nama": "KPM", "url": "https://www.moe.gov.my/a"}],
             "tempoh": [{"untuk": "Kumpulan A", "mula": "2027-03-05", "tamat": "2027-03-31"}, {"mula": "2027-12-31"}]}
        a, b = (ics(t, x) for x in t["tempoh"])
        self.assertEqual(nama_fail(t, t["tempoh"][0]), "2027-03-05-cuti-penggal-1-kumpulan-a.ics")
        self.assertIn("DTSTART;VALUE=DATE:20270305\r\nDTEND;VALUE=DATE:20270401\r\nSUMMARY:Cuti\\; Penggal\\, 1 (Kumpulan A)", a)
        self.assertIn("DTEND;VALUE=DATE:20280101", b)
        self.assertEqual((a.count("BEGIN:VALARM"), b.count("BEGIN:VALARM")), (2, 1))
        self.assertLessEqual(max(len(x.encode()) for x in a.split("\r\n")), 75)
        with tempfile.TemporaryDirectory() as d:
            jana([t, {**t, "tajuk": "Belum sah", "sah": False}], pathlib.Path(d))
            self.assertEqual(len(list(pathlib.Path(d).iterdir())), 2)

    def test_pautan_tidak_selamat(self):
        self.assertIsNone(url_selamat("javascript:alert(1)"))
        self.assertEqual(hurai(rss("Guru", pautan="javascript:alert(1)"), [BH]), [])

    def test_halaman_arkib_ditolak(self):
        self.assertFalse(artikel("sekolah sabah pilihan ibu Archives", BH))
        self.assertFalse(artikel("Kurikulum Persekolahan 2027", BH))
        self.assertTrue(artikel("Guru ditahan polis selepas nahas", BH))

    def test_tajuk_huruf_besar_hanya_untuk_sumber_ditanda(self):
        t = "KPM Fokus Pembangunan Modal Insan Berkualiti"
        self.assertTrue(artikel(t, BH))
        self.assertFalse(artikel(t, {**BH, "tolak_huruf_besar": True}))

    def test_anjakan_jam(self):
        s = {**BH, "anjakan_jam": -8}
        h = hurai(rss("Guru baharu", pautan="https://www.bharian.com.my/a"), [], s)
        self.assertEqual(h[0]["masa"], dt.datetime(2026, 12, 21, 17, tzinfo=UTC))

    def test_laman_kpm(self):
        s = {"id": "kpm", "domain": ["moe.gov.my"]}
        h = hurai_kpm(b'''<div class="tab-post item p-border"><h4><span>PENTING</span>
            <a href="bap-2027" timestamp="2026-12-23">Kenyataan Media BAP</a></h4><p class="meta"> 16 Dis 2026 </p>
            </div><a href="ucapan">Daripada : Orang awam 17 Dis 2026</a>''', s)
        self.assertEqual([(b["tajuk"], b["url"]) for b in h],
                         [("Kenyataan Media BAP", "https://www.moe.gov.my/bap-2027")])
        self.assertEqual(h[0]["masa"], dt.datetime(2026, 12, 15, 16, tzinfo=UTC))
        with self.assertRaises(ValueError):
            hurai_kpm(b"<html></html>", s)

    def test_kategori_luar_dalam_suapan(self):
        d = rss("Empat remaja didakwa pukul murid sekolah", pautan="https://www.bharian.com.my/a?utm_source=rss").replace(
            b"<pubDate>", b"<category>LUAR NEGARA</category><pubDate>")
        h = hurai(d, [], BH)
        self.assertEqual(h[0]["url"], "https://www.bharian.com.my/a")
        g = gabung(h + [berita("Kelas baharu di sekolah kami")], dt.datetime(2026, 12, 23, tzinfo=UTC), tapis_luar=False)
        self.assertEqual({b["tajuk"]: bool(b["luar"]) for b in g},
                         {"Empat remaja didakwa pukul murid sekolah": True, "Kelas baharu di sekolah kami": False})

    def test_carian_bahagian_luar_hanya_melabel(self):
        g = gabung([berita("Murid redah banjir ke sekolah"),
                    berita("Murid redah banjir ke sekolah", url="https://b.my/2", bahagian_luar=True, tanda_sahaja=True),
                    berita("Sekolah lain di sana", bahagian_luar=True, tanda_sahaja=True)],
                   dt.datetime(2026, 12, 23, tzinfo=UTC), tapis_luar=False)
        self.assertEqual([(b["tajuk"], b["luar"]) for b in g], [("Murid redah banjir ke sekolah", "bahagian")])

    def test_ditolak_disimpan_dan_boleh_diterima_manual(self):
        kini, t = dt.datetime(2026, 12, 23, tzinfo=UTC), "Sekolah pilihan ramai"
        tolak = []
        self.assertEqual(gabung([berita(t), berita(t, url="https://b.my/9")], kini, ditolak=tolak), [])
        self.assertEqual([b["sebab"] for b in tolak], ["tiada kata sokongan"])
        self.assertEqual(len(gabung([berita(t)], kini, terima_manual=[t])), 1)

    def test_dibuang_oleh_pengurus(self):
        kini, tolak = dt.datetime(2026, 12, 23, tzinfo=UTC), []
        g = gabung([berita("Artis – belajar macam murid tadika"), berita("Artis - belajar macam murid tadika", url="https://news.google.com/x"),
                    berita("Murid tadika terima bantuan")], kini, ditolak=tolak, buang_manual=["Artis – belajar macam murid tadika"])
        self.assertEqual([b["tajuk"] for b in g], ["Murid tadika terima bantuan"])
        self.assertEqual([b["sebab"] for b in tolak], ["dibuang oleh pengurus"])

    def test_gabung_manual(self):
        from kumpulan import kumpulkan
        masa = dt.datetime(2026, 12, 26, tzinfo=UTC)
        b = lambda i, t, bhs: {"id": i, "tajuk": t, "sumber": i, "masa": masa, "bahasa": bhs, "ringkasan": ""}
        senarai = [b("a", "Board seeks marker", "en"), b("b", "Lembaga cari pemeriksa kertas", "ms"), b("c", "Murid terima beg sekolah", "ms")]
        kumpulkan(senarai)
        self.assertFalse(any("kumpulan" in x for x in senarai))
        kumpulkan(senarai, [["Lembaga cari pemeriksa kertas", "Board seeks marker", "Tajuk yang tiada"]])
        self.assertEqual([x.get("kumpulan") for x in senarai], ["b", "b", None])
        senarai[0]["ringkasan"], senarai[0]["disemak"] = "The board seeks a marker.", True
        for pertama, lain in (("Lembaga cari pemeriksa kertas", "Board seeks marker"), ("Board seeks marker", "Lembaga cari pemeriksa kertas")):
            kumpulkan(senarai, [[pertama, lain]])
            self.assertEqual([x["tajuk"] for x in senarai if x.get("utama")], [pertama])

    def test_pisah_manual(self):
        from kumpulan import kumpulkan
        masa = dt.datetime(2026, 12, 26, tzinfo=UTC)
        b = lambda i, t: {"id": i, "tajuk": t, "sumber": i, "masa": masa, "bahasa": "ms", "ringkasan": ""}
        t = "Bantuan persekolahan murid asnaf Klang diagihkan"
        senarai = [b("a", t), b("b", t + " awal"), b("c", "Urusan kementerian seperti biasa")]
        kumpulkan(senarai)
        self.assertEqual(senarai[0]["kumpulan"], senarai[1]["kumpulan"])
        kumpulkan(senarai, (), [t + " awal"])
        self.assertFalse(any("kumpulan" in x for x in senarai))
        kumpulkan(senarai, [["Urusan kementerian seperti biasa", t + " awal"]], [t + " awal"])
        self.assertEqual([x.get("kumpulan") for x in senarai], [None, "c", "c"])

    def test_gabungan_ragu(self):
        from kumpulan import gabungan_ragu
        masa = dt.datetime(2026, 12, 26, tzinfo=UTC)
        b = lambda i, t, **k: {"id": i, "tajuk": t, "sumber": i, "masa": masa, "bahasa": "ms", "ringkasan": "", "kumpulan": "a", **k}
        t = "Bantuan persekolahan murid asnaf Klang diagihkan"
        senarai = [b("c", "Urusan kementerian seperti biasa"), b("a", t, utama=True), b("b", t + " awal")]
        self.assertEqual(gabungan_ragu(senarai), [[["a", "b"], ["c"]]])
        self.assertEqual(gabungan_ragu(senarai, [["Urusan kementerian seperti biasa", t]]), [])  # sudah disahkan
        self.assertEqual(gabungan_ragu(senarai[1:]), [])
        self.assertEqual(gabungan_ragu([b(i, x, rasmi="k") for i, x in (("a", t), ("c", "Urusan kementerian seperti biasa"))]), [])

    def test_halaman_hasil_carian(self):
        import tapisan
        for t in ("MoHE - Search - Results from #260", "KPM | Carian", "Hasil carian: guru sekolah", "Search results for school"):
            self.assertEqual(tapisan.nilai(t), (None, "halaman hasil carian, bukan berita"), t)
        for t in ("Google setuju bayar AS$1 bilion, benarkan sekolah sekat ciri AI dalam carian", "KPM umum keputusan SPM 2026",
                  "Search for missing student continues, says school"):
            self.assertNotEqual(tapisan.nilai(t)[1], "halaman hasil carian, bukan berita", t)

    def test_buang_salinan_berawalan(self):
        kini = dt.datetime(2026, 12, 27, tzinfo=UTC)
        t = "Abang janji beli kelengkapan sekolah murid tadika"
        calon = [berita("[VIDEO] " + t, url="https://a/1"), berita(t + " | 27 Disember", url="https://a/2"),
                 berita("Murid tadika terima bantuan sekolah", url="https://a/3")]
        for b in calon:
            b["masa"] = kini
        self.assertEqual([b["tajuk"] for b in gabung(calon, kini, buang_manual=[t])], ["Murid tadika terima bantuan sekolah"])
        self.assertEqual(len(gabung(calon, kini, buang_manual=["Murid tadika"])), 3)  # terlalu pendek untuk padanan sebahagian

    def test_kisah_kematian_dan_khalwat(self):
        import tapisan
        duka, khalwat = "kisah kematian yang hanya menyebut persiapan sekolah", "khalwat atau kesalahan peribadi"
        for t, r in (("'Abang janji nak balik beli kelengkapan sekolah kami, tak sangka jenazahnya yang pulang'", ""),
                     ("Hasrat beli kelengkapan sekolah adik tidak kesampaian", "KOTA BHARU: Adik kepada Allahyarham Prebet yang ditemui lemas"),
                     ("Perbualan persiapan buka sekolah anak kenangan terakhir ibu", "Suaminya maut dalam kemalangan")):
            self.assertEqual(tapisan.nilai(t, r), (None, duka), t)
        self.assertEqual(tapisan.nilai("Penuntut universiti dicekup khalwat di hotel"), (None, khalwat))
        for t, r in (("Anak yatim terima bantuan barang sekolah", "Jika arwah bapa masih ada"),
                     ("Murid maut ditimpa almari ketika beli kelengkapan sekolah", ""), ("Ibu bapa mula beli kelengkapan sekolah", ""),
                     ("Universiti anjur program kesedaran khalwat di kampus", "")):
            self.assertNotIn(tapisan.nilai(t, r)[1], (duka, khalwat), t)

    def test_serangan_perang_luar_negara(self):
        kini = dt.datetime(2026, 12, 27, tzinfo=UTC)
        def sebab(t, ringkasan="", luar=True):
            tolak = []
            b = {**berita(t, url="https://a/1", lokasi="luar" if luar else "my"), "ringkasan": ringkasan, "masa": kini, "isi_sokong": True}
            gabung([b], kini, ditolak=tolak)
            return tolak[0]["sebab"] if tolak else None
        perang = "serangan perang di luar negara"
        for t in ("7 maut, 60 cedera dalam serangan ke atas sekolah di Taiz, Yaman", "Tujuh maut, 60 cedera sekolah dibedil",
                  "Missile attack on primary school in Ukraine: 12 students killed"):
            self.assertEqual(sebab(t), perang, t)
        self.assertNotEqual(sebab("Three students killed in attack on school in Sweden", "A teen armed with a knife"), perang)
        self.assertNotEqual(sebab("Iran arah semua sekolah adakan kelas dalam talian akibat perang"), perang)
        self.assertNotEqual(sebab("Pelajar maut dalam kes buli di sekolah Jakarta"), perang)
        self.assertNotEqual(sebab("Murid dedah ancaman bom sekolah dibom", luar=False), perang)

    def test_carian_tajuk(self):
        from kumpul import senarai_suapan
        konfig = {"sumber": [], "carian": {}, "tempoh": "7d", "carian_luar": [], "carian_rencana": [], "carian_khas": [],
                  "carian_tajuk": [["Jangan mudah mengalah", "site:a.com", "ms"]]}
        (_, url, tetap), = senarai_suapan(konfig)
        self.assertIn("intitle%3A%22Jangan+mudah+mengalah%22", url)
        self.assertIn("site%3Aa.com", url)
        self.assertIsNone(tetap)

    def test_rencana_memetik_kajian_luar_negara(self):
        from kumpul import asal_luar
        b = lambda t, r, jenis: {"sumber": "rtm", "tajuk": t, "ringkasan": r, "url": "https://a/1", "lokasi": "luar", "jenis": jenis}
        t = "Kenapa anak senang dengar kata cikgu dari ibu bapa?"
        self.assertIsNone(asal_luar(b(t, "Kalau cikgu suruh, sekali cakap terus buat.", "rencana")))
        self.assertEqual(asal_luar(b("Why are students in South Korea protesting?", "", "rencana")), "isi")
        self.assertEqual(asal_luar(b("Why are students protesting?", "Thousands marched in Seoul.", "rencana")), "isi")
        self.assertEqual(asal_luar(b(t, "", "berita")), "isi")

    def test_tempat_malaysia_di_awal_berita(self):
        from kumpul import asal_luar
        from lokasi import lokasi_isi
        isi = " Pelajar perlu kuasai Mandarin kerana China, Jepun dan Korea Selatan rakan dagang utama. China terbesar."
        self.assertEqual(lokasi_isi("Pelajar perlu kuasai bahasa", "Kuala Lumpur:" + isi), "my")
        self.assertEqual(lokasi_isi("Pelajar perlu kuasai bahasa", "Beijing:" + isi), "luar")
        b = {"sumber": "hmetro", "tajuk": "Pelajar perlu kuasai bahasa", "url": "https://x", "lokasi": "luar"}
        self.assertIsNone(asal_luar({**b, "ringkasan": "Kuala Lumpur:" + isi}))
        self.assertEqual(asal_luar({**b, "ringkasan": "Beijing:" + isi}), "isi")

    def test_rempit_tanpa_kaitan_sekolah(self):
        import tapisan
        sebab = "rempit atau lumba haram tanpa kaitan sekolah"
        for t in ("Empat pelajar perempuan ditahan jadi mat rempit", "Pelajar 14 tahun ditahan sertai lumba haram",
                  "Pelajar kolej sertai perlumbaan haram", "Four students detained for illegal street racing"):
            self.assertEqual(tapisan.nilai(t), (None, sebab), t)
        for t in ("KPM lancar program cegah murid merempit", "Sekolah anjur kempen elak pelajar terlibat lumba haram",
                  "Murid juara lumba lari peringkat sekolah", "Pelajar cemerlang SPM terima anugerah"):
            self.assertNotEqual(tapisan.nilai(t)[1], sebab, t)
        self.assertIsNotNone(tapisan.nilai("KPM lancar program cegah murid merempit")[0])

    def test_isu_guru_luar_frasa(self):
        import tapisan
        for t in ("Former teacher wins award for training dogs in Japan", "Student praises teacher after marathon training in US",
                  "Guru yoga di India dakwa standard hidup lebih baik"):
            self.assertFalse(tapisan.ISU_LUAR.search(t), t)
        for t in ("More than 11,000 English teachers in Vietnam fail to meet standards", "Indonesia: separuh guru tidak berkelayakan",
                  "Unqualified teachers hired in rural India", "Japan expands teacher training", "New standards for primary teachers in Vietnam",
                  "Ribuan guru di Vietnam gagal capai standard"):
            self.assertTrue(tapisan.ISU_LUAR.search(t), t)

    def test_hiburan_dan_luar_negara_tanpa_isu(self):
        kini, tolak = dt.datetime(2026, 12, 23, tzinfo=UTC), []
        g = gabung([berita("Artis kongsi kisah murid tadika", url="https://www.utusan.com.my/gaya/hiburan/2026/12/a/"),
                    berita("Pelakon sumbang bantuan sekolah", hiburan=True),
                    berita("Murid 12 tahun teka hari sepantas kilat", bahagian_luar=True),
                    berita("Murid Malaysia menang di pesta buku", bahagian_luar=True),
                    berita("Kemboja tangani kekurangan guru sekolah", lokasi="luar"),
                    berita("Rencana murid di sana", bahagian_luar=True, penulis="Ali"),
                    berita("Murid 12 tahun menang pertandingan sekolah")], kini, ditolak=tolak)
        self.assertEqual({b["tajuk"] for b in g}, {"Murid Malaysia menang di pesta buku", "Kemboja tangani kekurangan guru sekolah",
                                                   "Rencana murid di sana", "Murid 12 tahun menang pertandingan sekolah"})
        self.assertEqual(sorted(b["sebab"] for b in tolak), ["bahagian hiburan"] * 2 + ["berita luar negara tanpa isu pendidikan"])
        for t in ("Yogyakarta police probe alleged school bullying", "Students using smart glasses in exams", "Universiti Jepun perkenal kuota"):
            self.assertTrue(ISU_LUAR.search(t), t)
        for t in ("More than 11,000 English teachers in Vietnam fail to meet standards", "Indonesia: separuh guru tidak berkelayakan",
                  "Singapore students top PISA rankings", "Tahap penguasaan matematik murid Thailand merosot"):
            self.assertTrue(ISU_LUAR.search(t) and kategorikan(t) is not None, t)
        for t in ("Teacher in China dances with students", "Guru di Jepun jadi model"):
            self.assertFalse(ISU_LUAR.search(t), t)
        self.assertFalse(ISU_LUAR.search("Potong bulu mata sebelum jawab peperiksaan"))

    def test_penipuan_dan_sesat(self):
        for t in ("Retired Kuching teacher cheated of RM619,040 in bogus share investment scheme", "Guru pesara rugi RM200,000 ditipu skim pelaburan",
                  "Pelajar kerugian RM10,000 ditipu love scam", "Dua mahasiswa sesat ketika mendaki Gunung Ledang ditemui selamat",
                  "Two UMT students found safe after going missing while hiking at Bukit Maras"):
            self.assertIsNone(kategorikan(t), t)
        for t in ("Pelajar ditipu tawaran biasiswa palsu", "Murid sesat semasa program perkhemahan sekolah di Gunung Ledang",
                  "Universiti ingatkan pelajar elak jadi mangsa scam", "Guru bimbang murid hilang minat belajar",
                  "KPM beri taklimat elak penipuan kepada guru", "SMK Bukit Jelutong hilang status sekolah kluster", "Murid hilang di Bukit Mertajam ditemui selamat"):
            self.assertIsNotNone(kategorikan(t), t)

    def test_projek_dan_pencapaian_sekolah(self):
        for t in ("32 projek infrastruktur sekolah di Pulau Pinang siap awal", "Rural school bags several technology awards",
                  "Bangunan sekolah usang dinaik taraf", "Pelajar luar bandar johan pertandingan inovasi"):
            self.assertIsNotNone(kategorikan(t), t)
        for t in ("Sekolah pilihan ramai", "Pelajar menang pingat emas kejohanan badminton"):
            self.assertIsNone(kategorikan(t), t)

    def test_isi_artikel_menyokong(self):
        kini, t = dt.datetime(2026, 12, 23, tzinfo=UTC), "Sekolah pilihan ramai"
        self.assertTrue(isi_sokong("Ibu bapa menghantar anak ke sekolah itu"))
        self.assertFalse(isi_sokong("Sekolah itu dan sekolah lain"))
        g = gabung([berita(t, isi_sokong=True)], kini)
        self.assertEqual(g[0]["kategori"], ["sekolah"])
        self.assertEqual(gabung([berita(t, isi_sokong=False)], kini), [])
        # Tapisan sukan, promosi dan tragedi tetap terpakai.
        self.assertEqual(gabung([berita("Pelajar lemas di sungai", isi_sokong=True)], kini), [])

    def test_kumpulkan_laporan_sama(self):
        def b(i, tajuk, sumber="kosmo", jam=0, bhs="ms"):
            return {"id": str(i), "tajuk": tajuk, "sumber": sumber, "bahasa": bhs,
                    "masa": dt.datetime(2026, 12, 21, tzinfo=UTC) + dt.timedelta(hours=jam)}
        h = kumpulkan([
            b(1, "SPM bocor: 3 guru dibenar diikat jamin RM30,000 seorang", jam=2),
            b(2, "Kes SPM Bocor: Tiga guru dibenar ikat jamin RM30,000 seorang", "awani"),
            b(3, "SPM bocor: Mahkamah tetapkan 21 Dis dengar permohonan jaminan tiga guru", "sinar"),
            b(4, "SPM bocor: 3 guru dibenar diikat jamin RM30,000 seorang", "utusan", 72),
            b(5, "Surat Siaran Kementerian Pendidikan Bilangan 3 Tahun 2026", "kpm"),
            b(6, "Surat Siaran Kementerian Pendidikan Bilangan 4 Tahun 2026", "kpm")])
        self.assertEqual([x.get("kumpulan") for x in h], ["1", "1", None, None, None, None])

        # Dwibahasa, dan laporan yang belum dibaca mengikut lokasi laporan yang sudah disahkan.
        h = kumpulkan(samakan_lokasi([
            b(1, "Tiga guru didakwa lakukan amang seksual fizikal terhadap pelajar sekolah", "sinar"),
            b(2, "Three school teachers face physical sexual assault charges", "thestar", bhs="en"),
            {**b(3, "Guru didenda lekat pita pada mulut murid tadika", "utusan"), "lokasi": "luar", "luar": "isi"},
            b(4, "Guru lekat pita pelekat pada mulut murid didenda", "sinar")]))
        self.assertEqual([bool(x.get("kumpulan")) for x in h], [True] * 4)
        self.assertEqual(h[0]["kumpulan"], h[1]["kumpulan"])
        self.assertEqual(h[3]["luar"], "laporan lain")

    def test_laporan_dibaca_diutamakan(self):
        def b(i, tajuk, **k):
            return {"id": i, "tajuk": tajuk, "sumber": i, "bahasa": "ms", "masa": dt.datetime(2026, 12, 21, tzinfo=UTC), **k}
        h = kumpulkan([b("awani", "Tiga guru kes SPM bocor dibenar ikat jamin RM30,000"),
                       b("kosmo", "Tiga guru kes SPM bocor dibenar ikat jamin RM30,000 seorang", disemak=True)])
        self.assertEqual([bool(x.get("utama")) for x in h], [False, True])

    def test_percanggahan_ikut_kpm_dan_majoriti(self):
        def b(i, tajuk, sumber):
            return {"id": i, "tajuk": tajuk, "sumber": sumber, "bahasa": "ms", "masa": dt.datetime(2026, 12, 16, tzinfo=UTC)}
        h = kumpulkan(kaitkan_kpm([
            b("awani", "Bantuan awal persekolahan mula diagihkan 4 Januari 2027", "awani"),
            b("utusan", "BAP RM200 setiap murid mula disalur 10 Januari", "utusan"),
            b("hmetro", "BAP RM200 untuk murid mula disalurkan 10 dan 11 Januari 2027", "hmetro"),
            b("kpm", "Kenyataan Media Penyaluran Bantuan Awal Persekolahan (BAP) Dengan Kadar RM200 Seorang Murid", "kpm")]
            + [b(f"x{i}", f"Perkara lain {i} tentang topik{i}", "nst") for i in range(40)]))
        d = {x["id"]: x for x in h}
        self.assertTrue(d["awani"]["tarikh_lain"])
        self.assertFalse(d["awani"].get("utama"))
        self.assertEqual(d["utusan"]["rasmi"], "kpm")
        self.assertNotIn("kumpulan", d["kpm"])
        self.assertEqual(tarikh("mula Jan 10"), tarikh("mula 10 Januari"))

    def test_gabung(self):
        kini = dt.datetime(2026, 12, 23, tzinfo=UTC)
        h = gabung([
            berita("KPM umum cuti sekolah"),
            berita("KPM umum cuti sekolah!", url="https://b.my/1", terus=True),
            berita("Sekolah lama", masa=kini - dt.timedelta(days=31)),
            berita("Kelas masa depan di sekolah", masa=kini + dt.timedelta(hours=8)),
        ], kini)
        self.assertEqual([b["tajuk"] for b in h], ["Kelas masa depan di sekolah", "KPM umum cuti sekolah!"])
        self.assertEqual(h[0]["masa"], kini)

    def test_penulis_dan_rencana_pilihan(self):
        for n in ("DR. ANUAR AHMAD", "Anuar Ahmad"):
            self.assertEqual(penulis_pilihan([n], ["Dr. Anuar Ahmad"]), "Dr. Anuar Ahmad")
        for n in ("Zahra Ahmad", "Khairul Anuar Ahmad", ""):
            self.assertIsNone(penulis_pilihan([n], ["Dr. Anuar Ahmad"]))
        p = {"tajuk": "Guru pemacu reformasi", "url": "https://a.my/1", "sumber": "utusan", "ringkasan": "",
             "masa": "2025-05-11T00:00:00Z", "penulis": "Dr. Anuar Ahmad"}
        h = tambah_pilihan([], [p])
        self.assertEqual((h[0]["jenis"], h[0]["kategori"]), ("rencana", ["guru"]))
        self.assertEqual(len(tambah_pilihan(h, [p])), 1)

    def test_nama_penulis_pada_halaman(self):
        def p(h, tajuk="Tajuk"):
            return penulis_pilihan(nama_penulis({}, h, tajuk), ["Dr. Nor Nazrina Mohamad Nazry", "Muhammad Noor Abdul Aziz"])
        self.assertEqual(p("<b>Oleh :</b><br>Dr Nor Nazrina Mohamad Nazry<p>Tahun baharu</p>"), "Dr. Nor Nazrina Mohamad Nazry")
        self.assertEqual(p("<p>* Assoc Prof Dr Muhammad Noor Abdul Aziz and Dr Siti Noor are with UUM</p>"), "Muhammad Noor Abdul Aziz")
        self.assertEqual(p("", "Learners — Zurina Hamid & Muhammad Noor Abdul Aziz"), "Muhammad Noor Abdul Aziz")
        self.assertEqual(p("<p>pendirian rasmi RTM.</p><p>Dr. Nor Nazrina Mohamad Nazry,</p>"), "Dr. Nor Nazrina Mohamad Nazry")
        self.assertIsNone(p("<p>Menurut Dr Nor Nazrina Mohamad Nazry, murid perlu berfikir.</p>"))

    def test_halaman_indeks_ditolak(self):
        x = lambda t: (f'<item><title>{t} - Portal Berita RTM</title><link>https://news.google.com/rss/articles/x</link>'
                       '<pubDate>Tue, 22 Dec 2026 01:00:00 GMT</pubDate><source url="https://berita.rtm.gov.my">Portal Berita RTM</source></item>')
        s = [{"id": "rtm", "domain": ["berita.rtm.gov.my"]}]
        data = "<rss><channel>" + x("Senarai berita terkini SPM - Page 6") + x("Hampir 20,000 guru dilatih sebagai jurulatih utama") + "</channel></rss>"
        self.assertEqual([b["tajuk"] for b in hurai(data.encode(), s)], ["Hampir 20,000 guru dilatih sebagai jurulatih utama"])

    def _b(self, tajuk, sumber, masa, **x):
        return {"id": tajuk + sumber, "tajuk": tajuk, "url": f"https://{sumber}.my/{tajuk}", "sumber": sumber, "masa": masa,
                "bahasa": "ms", "jenis": "berita", "kategori": ["murid"], "ringkasan": "", **x}

    def test_jejak_isu(self):
        isu = [{"id": "spm", "tajuk": "SPM", "terang": "", "mesti": ["bocor", "SPM"]}]
        B = [self._b("Kertas SPM bocor", s, "2026-12-20T02:00:00Z", kumpulan="g", utama=s == "utusan") for s in ("nst", "utusan", "kosmo")]
        B += [self._b("SPM bocor lagi", s, "2026-12-21T02:00:00Z", kumpulan="h") for s in ("nst", "utusan", "kosmo")]
        B += [self._b("Paip bocor", "nst", "2026-12-21T02:00:00Z"), self._b("SPM bocor", "nst", "2026-12-21T02:00:00Z", luar="tajuk"),
              self._b("Pendapat SPM bocor", "sinar", "2026-12-21T02:00:00Z", jenis="rencana")]
        j = jejak(B + B, isu)[0]  # berita yang sama dalam arkib tidak dikira dua kali
        self.assertEqual((j["laporan"], j["portal"], [h["tarikh"] for h in j["hari"]], len(j["rencana"])), (6, 3, ["2026-12-21", "2026-12-20"], 1))
        self.assertEqual((j["hari"][1]["peristiwa"][0]["sumber"], len(j["hari"][1]["peristiwa"][0]["lain"])), ("utusan", 2))

    def test_cadangan_tarikh(self):
        k = lambda t: [c["tarikh"] for c in cadangan_tarikh([self._b(t, "nst", "2026-12-20T02:00:00Z")], dt.datetime(2026, 12, 23, tzinfo=UTC))]
        self.assertEqual(k("Bantuan mula disalur 10 Januari"), ["2027-01-10"])
        self.assertEqual(k("Permohonan dibuka 31 Februari"), [])
        self.assertEqual(k("Bantuan mula disalur 10 Disember"), [])
        self.assertEqual(k("Mahkamah tetapkan 20 Januari tarikh sebutan kes"), [])

    def test_fail_tarikh_penting(self):
        for t in json.loads((pathlib.Path(__file__).resolve().parent.parent / "laman" / "tarikh.json").read_text("utf-8")):
            self.assertTrue(t["tajuk"] and t["sumber"] and isinstance(t["sah"], bool))
            for s in t["sumber"]:
                self.assertTrue(s["nama"] and s["url"].startswith("https://"), t["tajuk"])
            for x in t["tempoh"]:
                mula = dt.date.fromisoformat(x["mula"])
                self.assertLessEqual(mula, dt.date.fromisoformat(x.get("tamat", x["mula"])), t["tajuk"])

    def test_arkib_bulanan(self):
        def b(tajuk, masa, **k):
            return {"id": tajuk, "tajuk": tajuk, "masa": masa, **k}

        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)

            def baca(bulan):
                return json.loads((d / f"{bulan}.json").read_text("utf-8"))["berita"]

            # 31 Disember 17:00 UTC ialah 1 Januari waktu Malaysia.
            simpan_arkib([b("Berita lama sekolah", "2026-12-02T00:00:00Z"), b("Kini ditapis", "2026-12-28T00:00:00Z"),
                          b("Tahun baharu", "2026-12-31T17:00:00Z")], dt.datetime(2026, 12, 31, 18, tzinfo=UTC), d)
            i = simpan_arkib([b("Tahun baharu", "2026-12-31T17:00:00Z", luar="tajuk")],
                             dt.datetime(2027, 1, 10, tzinfo=UTC), d)
            self.assertEqual(i, [{"bulan": "2027-01", "bil": 1}, {"bulan": "2026-12", "bil": 1}])
            self.assertEqual([x["tajuk"] for x in baca("2026-12")], ["Berita lama sekolah"])
            self.assertEqual(baca("2027-01")[0]["luar"], "tajuk")
            # Berbulan-bulan kemudian, arkib kekal walaupun tiada lagi berita bulan itu di paparan utama.
            i = simpan_arkib([], dt.datetime(2027, 6, 1, tzinfo=UTC), d)
            self.assertEqual([x["bil"] for x in i], [1, 1])


if __name__ == "__main__":
    unittest.main()
