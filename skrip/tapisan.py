"""Peraturan tapisan dan pengkategorian berita pendidikan."""
import re

NEGERI = (r"johor|kedah|kelantan|melaka|negeri sembilan|pahang|perak|perlis|pulau pinang|"
          r"penang|sabah|sarawak|selangor|terengganu|kuala lumpur|labuan|putrajaya")


def _re(corak):
    return re.compile(r"\b(?:" + corak + r")\b", re.I)


# Frasa yang mengandungi kata kunci tetapi bukan berita pendidikan. Dibuang sebelum padanan.
BUANG = _re(r"guru silat|guru spiritual|guru yoga|guru zumba|guru nanak|mahaguru|gurudwara|"
            r"old[- ]school|bekas guru besar umno|sekolah memandu|driving school")

# Kata kunci yang jelas pendidikan: satu sudah memadai.
KUAT = _re(
    r"kementerian pendidikan|kpm|menteri pendidikan|ministry of education|education minist(?:er|ry)|moe|"
    r"kementerian pendidikan tinggi|kpt|mohe|"
    r"jabatan pendidikan|pejabat pendidikan(?: daerah)?|education department|district education office|"
    r"pendidikan|pendidik|persekolahan|sekolah|sk|smk|sjkc|sjkt|tadika|prasekolah|tabika|"
    r"murid|pelajar|mahasiswa|siswazah|guru besar|perguruan|"
    r"universiti|politeknik|kolej|matrikulasi|asasi|ptptn|"
    r"spm|stpm|stam|pt3|upsr|pbs|muet|peperiksaan|silibus|kurikulum|"
    r"education|educators?|schools?|schooling|pupils?|students?|undergraduates?|"
    r"teachers?|teaching|universit(?:y|ies)|college|polytechnic|matriculation|kindergartens?|preschools?|"
    r"syllabus|curriculum")

# Kata kunci samar: perlu konteks (KUAT atau KONTEKS) untuk diterima.
SAMAR = _re(r"guru|guru-guru|cikgu|pengetua|jpn|ppd")
KONTEKS = _re(
    r"mengajar|kelas|bilik darjah|gred|opsyen|penempatan|pertukaran|pelantikan|dilantik|interim|"
    r"kontrak|gaji|elaun|persaraan|bersara|beban tugas|tugas|perkeranian|nutp|kesatuan|"
    r"hari guru|kokurikulum|pdpr?|delima|spp|kelayakan|latihan|buli|rotan|disiplin|bertugas")

BUKAN_JPN = _re(r"pendaftaran negara|mykad|mykid|kad pengenalan|sijil kelahiran|national registration|"
                r"kewarganegaraan|citizenship")

KATEGORI = [
    ("kementerian", "Kementerian Pendidikan", _re(
        r"kementerian pendidikan(?! tinggi)|kpm|menteri pendidikan(?! tinggi)|timbalan menteri pendidikan|"
        r"ketua pengarah pendidikan|ministry of education|education minist(?:er|ry)|moe|fadhlina(?: sidek)?")),
    ("jpn", "JPN", _re(
        r"jabatan pendidikan(?: negeri)?|jpn|pengarah pendidikan (?:negeri|" + NEGERI + r")|"
        r"(?:state )?education department")),
    ("ppd", "PPD", _re(r"pejabat pendidikan(?: daerah)?|ppd|pegawai pendidikan daerah|district education office")),
    ("guru", "Guru", _re(
        r"guru|guru-guru|guru besar|cikgu|pendidik|pengetua|perguruan|nutp|teachers?|educators?|headmasters?|"
        r"headmistress|principals?")),
    ("murid", "Murid & Sekolah", _re(
        r"murid|murid-murid|pelajar|sekolah|persekolahan|sk|smk|sjkc|sjkt|tadika|prasekolah|tabika|pupils?|"
        r"students?|schools?|schooling|kindergartens?|preschools?|schoolchildren")),
    ("peperiksaan", "Peperiksaan", _re(
        r"peperiksaan|spm|stpm|stam|pt3|upsr|pbs|muet|uasa|exams?|examinations?")),
    ("ipt", "IPT", _re(
        r"universiti|politeknik|kolej|ipta?|ipts|mahasiswa|siswazah|matrikulasi|kementerian pendidikan tinggi|"
        r"menteri pendidikan tinggi|kpt|mohe|upu|universit(?:y|ies)|college|polytechnic|undergraduates?|"
        r"higher education|varsit(?:y|ies)|matriculation")),
    ("bantuan", "Bantuan", _re(
        r"bantuan|biasiswa|ptptn|rmt|bap|kwapm|dermasiswa|tajaan|subsidi|baucar|scholarships?|"
        r"financial aid|school aid|bursar(?:y|ies)|vouchers?")),
]

BM = _re(r"dan|yang|di|ke|untuk|dengan|tidak|akan|pada|dari|daripada|kepada|dalam|lebih|ini|itu|oleh|"
         r"guru|murid|pelajar|sekolah|pendidikan|kementerian|menteri|perlu|jadi|bagi|telah")
EN = _re(r"the|and|of|to|in|for|with|on|at|is|are|by|from|as|says?|will|not|over|after|"
         r"schools?|students?|teachers?|education|ministry|minister|university")


def kategorikan(tajuk, ringkasan=""):
    """Pulangkan senarai id kategori, [] jika tiada kategori khusus, atau None jika bukan pendidikan.

    Tajuk menentukan sama ada berita diterima; ringkasan hanya membantu sebagai konteks.
    """
    t = BUANG.sub(" ", tajuk)
    semua = t + " \n " + BUANG.sub(" ", ringkasan)
    bukan_jpn = bool(BUKAN_JPN.search(semua))
    kuat = KUAT.search(t)
    samar = SAMAR.search(t)
    if not kuat:
        if not samar or bukan_jpn:
            return None
        if not (KUAT.search(semua) or KONTEKS.search(semua)):
            return None
    hasil = []
    for kid, _, corak in KATEGORI:
        if kid == "jpn" and bukan_jpn:
            continue
        if corak.search(t):
            hasil.append(kid)
    return hasil


def bahasa(teks, lalai):
    bm, en = len(BM.findall(teks)), len(EN.findall(teks))
    return "ms" if bm > en else "en" if en > bm else lalai
