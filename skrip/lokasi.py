"""Kesan berita luar negara. Semua berita dianggap berita Malaysia kecuali ada petunjuk sebaliknya."""
import re

# Bahagian luar negara dalam pautan atau kategori suapan media.
BAHAGIAN_URL = re.compile(r"/(?:dunia|berita-dunia|world|global|luar-negara|aseanplus)/", re.I)
BAHAGIAN_NAMA = {"luar negara", "dunia", "world", "global", "ragam global", "lensa dunia", "antarabangsa"}
TEMPATAN_URL = re.compile(r"/(?:nasional|nation|berita/kes|berita/wilayah|crime-courts)/", re.I)

_N = (r"indonesia|jepun|japan|korea(?: selatan| utara)?|china|iran|iraq|israel|palestin|palestine|gaza|"
      r"tebing barat|west bank|lubnan|lebanon|syria|yaman|yemen|arab saudi|saudi|qatar|uae|dubai|turkiye|turki|turkey|"
      r"amerika syarikat|amerika|united states|u\.s\.|usa?|britain|uk|united kingdom|england|scotland|wales|ireland|"
      r"australia|new zealand|singapura|singapore|thailand|filipina|philippines|vietnam|myanmar|kemboja|cambodia|laos|"
      r"brunei|timor[- ]leste|hong kong|taiwan|mongolia|pakistan|bangladesh|sri lanka|nepal|afghanistan|"
      r"perancis|france|jerman|germany|itali|italy|sepanyol|spain|portugal|belanda|netherlands|belgium|"
      r"switzerland|sweden|norway|denmark|finland|poland|ukraine|rusia|russia|greece|hungary|serbia|"
      r"mesir|egypt|morocco|maghribi|algeria|tunisia|sudan|ethiopia|kenya|uganda|tanzania|nigeria|ghana|"
      r"afrika(?: selatan)?|(?:south )?africa|canada|kanada|mexico|brazil|argentina|chile|colombia|venezuela|peru|bolivia")
_B = (r"jakarta|surabaya|bandung|medan|yogyakarta|bali|denpasar|makassar|padang|acheh|aceh|tokyo|osaka|seoul|beijing|"
      r"shanghai|guangzhou|shenzhen|bangkok|narathiwat|yala|pattani|songkhla|hanoi|manila|yangon|naypyidaw|"
      r"phnom penh|vientiane|taipei|new delhi|delhi|mumbai|kolkata|chennai|dhaka|islamabad|karachi|lahore|kabul|"
      r"kathmandu|colombo|teheran|tehran|baghdad|baitulmaqdis|jerusalem|tel aviv|beirut|damsyik|damascus|doha|"
      r"riyadh|mekah|madinah|abu dhabi|ankara|istanbul|kaherah|cairo|rabat|tunis|khartoum|addis ababa|nairobi|"
      r"kampala|lagos|abuja|johannesburg|cape town|london|manchester|paris|berlin|madrid|barcelona|rome|"
      r"brussels|amsterdam|geneva|vienna|stockholm|oslo|copenhagen|helsinki|warsaw|kyiv|moscow|moskow|"
      r"athens|budapest|washington|new york|los angeles|chicago|texas|florida|california|boston|miami|"
      r"ottawa|toronto|vancouver|mexico city|lima|bogota|caracas|sydney|melbourne|canberra|perth|brisbane|"
      r"wellington|auckland")
ASING = re.compile(rf"\b(?:{_N}|{_B})\b", re.I)
# Petunjuk yang hanya sah dalam bentuk tertentu ("kaum India" ialah berita Malaysia; "us" bukan "US").
ASING_KHAS = re.compile(r"\b(?:di|in|from|dari) India\b|\bIndia['’]s\b|\bAS\$|\bUS\b|\b(?:Trump|Harvard|Oxford|Taliban|Ngee Ann|Nanyang)\b")

# Perkara yang menunjukkan berita Malaysia walaupun negara lain disebut.
MALAYSIA = re.compile(
    r"\b(?:malaysia\w*|kuala lumpur|putrajaya|johor|kedah|kelantan|melaka|pahang|perak|perlis|pulau pinang|penang|"
    r"sabah|sarawak|selangor|terengganu|labuan|negeri sembilan|kpm|kpt|jpn|ppd|spm|stpm|mara|mrsm|sjkc|sjkt|smk|"
    r"ptptn|fadhlina|zambry|anwar|asean|u[a-z]?i?tm|ukm|upm|usm|um|uum|uiam|iium|upsi|utem|uthm|unimap|unisza|"
    r"umt|ums|unimas|usim|uniti|uni[a-z]{2,4}|kerjasama|jaringan|jalin|sumbangan|dana|kutip|solidariti|misi|"
    r"collaborat\w+|partners?|partnership)\b|\bRM ?\d", re.I)
BAHASA_ASING = re.compile(r"\b(?:bahasa|sastera|jenis kebangsaan) \w+|\b\w+ language\b", re.I)

# "JAKARTA:", "KOTA BHARU –", "KUALA LUMPUR, 22 Dis (Bernama) --" di awal berita.
TARIKH_TEMPAT = re.compile(r"^\s*([A-Z][\w.'’ -]{2,40}?)(?:,[^:–—]{0,40})?\s*(?::|–|—|--| - )")


def dari_bahagian(url, kategori=()):
    return bool(BAHAGIAN_URL.search(url)) or any(k.strip().lower() in BAHAGIAN_NAMA for k in kategori)


def luar_negara(tajuk, ringkasan="", url=""):
    """Benar jika petunjuk menunjukkan luar negara. Turutan: bahagian, tempat di awal berita, tajuk."""
    if dari_bahagian(url):
        return True
    if TEMPATAN_URL.search(url):
        return False
    m = TARIKH_TEMPAT.match(ringkasan)
    if m and m[1].isupper() | (m[1].istitle() and len(m[1].split()) <= 3):
        if ASING.fullmatch(m[1].strip()) or m[1].strip().lower() == "india":
            return True
        if MALAYSIA.search(m[1]) or m[1].isupper():
            return False
    t = BAHASA_ASING.sub(" ", tajuk)
    if MALAYSIA.search(t):
        return False
    # "us" huruf kecil ialah kata ganti Inggeris, bukan negara.
    return bool(ASING_KHAS.search(t)) or any(a[0] != "us" and a[0] != "Us" for a in ASING.finditer(t))
