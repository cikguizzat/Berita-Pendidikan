"use strict";
// Glosari carian: perkataan dalam satu baris dianggap sama maksud (BM dan Inggeris).
// Setiap istilah dipisahkan dengan koma dan dipadankan sebagai perkataan penuh. Masukkan hanya perkataan yang jelas maksudnya.
const GLOSARI = `
guru, cikgu, guru-guru, pendidik, teacher, teachers, educator, educators
guru besar, headmaster, headmasters, headmistress, head teacher
pengetua, principal, principals
murid, pelajar, murid-murid, pelajar-pelajar, student, students, pupil, pupils
mahasiswa, siswa, siswazah, undergraduate, undergraduates, university students
graduan, graduate, graduates
pensyarah, lecturer, lecturers
naib canselor, vice-chancellor, vice chancellor
ibu bapa, parents, parent
kanak-kanak, children
sekolah, school, schools
sekolah rendah, primary school, primary schools
sekolah menengah, secondary school, secondary schools
sekolah berasrama, boarding school, boarding schools
asrama, hostel, hostels, dormitory
prasekolah, tadika, preschool, preschools, kindergarten, kindergartens
universiti, university, universities, varsity, varsities
kolej, college, colleges
kolej vokasional, vocational college, vocational colleges
bilik darjah, classroom, classrooms
makmal, laboratory, laboratories
kantin, canteen, canteens
perpustakaan, library, libraries
buku teks, textbook, textbooks
buku, book, books
bacaan, membaca, reading
kurikulum, curriculum
kokurikulum, co-curricular, co-curriculum
tahun satu, tahun 1, year one, year 1
tingkatan satu, tingkatan 1, form one, form 1
tingkatan lima, tingkatan 5, form five, form 5
tingkatan enam, tingkatan 6, form six, form 6
peperiksaan, exam, exams, examination, examinations
kertas soalan, exam paper, exam papers, question paper, question papers
calon, candidate, candidates
bocor, kebocoran, dibocorkan, leak, leaks, leaked
menduduki semula, duduki semula, ulangan, resit, resits, resitting
kemasukan, pengambilan pelajar, admission, admissions, intake, enrolment
biasiswa, scholarship, scholarships
pinjaman, loan, loans
bantuan, aid, assistance
bantuan awal persekolahan, early schooling aid, schooling aid
yuran, fee, fees
percuma, free
tabungan, simpanan, savings
peruntukan, allocation, allocations, allocated
belanjawan, bajet, budget
derma, sumbangan, donation, donations
miskin, kemiskinan, poverty
tuisyen, tusyen, tuition
buli, pembuli, dibuli, membuli, bully, bullying, bullies, bullied
disiplin, discipline, disciplinary
rotan, caning, cane
keselamatan, safety, security
gangguan seksual, sexual harassment
amang seksual, amang, sexual assault, sexually assaulting, sexually assaulted, molest, molested
dera, penderaan, abuse, abused
mangsa, victim, victims
maut, meninggal dunia, kematian, died, dies, death, deaths
kesihatan mental, mental health
kemalangan, accident, crash
kebakaran, terbakar, fire
banjir, flood, floods, flooding
jerebu, haze
gelombang haba, cuaca panas, heatwave, heat wave, hot weather
mahkamah, court, courts
polis, police
sprm, macc
didakwa, pertuduhan, charged, charges
ikat jamin, diikat jamin, bail
penipuan, scam, scams, fraud
rasuah, corruption, bribery, graft
saman, menyaman, lawsuit, sues, sued
akta, act
rang undang-undang, bill
dipecat, pemecatan, sacked, sacking, dismissed, dismissal, fired
persaraan, pesara, bersara, retired, retirement, retiree, retirees
gaji, elaun, salary, salaries, allowance, allowances
kenaikan pangkat, promotion, promotions
beban tugas, beban kerja, workload
pertukaran guru, teacher transfer, teacher transfers
kekurangan guru, teacher shortage, shortage of teachers
latihan, training
cuti sekolah, school holiday, school holidays, school break
makanan, food
sarapan, breakfast
keracunan makanan, food poisoning
bas sekolah, school bus, school buses
pakaian seragam, baju sekolah, school uniform, school uniforms
telefon, telefon bimbit, telefon pintar, phone, phones, smartphone, smartphones
media sosial, social media
kecerdasan buatan, artificial intelligence, ai
teknologi, technology
sains, science
matematik, mathematics, maths
sejarah, history
bahasa inggeris, english language
bahasa melayu, bahasa malaysia, malay language
bahasa cina, bahasa mandarin, mandarin, chinese language
pendidikan khas, special education, special needs
kurang upaya, oku, disability, disabilities, disabled
autisme, autism
orang asli, indigenous
pendidikan tinggi, higher education
pendidikan, education
kementerian pendidikan, kpm, ministry of education, education ministry, moe
kementerian pendidikan tinggi, kpt, ministry of higher education, higher education ministry, mohe
jabatan pendidikan negeri, jpn, state education department
pejabat pendidikan daerah, ppd, district education office
menteri pendidikan, education minister
kemudahan, facilities
pembinaan, construction
tertangguh, terbengkalai, delayed, delay
sukan, sports
pertandingan, competition, contest
anugerah, award, awards
kajian, penyelidikan, research
kedudukan, ranking, rankings
kewarganegaraan, warganegara, citizenship
`.trim().split("\n").map((b) => b.split(", "));
