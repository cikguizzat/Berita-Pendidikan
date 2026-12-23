"""Kenal pasti rencana, kolum, surat pembaca dan pendapat."""
import re

# "addin" ialah ruangan kolum agama Harian Metro.
URL = re.compile(r"/(?:rencana|kolum(?:nis)?|minda|opinion|columnists?|letters|what-you-think|komentar[\w-]*|forum|"
                 r"surat-pembaca|pendapat|pandangan|suara-sinar|perspektif|analisis|addin)/", re.I)
SEKSYEN = {"forum", "surat pembaca", "rencana", "kolumnis", "kolum", "minda", "opinion", "columnists", "letters",
           "what you think", "komentar", "pendapat", "pandangan", "analisis", "suara sinar"}
TAJUK = re.compile(r"\[kolumnis\]|\[rencana\]|^(?:kias & kalbu|komentar|kolum|rencana|pendapat|letters?|opinion|comment)\s*[:|]|"
                   r"^kias & kalbu\b", re.I)
# Malay Mail menulis nama penulis selepas sengkang panjang: "Tajuk — Nama Penulis".
PENULIS = re.compile(r" — (?:[A-Z][\w.'’-]+(?: |$)|bin |binti |and |dan |& ){2,8}$")


def seksyen_rencana(seksyen):
    return next((s for s in seksyen or () if s.strip().lower() in SEKSYEN), None)


def rencana(b):
    return bool(b.get("penulis") or URL.search(b["url"]) or b.get("seksyen_rencana") or TAJUK.search(b["tajuk"])
                or (b["sumber"] == "malaymail" and PENULIS.search(b["tajuk"])))
