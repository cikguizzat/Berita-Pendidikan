# Berita Pendidikan

Dashboard berita pendidikan daripada sumber rasmi dan media utama Malaysia, dikemas kini setiap jam oleh GitHub Actions.

## Hidupkan dashboard (sekali sahaja)

1. Buka **Settings** > **Pages** dalam repo ini.
2. Di bawah **Build and deployment** > **Source**, pilih **GitHub Actions**.
3. Buka tab **Actions** > **Kemas kini berita** > **Run workflow**.

Workflow berjadual hanya berjalan daripada branch utama (default branch).

## Ubah suai

- Sumber dan kata carian: `skrip/sumber.json`
- Peraturan tapisan dan kategori: `skrip/tapisan.py`
- Berita yang ditolak kerana "tiada kata sokongan" diterima semula jika isi artikelnya menyebut sekurang-kurangnya dua kata pendidikan (`KATA_ISI`)
- Berita yang salah ditapis keluar (buka alamat laman dengan `#semakan` di hujungnya): salin tajuknya ke `terima_manual` dalam `skrip/sumber.json`
- Berita yang langsung tidak dijumpai oleh carian biasa: tambah `[tajuk, "site:domain", bahasa]` ke `carian_tajuk`, dan tajuknya ke `terima_manual` jika tiada kata kunci pendidikan
- Berita yang bukan tentang pendidikan tetapi terlepas masuk: salin tajuknya ke `buang_manual` dalam `skrip/sumber.json`
- Berita dalam bahagian hiburan portal ditolak (`HIBURAN_URL` dalam `skrip/tapisan.py`). Jika `tapis_luar` dalam `skrip/sumber.json` ialah `true`, berita luar negara diterima hanya apabila tajuknya menyebut isu pendidikan (`ISU_LUAR`)
- Laporan berita yang sama tetapi tidak bergabung sendiri: salin tajuk-tajuknya sebagai satu kumpulan ke `gabung_manual` dalam `skrip/sumber.json`. Tajuk pertama menjadi tajuk utama kad
- Kad yang digabung melalui isi artikel sahaja disenaraikan di `#semakan`. Jika betul, sahkan dengan menyalin satu tajuk daripada setiap kisah ke `gabung_manual`; jika salah, guna `pisah_manual`
- Laporan yang tersilap gabung: salin tajuknya ke `pisah_manual`. Ia tidak lagi digabung sendiri, tetapi masih boleh digabung melalui `gabung_manual`
- Tapisan khusus dalam `skrip/tapisan.py`: kisah kematian yang hanya menyebut persiapan sekolah (`DUKA`), serangan perang di luar negara (`PERANG`), khalwat (`KHALWAT`), rempit (`REMPIT`). Setiap satu ada senarai pengecualian `KAITAN_...`
- Gabungan laporan berulang: `skrip/kumpulan.py`. Tajuk dan ringkasan dibandingkan dahulu, kemudian isi artikel yang boleh dibaca. Hanya cap kata kunci artikel disimpan (`data/kandungan.json`), bukan artikel atau nama
- Bahagian (tab): KPM ialah kandungan laman rasmi moe.gov.my; Rencana (termasuk kolum dan surat pembaca) dikenal pasti oleh `skrip/jenis.py`; selebihnya Berita
- Pembacaan artikel untuk mengesahkan lokasi: `skrip/artikel.py`. `"baca": false` dalam `skrip/sumber.json` bermaksud artikel laman itu tidak dibaca (The Star melarangnya dalam terma lamannya)
- Percanggahan fakta: kenyataan KPM dipaut sebagai rujukan rasmi; tajuk utama mengikut majoriti sumber dan tarikh yang berbeza ditandakan
- Perkataan BM dan Inggeris yang dianggap sama dalam ruang carian: `laman/glosari.js`
- Tulisan pilihan yang kekal dalam tab Rencana: `skrip/rencana_pilihan.json`. Tulisan baharu oleh nama dalam `penulis_pilihan` (`skrip/sumber.json`) dikesan daripada halaman artikel
- Kiraan pelawat dan perkataan carian: `PENGIRA` dalam `laman/app.js` menghantar ke skrip Apps Script pengurus. Tiada pengecam pembaca dihantar, dan salinan tempatan tidak dikira
- Tarikh Penting: `laman/tarikh.json`. Hanya tarikh dengan `"sah": true` dipaparkan; yang lain, dan tarikh yang dikesan dalam berita, disenaraikan di `#semakan`. Fail kalendar (`laman/kalendar/*.ics`) dijana daripadanya oleh `skrip/kalendar.py` semasa terbit
- Tab Jejak Isu: `skrip/isu.json`. Laporan masuk ke garis masa jika tajuknya sepadan dengan semua corak dalam `mesti`
- Paparan: `laman/`. Perubahan di sini sahaja diterbitkan terus tanpa mengumpul berita semula
- Arkib bulanan: `laman/data/arkib/`, ditulis automatik dan tidak dibuang
- Label Luar Negara: `skrip/lokasi.py`. Untuk berita yang terlepas, tambah tajuknya dalam `luar_manual` di `skrip/sumber.json`

## Uji di komputer sendiri

```sh
python3 -m unittest discover ujian
python3 skrip/kumpul.py
python3 -m http.server -d laman
```
