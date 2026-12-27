"""Peraturan tapisan dan pengkategorian berita pendidikan."""
import re

NEGERI = (r"johor|kedah|kelantan|melaka|negeri sembilan|pahang|perak|perlis|pulau pinang|"
          r"penang|sabah|sarawak|selangor|terengganu|kuala lumpur|labuan|putrajaya")


def _re(corak):
    return re.compile(r"\b(?:" + corak + r")\b", re.I)


# Frasa yang mengandungi kata kunci tetapi bukan berita pendidikan. Dibuang sebelum padanan.
BUANG = _re(r"guru silat|guru spiritual|guru yoga|guru zumba|guru nanak|mahaguru|gurudwara|"
            r"old[- ]school|bekas guru besar umno|sekolah memandu|driving school")

# Singkatan jabatan pendidikan negeri dan wilayah, contohnya JPNS, JPNPP dan JPWPKL.
JPN = r"jpn(?:j|k|m|ns|p|pk|pn|pp|ps|s|swk|t)?|jpwp(?:kl|l|p)?"

# Kata tegas: satu dalam tajuk sudah memadai.
TEGAS = _re(
    r"kementerian pendidikan|kpm|menteri pendidikan|ministry of education|education minist(?:er|ry)|moe|"
    r"pendidikan tinggi|kpt|mohe|higher education|fadhlina|"
    r"jabatan pendidikan|pejabat pendidikan(?: daerah)?|education department|district education office|"
    r"pendidik|sk|smk|sjkc|sjkt|tadika|prasekolah|tabika|murid|mahasiswa|siswazah|guru besar|perguruan|"
    r"universiti|politeknik|kolej|matrikulasi|asasi|ptptn|"
    r"spm|stpm|stam|pt3|upsr|pbs|muet|peperiksaan|silibus|kurikulum|"
    r"educators?|pupils?|undergraduates?|teachers?|teaching|universit(?:y|ies)|college|polytechnic|"
    r"matriculation|kindergartens?|preschools?|syllabus|curriculum")

# Kata longgar: muncul juga dalam iklan, trafik dan perniagaan, jadi perlu kata SOKONGAN.
LONGGAR = _re(r"pendidikan|persekolahan|sekolah|pelajar|education|schools?|schooling|students?")
SOKONGAN = _re(
    # dasar dan pentadbiran
    r"dasar|dewan (?:rakyat|negara)|teach|taught|sistem pendidikan|akta|act|belanjawan|budget|peruntuk(?:an)?|kemasukan|pendaftaran|daftar|takwim|"
    r"kalendar|penggal|timetable|perubahan|sesi|malaysian education|future of education|hope for education|"
    r"tahun (?:satu|enam)|enam tahun|six-year-olds?|year one|cohort|kohort|tingkatan|form (?:six|one|four|five)|"
    r"mrsm|sbp|tahfiz|uec|tvet|stem|robotics|inklusif|inclusive|" + JPN + r"|ppd|"
    # pembelajaran dan kehidupan sekolah
    r"kelas|sekelas|bilik darjah|class(?:room|mate)s?|mengajar|diajar|didik|exams?|meniru|kampus|campus|asrama|"
    r"kokurikulum|sukan pilihan|pilihan sukan|perpustakaan|stres|cope|academic|akademik|cemerlang|anugerah|"
    # projek dan pencapaian sekolah
    r"pisa|timss|penguasaan|proficiency|literacy|numeracy|learning outcomes?|"
    r"projek|projects?|infrastruktur|infrastructure|bangunan|buildings?|naik taraf|dinaik taraf|upgrad(?:e|es|ed|ing)|"
    r"awards?|johan|menang|memenangi|juara|wins?|won|"
    # kebajikan dan bantuan
    r"bantuan|bantu|aid|assistance|vouchers?|baucar|biasiswa|scholarships?|sumbangan|zakat|elaun|yuran|asnaf|"
    r"b40|miskin|tercicir|berhenti sekolah|sambung belajar|kos persediaan|kelengkapan|(?:baju|kasut|barang) sekolah|"
    r"kembali ke sekolah|jom ke sekolah|buka sekolah|boost for students|back[- ]to[- ]school|"
    # keselamatan, disiplin dan kes
    r"disiplin|buli|bullying|keganasan|violence|keselamatan|selamat|safety|sekolah henry gurney|henry gurney school|"
    r"maut|death|lemas|bunuh|cederakan|rusuhan|saman|banjir|siasat|sindiket|perkauman|"
    r"kantin|makanan sekolah|school (?:cooked )?food|kartel|cartel|tenders?|pekerja sosial|kaunselor|"
    r"uitm|uum|ukm|usm|upm|utm|ums|unimas|upsi|unimap|uthm|utem|umt|umk|uiam|uptm")
# Dibuang sebelum padanan: "cuti sekolah" sahaja biasanya berita trafik, promosi atau pelancongan.
CUTI = _re(r"(?:musim |sempena )?cuti sekolah|school holidays?")
PROMOSI = _re(r"takaful|insurans|insurance|pakej percutian|promosi|business forum|forum perniagaan|"
              r"biotec\w*|smartphones?|telefon pintar baharu|honor pad.*")

# Tragedi dan jenayah yang kebetulan melibatkan pelajar atau guru, tanpa kaitan langsung dengan pendidikan.
NAHAS = _re(r"nahas|kemalangan|langgar(?: lari)?|dilanggar|melanggar|dirempuh|merempuh|pandu laju|lori|lorry|crash(?:es)?|"
            r"accident|rams?|hit[- ]and[- ]run|lemas|drown(?:s|ed)?|motosikal|motorcycles?|road rage")
JENAYAH = _re(r"bunuh|rogol|dadah|drugs?|rompak|samun|curi|culik|tikam|tembak|maut|mati|jaminan|ikat jamin|bail|murder|"
              r"rape[ds]?|stab(?:s|bed|bing)?|shot|robbery|kidnap\w*|penyakit kelamin|kahwin lari")
KAITAN_NAHAS = _re(r"bas sekolah|van sekolah|school (?:bus|van)|(?:kawasan|perkarangan|depan|dalam|luar) sekolah|asrama|hostel|"
                   r"rombongan|lawatan|kokurikulum|kpm|kementerian pendidikan|education ministry|keselamatan (?:murid|pelajar)")
KAITAN = _re(r"sekolah|sekelas|schools?|classmates?|guru|cikgu|teachers?|pengetua|asrama|hostel|tahfiz|kpm|kementerian pendidikan|"
             r"education|pendidikan|spm|stpm|peperiksaan|buli|bully\w*|bullied|kampus|campus|pensyarah|lecturers?|jpn|ppd")
# Penipuan wang yang mangsanya kebetulan guru, pesara atau pelajar.
TIPU = _re(r"scam(?:s|med|mers?)?|bogus|cheated (?:of|out of)|swindled?|conned|fraud|love scam|ditipu|tertipu|penipuan|diperdaya|"
           r"terpedaya|skim (?:pelaburan|cepat kaya)|pelaburan (?:saham )?(?:palsu|tidak wujud)|(?:investment|phone|job) scheme")
KAITAN_TIPU = _re(r"sekolah|schools?|universit\w+|kolej|college|kampus|campus|institusi|kpm|kpt|kementerian pendidikan|"
                  r"education (?:ministry|minister)|jpn|ppd|biasiswa|scholarships?|ptptn|yuran|(?:tuition|school) fees|"
                  r"pinjaman pelajar\w*|student loans?|kemasukan|admissions?|spm|stpm|peperiksaan|exams?|sijil|ijazah|degrees?|"
                  r"kertas soalan|bantuan awal|bap|literasi|kesedaran|awareness")
# Sesat atau hilang semasa aktiviti peribadi. Program sekolah atau universiti tetap diterima.
HILANG = _re(r"sesat|hilang|missing|lost|stranded|terkandas")
REKREASI = _re(r"mendaki|pendaki(?:an)?|hik(?:e|es|ing|ers?)|climb(?:ing|ers?)?|(?:di|dalam|in|at) (?:hutan|gunung|jungle|forest)|on (?:bukit|gunung|mount)|air terjun|waterfall|"
               r"berkelah|picnic|berkhemah|camping|berkayak|kayak\w*|snorkel\w*|menyelam|diving|memancing|fishing")
KAITAN_PROGRAM = _re(r"program\w*|kursus|perkhemahan|(?:school|university) (?:trip|camp)|kem|ekspedisi|expedition|field trip")
# Merempit dan lumba haram: ditolak kecuali tajuk menyebut sekolah, guru atau KPM, contohnya program pencegahan.
REMPIT = _re(r"(?:me)?rempit|(?:per)?lumba(?:an)?(?: \w+)? haram|(?:illegal|street) (?:\w+ )?rac(?:e|es|ers?|ing)")
KAITAN_REMPIT = _re(r"sekolah|guru|cikgu|pengetua|pendidikan|kpm|jpn|ppd|schools?|teachers?|principals?|"
                    r"education|moe")
# Kisah kematian ahli keluarga yang hanya menyebut persiapan sekolah. Bantuan kepada anak yatim tetap diterima.
DUKA = _re(r"maut|mati|meninggal(?: dunia)?|kematian|jenazah\w*|arwah|allahyarham\w*|lemas|terkorban|died|dies|death|killed|drown(?:ed|s)?|"
           r"fatal|late (?:husband|father|mother|brother|son|daughter)|widow")
PERSIAPAN = _re(r"(?:kelengkapan|peralatan|persiapan|persediaan|baju|pakaian|kasut|beg|barang|keperluan)(?: buka)? (?:sekolah|persekolahan)|"
                r"school (?:preparations?|supplies|shoes|bags?|uniforms?|items|essentials)")
KAITAN_DUKA = _re(r"bantu\w*|sumbang\w*|derma|tabung|agih\w*|yatim|asnaf|murid|pelajar|guru|program|kpm|kementerian pendidikan|"
                  r"aid|donat\w*|orphans?|pupils?|students?|teachers?|education ministry")
# Serangan perang di luar negara (hanya digunakan untuk berita luar negara). Kejadian oleh individu di sekolah tetap diterima.
PERANG = _re(r"(?:di)?bedil\w*|serangan (?:udara|dron|peluru berpandu)|peluru berpandu|(?:di|penge)bom\w*|zon perang|akibat perang|"
             r"militan|pemberontak|houthi|air ?strikes?|shell(?:ed|ing)|missiles?|drone (?:strikes?|attacks?)|bomb(?:ed|ing)s?|"
             r"war[- ](?:zone|torn)|militants?|rebels?|"
             r"serangan ke atas (?:sebuah )?sekolah|(?:strikes?|attacks?) on (?:a |an )?(?:\w+ )?schools?")
KAITAN_PERANG = _re(r"dalam talian|online|peperiksaan|exams?|kurikulum|curriculum|dasar|polic(?:y|ies)|malaysia\w*|"
                    r"pisau|parang|senapang|suspek|remaja|knife|stabb\w*|gunm[ae]n|shooter|shooting|suspects?|teen\w*")
# Khalwat dan kesalahan peribadi seumpamanya.
KHALWAT = _re(r"(?:ber)?khalwat|(?:ber)?zina|bersekedudukan|tangkap basah|close proximity")
KAITAN_KHALWAT = _re(r"sekolah|schools?|asrama|hostel|kampus|campus|kpm|kpt|jpn|ppd|kempen|kesedaran|program|awareness")
SUKAN = _re(r"sukan universiti|university games|sukma|sukan sea|sea games|kejuaraan|kejohanan|championships?|pingat (?:emas|perak|"
            r"gangsa)|(?:gold|silver|bronze) medals?|medal tally|bola sepak|football|badminton|futsal|petanque|pencak silat")
SUKAN_SEKOLAH = _re(r"kokurikulum|pilihan sukan|sukan pilihan|sekolah sukan|sports school|kolej kediaman|kurikulum")
SIARAN = re.compile(r"^awani \d|\belitery\b|(?:universit\w+ (?:islam |of )*|islamic university of )madinah|ngee ann polytechnic", re.I)
# Halaman hasil carian laman web yang diindeks oleh Google News sebagai berita.
HALAMAN = re.compile(r"(?:^|[-–|:] )(?:search|carian)(?: [-–|]|$)|^(?:search results?|hasil carian|keputusan carian)\b|\bresults from #\d", re.I)

# Berita luar negara diterima hanya jika tajuknya menyebut dasar, sistem atau isu pendidikan, bukan kisah individu.
ISU_LUAR = _re(
    # dasar dan sistem
    r"dasar|polisi|polic(?:y|ies)|reform\w*|(?:sistem|akta|undang-undang) (?:pendidikan|sekolah)|education (?:system|act|law|bill)|"
    r"kurikulum|curriculum|silibus|syllabus|new laws?|bans?|banned|larang|dilarang|haram\w*|diharamkan|mandatory|wajib\w*|mansuh\w*|"
    r"scrap(?:s|ped)?|kuota|quotas?|kemasukan|admissions?|enrol\w*|belanjawan|budget|funding|dana|incentives?|insentif|"
    r"yuran|(?:tuition|school) fees|biasiswa|scholarships?|pinjaman pelajar|student loans?|buta huruf|literacy|"
    r"dalam talian|online (?:class\w*|learning|lessons?)|tutup sekolah|sekolah ditutup|school closures?|schools? (?:shut|closed?)|"
    r"shut(?:s|ting)? schools?|clos(?:es?|ing) schools?|"
    # guru
    r"kekurangan guru|(?:teacher|staff) shortages?|shortage of teachers|gaji guru|teachers?['’]? (?:pay|salar\w+|strike)|mogok|strikes?|"
    r"(?:standard|mutu|kualiti|kelayakan|latihan) guru|guru(?: \w+){0,3} (?:berkelayakan|tidak layak)|"
    r"guru(?: \w+){0,4} (?:gagal|capai|mencapai|penuhi|memenuhi|menepati|bawah)(?: \w+){0,2} (?:standard|kelayakan)|"
    r"teachers?['’]? (?:training|standards?|qualifications?|certification)|(?:training|standards?|qualifications?|certification) (?:of|for)(?: \w+){0,2} teachers?|"
    r"(?:un)?(?:qualified|certified|trained)(?: \w+)? teachers?|teachers?(?: \w+){0,3} (?:un)?qualified|"
    r"teachers?(?: \w+){0,6} (?:fail(?:s|ed)?|meets?|lacks?|below)(?: \w+){0,3} (?:standards?|qualifications?)|"
    # pencapaian pelajar dan mutu pendidikan
    r"pisa|timss|(?:tahap )?penguasaan|proficiency|numeracy|learning outcomes?|pencapaian (?:pelajar|murid|akademik)|"
    r"(?:students?['’]?|academic|exam) (?:performance|achievements?|results)|(?:mutu|kualiti|standard) pendidikan|education (?:quality|standards?)|"
    # teknologi
    r"ai|kecerdasan buatan|artificial intelligence|telefon(?: pintar| bimbit)?|(?:smart)?phones?|media sosial|social media|"
    # keselamatan dan disiplin
    r"buli|dibuli|pembuli|bully\w*|bullie[ds]|keselamatan|safety|keganasan|violence|ancaman|ugutan|threats?|tembak\w*|shootings?|"
    r"serang\w*|attack\w*|bunuh|murder\w*|maut|death|killed|dera|didera|abuse[ds]?|seksual|sexual\w*|rotan|caning|denda|didenda|"
    r"punish\w*|disiplin|disciplin\w*|"
    # peperiksaan
    r"meniru|cheat\w*|(?:skandal|scandal|manipulasi|bocor|kebocoran|leak\w*|batal\w*|cancel\w*|tunda|postpone\w*).*(?:peperiksaan|exams?)|"
    r"(?:peperiksaan|exams?).*(?:skandal|scandal|manipulasi|bocor|kebocoran|leak\w*|batal\w*|cancel\w*|tunda|postpone\w*)|"
    r"using .* in exams?|"
    # kaitan dengan Malaysia
    r"malaysia\w*")
BUKAN_ISU_LUAR = "berita luar negara tanpa isu pendidikan"
HIBURAN_URL = re.compile(r"/(?:hiburan|berita-hiburan|selebriti|showbiz|entertainment|celebrit\w+|rap)/", re.I)
HIBURAN_NAMA = {"hiburan", "selebriti", "showbiz", "entertainment", "celebrity", "celebrities", "rap"}


def hiburan(url, seksyen=()):
    """Portal sendiri meletakkan berita ini dalam bahagian hiburan."""
    return bool(HIBURAN_URL.search(url)) or any(s.strip().lower() in HIBURAN_NAMA for s in seksyen or ())


# Kata kunci samar: perlu konteks (kata pendidikan atau KONTEKS) untuk diterima.
SAMAR = _re(r"guru|guru-guru|cikgu|pengetua|" + JPN + r"|ppd")
KONTEKS = _re(
    r"mengajar|kelas|bilik darjah|gred|opsyen|penempatan|pertukaran|pelantikan|dilantik|interim|"
    r"kontrak|gaji|elaun|persaraan|bersara|beban tugas|tugas|perkeranian|nutp|kesatuan|"
    r"hari guru|kokurikulum|pdpr?|delima|spp|kelayakan|berkelayakan|latihan|buli|rotan|disiplin|bertugas")

BUKAN_JPN = _re(r"pendaftaran negara|mykad|mykid|kad pengenalan|sijil kelahiran|national registration|"
                r"kewarganegaraan|citizenship")

KATEGORI = [
    ("akta", "Akta dan Perundangan", _re(
        r"akta|acts?(?= (?:19|20)\d\d| amendments?| 5\d\d)|education act|(?:rang )?undang-undang|perundangan|ruu|bills?|"
        r"pindaan|amendments?|dewan (?:negara|rakyat)|parlimen(?! [A-Z])|perlembagaan|constitution|legislation|legal(?:ly)?|"
        r"law|laws|peraturan-peraturan|enakmen|ordinan")),
    ("kementerian", "Kementerian Pendidikan", _re(
        r"kementerian pendidikan(?! tinggi)|kpm|menteri pendidikan(?! tinggi)|timbalan menteri pendidikan|"
        r"ketua pengarah pendidikan|ministry of education|(?<!higher )education minist(?:er|ry)|moe|fadhlina(?: sidek)?")),
    ("jpn", "JPN", _re(
        r"jabatan pendidikan(?: negeri| wilayah persekutuan)?|" + JPN + r"|pengarah pendidikan (?:negeri|" + NEGERI + r")|"
        r"(?:state )?education department")),
    ("ppd", "PPD", _re(r"pejabat pendidikan(?: daerah)?|ppd|pegawai pendidikan daerah|district education office")),
    ("guru", "Guru", _re(
        r"guru|guru-guru|guru besar|cikgu|pendidik|pengetua|perguruan|nutp|teachers?|educators?|headmasters?|"
        r"headmistress|principals?")),
    ("murid", "Murid", _re(
        r"murid|murid-murid|pelajar|kanak-kanak|calon|kohort|enam tahun|six-year-olds?|pupils?|students?|schoolchildren|"
        r"candidates?|cohort")),
    ("sekolah", "Sekolah & Kemudahan", _re(
        r"sekolah|persekolahan|sk|smk|sjkc|sjkt|tadika|prasekolah|tabika|mrsm|sbp|kolej vokasional|bilik darjah|kelas|"
        r"kantin|makmal(?! )|infrastruktur|schools?|schooling|kindergartens?|preschools?|classrooms?|childcare")),
    ("keselamatan", "Keselamatan & Disiplin", _re(
        r"keselamatan|selamat|safety|disiplin|buli|bully\w*|bullied|belasah|pukul|serang|assault\w*|amang|seksual|sexual\w*|"
        r"rogol|bunuh|maut|mati|cedera\w*|death|dies|died|dadah|vape|keganasan|violence|jenayah|didakwa|charged|dituduh|"
        r"ditahan|detained|saman|sues?|lawsuit|bocor|kebocoran|leak(?:ed|s)?|henry gurney|banjir|floods?|siasat|siasatan|"
        r"probes?|polis|police|macc|sprm|kartel|cartel|ancaman|threats?|rotan|denda|didenda")),
    ("peperiksaan", "Peperiksaan", _re(
        r"peperiksaan|spm|stpm|stam|pt3|upsr|pbs|muet|uasa|exams?|examinations?")),
    ("ipt", "IPT", _re(
        r"universiti|politeknik|kolej|ipta?|ipts|mahasiswa|siswazah|matrikulasi|kementerian pendidikan tinggi|"
        r"menteri pendidikan tinggi|kpt|mohe|upu|universit(?:y|ies)|college|polytechnic|undergraduates?|"
        r"higher education|pendidikan tinggi|varsit(?:y|ies)|matriculation")),
    ("bantuan", "Bantuan", _re(
        r"bantuan|zakat|elaun|sumbangan|biasiswa|ptptn|rmt|bap|kwapm|dermasiswa|tajaan|subsidi|baucar|scholarships?|"
        r"financial aid|school aid|bursar(?:y|ies)|vouchers?")),
]

BM = _re(r"dan|yang|di|ke|untuk|dengan|tidak|akan|pada|dari|daripada|kepada|dalam|lebih|ini|itu|oleh|"
         r"guru|murid|pelajar|sekolah|pendidikan|kementerian|menteri|perlu|jadi|bagi|telah")
EN = _re(r"the|and|of|to|in|for|with|on|at|is|are|by|from|as|says?|will|not|over|after|"
         r"schools?|students?|teachers?|education|ministry|minister|university")


TIADA_SOKONGAN = "tiada kata sokongan"
# Kata dalam isi artikel yang menunjukkan kaitan dengan pendidikan. Setiap corak dikira sekali sahaja.
KATA_ISI = [_re(c) for c in (r"ibu bapa|parents?", r"murid|pupils?", r"pelajar|students?", r"guru|cikgu|teachers?",
                             r"sekolah|persekolahan|schools?")]
HAD_ISI = 2


def isi_sokong(isi):
    """Benar jika isi artikel menyebut sekurang-kurangnya HAD_ISI kata pendidikan yang berlainan."""
    return sum(bool(c.search(isi)) for c in KATA_ISI) >= HAD_ISI


def nilai(tajuk, ringkasan="", paksa=False):
    """Pulangkan (kategori, sebab_ditolak).

    kategori ialah senarai id, atau None jika berita tidak diterima. sebab_ditolak hanya diisi apabila tajuk
    ada kata pendidikan yang longgar tetapi gagal tapisan, supaya berita itu boleh disemak semula.
    Tajuk menentukan sama ada berita diterima; ringkasan hanya membantu sebagai konteks.
    `paksa` = terima tanpa tapisan (senarai terima_manual).
    """
    t = BUANG.sub(" ", tajuk)
    semua = t + " \n " + BUANG.sub(" ", ringkasan)
    bukan_jpn = bool(BUKAN_JPN.search(semua))
    if not paksa and (TEGAS.search(t) or LONGGAR.search(t) or SAMAR.search(t)):
        if HALAMAN.search(t):
            return None, "halaman hasil carian, bukan berita"
        if SIARAN.search(t):
            return None, "siaran promosi atau buletin"
        if SUKAN.search(t) and not SUKAN_SEKOLAH.search(t):
            return None, "sukan"
        if (NAHAS.search(t) and not KAITAN_NAHAS.search(t)) or (JENAYAH.search(t) and not KAITAN.search(t)):
            return None, "tragedi atau jenayah tanpa kaitan pendidikan"
        if TIPU.search(t) and not KAITAN_TIPU.search(t):
            return None, "penipuan wang tanpa kaitan pendidikan"
        if HILANG.search(t) and REKREASI.search(t) and not (KAITAN_NAHAS.search(t) or KAITAN_PROGRAM.search(t)):
            return None, "sesat atau hilang semasa aktiviti peribadi"
        if DUKA.search(semua) and PERSIAPAN.search(t) and not KAITAN_DUKA.search(t):
            return None, "kisah kematian yang hanya menyebut persiapan sekolah"
        if KHALWAT.search(t) and not KAITAN_KHALWAT.search(t):
            return None, "khalwat atau kesalahan peribadi"
        if REMPIT.search(t) and not KAITAN_REMPIT.search(t):
            return None, "rempit atau lumba haram tanpa kaitan sekolah"
    if not paksa and not TEGAS.search(t):
        if LONGGAR.search(t) and (bukan_jpn or not SAMAR.search(t)):
            if PROMOSI.search(t):
                return None, "promosi atau perniagaan"
            tanpa_cuti = CUTI.sub(" ", t)
            if not LONGGAR.search(tanpa_cuti) and not re.search(r"takwim|kalendar|penggal", t, re.I):
                return None, "hanya menyebut cuti sekolah"
            if not SOKONGAN.search(tanpa_cuti + " \n " + CUTI.sub(" ", ringkasan)):
                return None, TIADA_SOKONGAN
        elif not SAMAR.search(t) or bukan_jpn:
            return None, None
        elif not (TEGAS.search(semua) or LONGGAR.search(semua) or KONTEKS.search(semua)):
            return None, None
    return [kid for kid, _, corak in KATEGORI if not (kid == "jpn" and bukan_jpn) and corak.search(t)], None


def kategorikan(tajuk, ringkasan=""):
    return nilai(tajuk, ringkasan)[0]


def bahasa(teks, lalai):
    bm, en = len(BM.findall(teks)), len(EN.findall(teks))
    return "ms" if bm > en else "en" if en > bm else lalai
