"use strict";
const SEHALAMAN = 60, JAM_BAHARU = 3, ZON = "Asia/Kuala_Lumpur";
const $ = (id) => document.getElementById(id);
const TAB = [
  { id: "berita", nama: "Berita" }, { id: "kpm", nama: "KPM" }, { id: "isu", nama: "Jejak Isu" },
  { id: "rencana", nama: "Rencana" },
];
const LAMAN = "https://cikguizzat.github.io/Berita-Pendidikan/";
const dariHash = () => {
  const id = location.hash.slice(1).split("/")[0]; // "#isu/upsr-pt3" membuka satu isu
  return TAB.some((t) => t.id === id) ? id : "berita";
};
const tapis = { tab: dariHash(), kategori: "", had: SEHALAMAN, disimpan: false };
let data = null, tarikh = [];
let arkib = null; // {bulan, berita} apabila arkib sebulan dipilih

const fmtHari = new Intl.DateTimeFormat("en-CA", { timeZone: ZON });
const fmtJam = new Intl.DateTimeFormat("en-GB", { timeZone: ZON, hour: "2-digit", minute: "2-digit", hour12: false });
const HARI = ["Ahad", "Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu"];
const BULAN = ["Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos", "September", "Oktober", "November", "Disember"];

function el(tag, kelas, teks) {
  const e = document.createElement(tag);
  if (kelas) e.className = kelas;
  if (teks !== undefined) e.textContent = teks; // sentiasa teks, tidak pernah HTML
  return e;
}
const waktu = (j) => (j < 12 ? "pagi" : j < 14 ? "tengah hari" : j < 19 ? "petang" : "malam");
const jam12 = (j) => j % 12 || 12;
function pecah(t) {
  const [j, m] = fmtJam.format(t).split(":");
  return { hari: fmtHari.format(t), jam: Number(j) % 24, minit: m };
}
const masaPenuh = (p) => `${jam12(p.jam)}.${p.minit} ${waktu(p.jam)}`;
function namaHari(kunci) {
  const [y, b, h] = kunci.split("-").map(Number);
  return `${h} ${BULAN[b - 1]} ${y}, ${HARI[new Date(Date.UTC(y, b - 1, h)).getUTCDay()]}`;
}
function hariDekat(kunci) {
  if (kunci === fmtHari.format(new Date())) return "Hari Ini";
  if (kunci === fmtHari.format(new Date(Date.now() - 864e5))) return "Semalam";
  return "";
}
function tajukHari(kunci) {
  const h = el("h2", "hari", namaHari(kunci)), dekat = hariDekat(kunci);
  if (dekat) h.append(" ", el("span", dekat === "Hari Ini" ? "kini" : "semalam", dekat));
  return h;
}

// Arkib lama belum ada medan "jenis".
const jenis = (b) => b.jenis || (b.sumber === "kpm" ? "kpm" : "berita");
const semuaBerita = () => (arkib || data).berita;
const dalamTab = (tab) => semuaBerita().filter((b) => jenis(b) === tab);

// ---- Simpan (dalam pelayar pembaca sahaja; salinan disimpan kerana berita lama keluar daripada senarai) ----
const KUNCI = "berita-disimpan";
let simpanan = bacaSimpanan();
function bacaSimpanan() {
  try {
    const s = JSON.parse(localStorage.getItem(KUNCI));
    return (Array.isArray(s) ? s : []).filter((b) => b && [b.id, b.tajuk, b.url, b.sumber].every((x) => typeof x === "string") &&
      Array.isArray(b.kategori) && !Number.isNaN(Date.parse(b.masa)));
  } catch { return []; }
}
const adaSimpan = (id) => simpanan.some((b) => b.id === id);
function tukarSimpan(b) {
  const asal = bacaSimpanan(); // baca semula: tab lain mungkin sudah mengubahnya
  const { id, tajuk, url, sumber, masa, bahasa, kategori, penulis, luar, tanpa_jam } = b;
  const baharu = asal.some((x) => x.id === id) ? asal.filter((x) => x.id !== id)
    : [{ id, tajuk, url, sumber, masa, bahasa, kategori, penulis, luar, tanpa_jam, ringkasan: b.ringkasan || "" }, ...asal];
  try { localStorage.setItem(KUNCI, JSON.stringify(baharu)); } catch { return false; }
  simpanan = baharu;
  return true;
}
function butangSimpan(b) {
  const x = el("button", "simpan");
  const papar = () => {
    const ada = adaSimpan(b.id);
    x.textContent = ada ? "Disimpan" : "Simpan";
    x.setAttribute("aria-pressed", String(ada));
    x.setAttribute("aria-label", `${x.textContent}: ${b.tajuk}`);
  };
  x.type = "button";
  papar();
  x.onclick = () => {
    if (!tukarSimpan(b)) { x.textContent = "Tidak dapat disimpan"; return; }
    if (tapis.disimpan) return lukis();
    papar();
    lukisKategori();
  };
  return x;
}

// ---- Carian dwibahasa (laman/glosari.js) ----
const ikutIstilah = new Map();
for (const baris of GLOSARI) for (const i of baris) ikutIstilah.set(i, [...(ikutIstilah.get(i) || []), ...baris]);
const PANJANG_ISTILAH = Math.max(...[...ikutIstilah.keys()].map((i) => i.split(" ").length));
// Kementerian Pendidikan dan Kementerian Pendidikan Tinggi ialah dua kementerian berlainan.
const KPT = /kementerian pendidikan tinggi|ministry of higher education|higher education ministry/g;
const MENTERI_KPT = /menteri pendidikan tinggi|higher education minister/g;
// Pecahkan carian kepada unit. Setiap unit mesti ada: seperti yang ditaip, atau istilah yang sama maksud.
function unitCarian() {
  const kata = $("cari").value.toLowerCase().replace(/[’‘]/g, "'").split(/\s+/).filter(Boolean), unit = [];
  for (let i = 0; i < kata.length;) {
    let n = Math.min(PANJANG_ISTILAH, kata.length - i);
    while (n > 1 && !ikutIstilah.has(kata.slice(i, i + n).join(" "))) n--;
    const taip = kata.slice(i, i + n), lain = (ikutIstilah.get(taip.join(" ")) || []).filter((x) => x !== taip.join(" "));
    // Perkataan penuh sahaja, supaya "ai" tidak menemui "nilai".
    unit.push({ taip, lain, corak: lain.length ? new RegExp(`(?:^|[^\\p{L}\\d])(?:${lain.join("|")})(?![\\p{L}\\d])`, "u") : null });
    i += n;
  }
  return unit;
}
function padan(b, unit) {
  if (!unit.length) return true;
  const teks = `${b.tajuk} ${b.ringkasan || ""} ${b.penulis || ""}`.toLowerCase().replace(/[’‘]/g, "'");
  const bersih = teks.replace(KPT, " kpt ").replace(MENTERI_KPT, " ");
  return unit.every((u) => u.taip.every((k) => teks.includes(k)) || u.corak?.test(bersih));
}

function sepadan(abaiKategori, tab = tapis.tab, disimpan = tapis.disimpan) {
  const kata = unitCarian();
  const kpm = tab === "kpm"; // satu sumber, satu bahasa: penapis itu disembunyikan
  const s = kpm ? "" : $("sumber").value, bh = kpm ? "" : $("bahasa").value, lok = kpm ? "" : $("lokasi").value;
  if (disimpan && !abaiKategori) { // semua tab sekali; hanya carian digunakan
    return simpanan.filter((b) => padan(b, kata))
      .sort((a, b) => Date.parse(b.masa) - Date.parse(a.masa));
  }
  return dalamTab(tab).filter((b) =>
    (!s || b.sumber === s) && (!bh || b.bahasa === bh) && (!lok || (lok === "luar") === Boolean(b.luar)) &&
    (abaiKategori || !tapis.kategori || b.kategori.includes(tapis.kategori)) &&
    padan(b, kata));
}

// Hasil carian yang sama dalam tab lain, dengan pautan. Carian dikekalkan apabila tab ditukar.
const hasilTab = (tab) => satukan(sepadan(true, tab, false)).length;
function hasilLain() {
  const unit = unitCarian();
  if (!unit.length || tapis.disimpan) return null;
  const pautanTab = (id, teks) => { const a = el("a", "", teks); a.href = "#" + id; return a; };
  const p = TAB.filter((t) => t.id !== "isu" && t.id !== tapis.tab).map((t) => [t, hasilTab(t.id)]).filter(([, n]) => n)
    .map(([t, n]) => pautanTab(t.id, `${n} hasil dalam ${t.nama}`));
  if (!arkib) for (const i of data.jejak || []) if (padan({ tajuk: i.tajuk, ringkasan: i.terang }, unit)) p.push(pautanTab(`isu/${i.id}`, `Jejak Isu: ${i.tajuk}`));
  if (!p.length) return null;
  const kotak = el("p", "hasil-lain", "Dalam tab lain: ");
  kotak.append(...p);
  return kotak;
}

// Satu kad bagi setiap berita: laporan portal lain disenaraikan di bawahnya.
function satukan(senarai) {
  const ikut = new Map();
  for (const b of senarai) {
    const k = b.kumpulan || b.id;
    if (ikut.has(k)) ikut.get(k).push(b);
    else ikut.set(k, [b]);
  }
  // Kedudukan ikut laporan terbaharu; tajuk ikut laporan utama yang mewakili majoriti sumber.
  return [...ikut.values()].map((g) => {
    const b = g.find((x) => x.utama) || g[0];
    return { b, terbaharu: g[0], lain: g.filter((x) => x !== b), rasmi: g.find((x) => x.rasmi)?.rasmi };
  });
}

function lukisTab() {
  const fokus = document.activeElement?.closest?.("#tab") && document.activeElement.hash;
  $("tab").replaceChildren(...TAB.map((t) => {
    const a = el("a", "", t.nama);
    a.href = "#" + t.id;
    if (t.id === tapis.tab) a.setAttribute("aria-current", "page");
    if (t.id === "isu") a.append(el("span", "", (data.jejak || []).length));
    else a.append(el("span", "", satukan(dalamTab(t.id)).length));
    return a;
  }));
  if (fokus) [...$("tab").children].find((a) => a.hash === fokus)?.focus({ preventScroll: true });
  for (const id of ["sumber", "bahasa", "lokasi"]) $(id).hidden = tapis.tab === "kpm";
  for (const a of $("kaki-tab").querySelectorAll("a")) {
    if (a.hash === "#" + tapis.tab) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
}
// Pautan tab dalam footer: buka bahagian itu dari atas.
$("kaki-tab").append(...TAB.map((t) => {
  const li = el("li"), a = el("a", "", t.nama);
  a.href = "#" + t.id;
  a.addEventListener("click", () => setTimeout(() => {
    scrollTo(0, 0);
    document.querySelector("#tab [aria-current]")?.focus({ preventScroll: true });
  }));
  li.append(a);
  return li;
}));

// Di atas tab Berita: isu yang dilaporkan paling banyak portal.
function lukisUtama() {
  const kotak = $("utama"), nS = namaSumber();
  const ditapis = $("cari").value.trim() || $("sumber").value || $("bahasa").value || $("lokasi").value || tapis.kategori || tapis.disimpan;
  kotak.hidden = tapis.tab !== "berita" || Boolean(arkib) || Boolean(ditapis);
  lukisTarikh(kotak.hidden);
  lukisRingkasan(kotak.hidden);
  if (kotak.hidden) return;
  const kumpulan = new Map(satukan(dalamTab("berita")).map((g) => [g.b.kumpulan, g]));
  const isu = (data.isu || []).map((id) => kumpulan.get(id)).filter(Boolean).map((g, no) => {
    // Satu pautan setiap portal: laporan utama dahulu, kemudian laporan terbaharu portal itu.
    const portal = new Map([[g.b.sumber, g.b]]);
    for (const x of g.lain) if (!portal.has(x.sumber)) portal.set(x.sumber, x);
    const pautanPortal = [...portal.values()].flatMap((x, i) => {
      const l = pautan(x, "portal", nS[x.sumber]);
      l.title = x.tajuk;
      l.setAttribute("aria-label", `${l.textContent}: ${x.tajuk}`);
      return i ? [", ", l] : [l];
    });
    const li = el("li", no ? "" : "teratas"), a = pautan(g.b, "", g.b.tajuk), p = el("p");
    a.lang = g.b.bahasa;
    li.append(a);
    p.append(...pautanPortal);
    if (no) { // isu lain ringkas: senarai portal dibuka apabila ditekan
      const d = el("details");
      d.append(el("summary", "", `${portal.size} portal`), p);
      li.append(d);
    } else {
      const isi = g.b.ringkasan || g.lain.find((x) => x.ringkasan && x.bahasa === g.b.bahasa)?.ringkasan;
      if (isi) { const r = el("p", "ringkasan", isi); r.lang = g.b.bahasa; li.append(r); }
      p.prepend(`${portal.size} portal: `);
      li.append(p);
    }
    return li;
  });
  kotak.hidden = !isu.length;
  const s = el("section", "p-isu"), ul = el("ul"), kepala = el("div", "kepala-kotak");
  ul.append(...isu);
  kepala.append(el("h2", "", "Isu Utama"));
  s.append(kepala, ul);
  kotak.replaceChildren(s);
  letakKongsi();
}
// Butang Kongsi ringkasan duduk di sebelah tajuk Isu Utama; tanpa Isu Utama, ia kekal dalam #ringkasan.
function letakKongsi() {
  const kongsi = $("ringkasan").querySelector(":scope > button"), kepala = $("utama").querySelector(".kepala-kotak");
  if (!kongsi || !kepala || $("utama").hidden) return;
  kepala.querySelector("button")?.remove();
  kepala.append(kongsi);
  $("ringkasan").hidden = !ringkasanBuka;
}

const namaSumber = () => Object.fromEntries(data.sumber.map((s) => [s.id, s.nama]));

function lukisKategori() {
  const semua = sepadan(true), kotak = $("kategori");
  const fokus = document.activeElement?.dataset?.id, skrol = kotak.scrollLeft;
  kotak.replaceChildren(...[{ id: "", nama: "Semua" }, ...data.kategori].map((k) => {
    const bil = satukan(k.id ? semua.filter((x) => x.kategori.includes(k.id)) : semua).length;
    if (!bil && k.id && k.id !== tapis.kategori) return null;
    const b = el("button", `k-${k.id || "semua"}`, k.nama);
    b.type = "button";
    b.dataset.id = k.id;
    b.setAttribute("aria-pressed", String(!tapis.disimpan && tapis.kategori === k.id));
    b.append(el("span", "", bil));
    b.onclick = () => { tapis.kategori = k.id; tapis.disimpan = false; mula(); };
    return b;
  }).filter(Boolean));
  if (simpanan.length || tapis.disimpan) {
    const b = el("button", "k-simpan", "Disimpan");
    b.type = "button";
    b.dataset.id = "disimpan";
    b.setAttribute("aria-pressed", String(tapis.disimpan));
    b.append(el("span", "", simpanan.length));
    b.onclick = () => { tapis.disimpan = !tapis.disimpan; tapis.kategori = ""; mula(); };
    kotak.firstChild.after(b);
  }
  kotak.scrollLeft = skrol;
  anakPanah();
  lukisTapis();
  if (fokus !== undefined) [...kotak.children].find((b) => b.dataset.id === fokus)?.focus({ preventScroll: true });
}

// ---- Penapis ringkas ----
function anakPanah() { // butang kiri dan kanan apabila kategori tidak muat sebaris
  const k = $("kategori"), hujung = k.scrollWidth - k.clientWidth;
  $("kat-kiri").hidden = k.scrollLeft < 4;
  $("kat-kanan").hidden = k.scrollLeft > hujung - 4;
}
function lukisTapis() {
  const n = ["tempoh", "sumber", "bahasa", "lokasi"].filter((id) => $(id).value && !$(id).hidden).length;
  $("tapis").textContent = n ? `Tapis (${n})` : "Tapis";
  $("tapis").classList.toggle("aktif", n > 0);
  $("kosongkan").hidden = !(n || $("cari").value || tapis.kategori || tapis.disimpan);
}
$("kosongkan").onclick = () => { // kembali kepada paparan asal: tiada carian, kategori atau pilihan Tapis
  const tempoh = $("tempoh").value;
  for (const id of ["cari", "tempoh", "sumber", "bahasa", "lokasi"]) $(id).value = "";
  tapis.kategori = "";
  tapis.disimpan = false;
  clearTimeout(tunda);
  rekodCarian(); // batalkan rekod carian yang belum dihantar
  $("kategori").scrollLeft = 0;
  // Di telefon, jangan buka papan kekunci: fokus pada butang Tapis di sebelah.
  $(matchMedia("(hover:hover)").matches ? "cari" : "tapis").focus({ preventScroll: true });
  if (data) tempoh ? tukarTempoh() : mula();
};
$("tapis").onclick = () => {
  const buka = $("menu-tapis").hidden;
  $("menu-tapis").hidden = !buka;
  $("tapis").setAttribute("aria-expanded", String(buka));
};
const licin = () => (matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth");
$("kat-kiri").onclick = () => $("kategori").scrollBy({ left: -$("kategori").clientWidth * 0.7, behavior: licin() });
$("kat-kanan").onclick = () => $("kategori").scrollBy({ left: $("kategori").clientWidth * 0.7, behavior: licin() });
$("kategori").addEventListener("scroll", anakPanah, { passive: true });
window.addEventListener("resize", anakPanah);
$("ke-atas").onclick = () => { scrollTo({ top: 0, behavior: licin() }); document.querySelector("h1 a").focus({ preventScroll: true }); };
window.addEventListener("scroll", () => { $("ke-atas").hidden = scrollY < 1200; }, { passive: true });

function pautan(b, kelas, teks) {
  const a = el("a", kelas, teks);
  if (/^https:\/\//.test(b.url)) a.href = b.url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function kad({ b, lain, terbaharu, rasmi }, p, namaSumber, namaKategori) {
  const li = el("li"), atas = el("p", "meta");
  atas.append(el("b", "", namaSumber[b.sumber] || b.sumber));
  if (b.penulis && !b.tajuk.includes(b.penulis)) atas.append(el("span", "", b.penulis));
  if (!b.tanpa_jam) { const t = el("time", "", masaPenuh(p)); t.dateTime = b.masa; atas.append(t); }
  if (Date.now() - new Date(terbaharu.masa) < (b.tanpa_jam ? 24 : JAM_BAHARU) * 36e5) atas.append(el("span", "baharu", "Baharu"));
  if (b.luar) atas.append(el("span", "luar", "Luar Negara"));
  li.append(atas);
  const a = pautan(b, "tajuk", b.tajuk);
  a.lang = b.bahasa;
  li.append(a);
  if (b.ringkasan) { const r = el("p", "ringkasan", b.ringkasan); r.lang = b.bahasa; li.append(r); }
  const kenyataan = rasmi && semuaBerita().find((x) => x.id === rasmi);
  if (kenyataan) {
    const r = el("p", "rasmi", "Rujukan rasmi: ");
    r.append(pautan(kenyataan, "", kenyataan.tajuk));
    li.append(r);
  }
  if (lain.length) {
    const j = el("p", "lain", "Juga dilaporkan: ");
    lain.forEach((x, i) => {
      const l = pautan(x, "", namaSumber[x.sumber] || x.sumber);
      l.title = x.tajuk;
      l.setAttribute("aria-label", `${l.textContent}: ${x.tajuk}`);
      j.append(i ? ", " : "", l);
      if (x.tarikh_lain) j.append(" (menyebut tarikh berbeza)");
    });
    li.append(j);
  }
  const kaki = el("div", "kaki"), label = el("p", "label-senarai"), aksi = el("div", "aksi-kad");
  for (const k of b.kategori) label.append(el("span", `label k-${k}`, namaKategori[k]));
  aksi.append(butangKongsi(b.tajuk, namaSumber[b.sumber] || b.sumber, b.url), butangSimpan(b));
  kaki.append(label, aksi);
  li.append(kaki);
  return li;
}

// ---- Kongsi ----
function butangKongsi(tajuk, sumber, url, nama = "Kongsi") {
  const kotak = el("span", "kongsi"), b = el("button", "", nama);
  const teks = `${tajuk}${sumber ? ` (${sumber})` : ""}`;
  b.type = "button";
  b.setAttribute("aria-label", `${nama}: ${tajuk.split("\n")[0]}`);
  b.onclick = async () => {
    if (navigator.share) {
      try { await navigator.share({ text: teks, url }); } catch { /* pengguna membatalkan */ }
      return;
    }
    const buka = kotak.children.length === 1;
    b.setAttribute("aria-expanded", String(buka));
    if (!buka) return kotak.replaceChildren(b);
    const e = encodeURIComponent, salin = el("button", "", "Salin");
    salin.type = "button";
    salin.onclick = async () => {
      try { await navigator.clipboard.writeText(`${teks}\n${url}`); salin.textContent = "Disalin"; }
      catch { salin.textContent = "Tidak dapat disalin"; }
    };
    kotak.append(pautan({ url: `https://wa.me/?text=${e(`${teks}\n${url}`)}` }, "", "WhatsApp"),
      pautan({ url: `https://t.me/share/url?url=${e(url)}&text=${e(teks)}` }, "", "Telegram"), salin);
  };
  kotak.append(b);
  return kotak;
}

// ---- Ringkasan untuk dikongsi: lima berita yang dilaporkan paling banyak portal.
// BM sahaja: berita yang sama dalam bahasa Inggeris tidak selalu dapat dikumpulkan bersama. ----
let ringkasanBuka = false;
function binaRingkasan() {
  const nS = namaSumber(), calon = satukan(dalamTab("berita").filter((b) => !b.luar));
  const pilih = (cukup) => calon.map((g) => {
    const g2 = [g.b, ...g.lain].filter((b) => cukup(new Date(b.masa)));
    const bm = g2.filter((x) => x.bahasa === "ms");
    // Utamakan pautan terus ke portal; pautan Google News terlalu panjang untuk mesej.
    const b = bm.find((x) => !x.url.startsWith("https://news.google.com/")) || bm[0];
    return { b, portal: new Set(g2.map((x) => x.sumber)).size };
  }).filter((x) => x.b).sort((a, b) => b.portal - a.portal || Date.parse(b.b.masa) - Date.parse(a.b.masa));
  let senarai = pilih((t) => fmtHari.format(t) === hariIni()), tempoh = "";
  if (senarai.length < 5) { senarai = pilih((t) => Date.now() - t < 864e5); tempoh = " (24 jam terakhir)"; }
  const dekat = akanDatang(tarikh.filter((t) => t.sah))[0];
  return {
    tajuk: `Berita Pendidikan, ${tarikhPendek(hariIni())}${tempoh}`,
    berita: senarai.slice(0, 5).map(({ b, portal }, i) =>
      `${i + 1}. ${b.tajuk} (${nS[b.sumber] || b.sumber}${portal > 1 ? `, ${portal} portal` : ""})\n${b.url}`),
    tarikh: dekat ? `Tarikh penting: ${dekat.tajuk}, ${dekat.tempoh.filter((x) => (x.tamat || x.mula) >= hariIni())
      .map((x) => (x.untuk ? `${x.untuk} ` : "") + julat(x)).join("; ")}` : "",
  };
}
function lukisRingkasan(sembunyi) {
  const kotak = $("ringkasan"), r = sembunyi ? null : binaRingkasan();
  kotak.hidden = !r?.berita.length;
  if (kotak.hidden) return;
  const b = el("button", "", ringkasanBuka ? "Tutup ringkasan" : "Kongsi ringkasan");
  b.type = "button";
  b.setAttribute("aria-expanded", String(ringkasanBuka));
  b.onclick = () => { ringkasanBuka = !ringkasanBuka; lukisRingkasan(false); letakKongsi(); document.querySelector("#utama .kepala-kotak button, #ringkasan > button")?.focus(); };
  kotak.replaceChildren(b);
  if (!ringkasanBuka) return;
  const isi = [...r.berita, r.tarikh].filter(Boolean).join("\n\n"), e = encodeURIComponent;
  const teks = `${r.tajuk}\n\n${isi}`, salin = el("button", "", "Salin"), aksi = el("p", "aksi");
  salin.type = "button";
  salin.onclick = async () => {
    try { await navigator.clipboard.writeText(`${teks}\n\nBerita lain: ${LAMAN}`); salin.textContent = "Disalin"; }
    catch { salin.textContent = "Tidak dapat disalin"; }
  };
  aksi.append(pautan({ url: `https://wa.me/?text=${e(`*${r.tajuk}*\n\n${isi}\n\nBerita lain: ${LAMAN}`)}` }, "", "WhatsApp"),
    pautan({ url: `https://t.me/share/url?url=${e(LAMAN)}&text=${e(teks)}` }, "", "Telegram"), salin);
  kotak.append(aksi, el("p", "pratonton", `${teks}\n\nBerita lain: ${LAMAN}`));
}

// ---- Tarikh penting (laman/tarikh.json; hanya yang ditanda "sah") ----
const hariIni = () => fmtHari.format(new Date());
const bezaHari = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
const tarikhPendek = (k) => { const [y, b, h] = k.split("-").map(Number); return `${h} ${BULAN[b - 1]} ${y}`; };
function julat({ mula, tamat }) {
  if (!tamat) return namaHari(mula);
  const sama = mula.slice(0, 7) === tamat.slice(0, 7);
  return `${sama ? Number(mula.slice(8)) : tarikhPendek(mula)} hingga ${tarikhPendek(tamat)}`;
}
function kiraan(t) {
  const ini = hariIni(), belum = t.tempoh.filter((x) => x.mula > ini).map((x) => x.mula).sort()[0];
  const kini = t.tempoh.filter((x) => x.mula <= ini && (x.tamat || x.mula) >= ini);
  if (kini.length) {
    const tamat = kini.map((x) => x.tamat || x.mula).sort().at(-1), n = bezaHari(ini, tamat);
    return n ? `Sedang berlangsung, tinggal ${n} hari` : "Hari ini";
  }
  const n = bezaHari(ini, belum);
  return n === 1 ? "Esok" : `${n} hari lagi`;
}
const akanDatang = (senarai) => senarai
  .filter((t) => t.tempoh.some((x) => (x.tamat || x.mula) >= hariIni()))
  .sort((a, b) => a.tempoh[0].mula.localeCompare(b.tempoh[0].mula));
// Nama fail mesti sepadan dengan nama_fail() dalam skrip/kalendar.py.
const failKalendar = (t, x) => "kalendar/" + `${x.mula} ${t.tajuk} ${x.untuk || ""}`.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") + ".ics";
function pautanGoogle(t, x) {
  const esok = new Date(Date.parse(x.tamat || x.mula) + 864e5).toISOString().slice(0, 10);
  const q = new URLSearchParams({ action: "TEMPLATE", text: t.tajuk + (x.untuk ? ` (${x.untuk})` : ""),
    dates: `${x.mula}/${esok}`.replaceAll("-", ""),
    details: [t.nota, ...t.sumber.map((s) => `Sumber: ${s.nama} ${s.url}`)].filter(Boolean).join("\n") });
  return `https://calendar.google.com/calendar/render?${q}`;
}
function butangKalendar(t) {
  const kotak = el("div", "kalendar"), b = el("button", "", "Tambah ke kalendar");
  b.type = "button";
  b.setAttribute("aria-label", `Tambah ke kalendar: ${t.tajuk}`);
  b.setAttribute("aria-expanded", "false");
  b.onclick = () => {
    const buka = kotak.children.length === 1;
    b.setAttribute("aria-expanded", String(buka));
    if (!buka) return kotak.replaceChildren(b);
    for (const x of t.tempoh.filter((y) => (y.tamat || y.mula) >= hariIni())) {
      const p = el("p", "", x.untuk ? `${x.untuk}: ` : ""), lain = el("a", "", "iPhone atau kalendar lain");
      lain.href = failKalendar(t, x);
      p.append(pautan({ url: pautanGoogle(t, x) }, "", "Google Calendar"), lain);
      kotak.append(p);
    }
  };
  kotak.append(b);
  return kotak;
}
function barisTarikh(t) {
  const li = el("li");
  li.append(el("b", "", t.tajuk), el("span", "kira", kiraan(t)));
  for (const x of t.tempoh) li.append(el("p", "", (x.untuk ? `${x.untuk}: ` : "") + julat(x)));
  if (t.nota) li.append(el("p", "", t.nota));
  const p = el("p", "", "Sumber: ");
  t.sumber.forEach((s, i) => p.append(i ? ", " : "", pautan(s, "", s.nama)));
  li.append(p);
  if (t.sah) li.append(butangKalendar(t));
  return li;
}
// Jalur ringkas: tajuk dan kiraan sahaja; butiran, sumber dan kalendar dibuka apabila ditekan.
function jalurTarikh(t) {
  const li = el("li"), d = el("details"), s = el("summary"), butiran = barisTarikh(t);
  s.append(el("b", "", t.tajuk), el("span", "kira", kiraan(t).replace("Sedang berlangsung, tinggal", "Tinggal")));
  const isi = el("div");
  isi.append(...[...butiran.childNodes].slice(2)); // tajuk dan kiraan sudah ada dalam ringkasan
  if (t.tempoh.some((x) => /^Kumpulan/.test(x.untuk || ""))) {
    isi.querySelector(".kalendar").before(el("p", "", "Kumpulan A: Kedah, Kelantan dan Terengganu. Kumpulan B: negeri lain dan Wilayah Persekutuan."));
  }
  d.append(s, isi);
  li.append(d);
  return li;
}
let tarikhPenuh = false;
function lukisTarikh(sembunyi) {
  const kotak = $("tarikh"), senarai = akanDatang(tarikh.filter((t) => t.sah));
  kotak.hidden = sembunyi || !senarai.length;
  if (kotak.hidden) return;
  const ringkas = matchMedia("(max-width:40rem)").matches ? 2 : 4;
  const ul = el("ul"), b = el("button", "", tarikhPenuh ? "Terdekat sahaja" : `Semua ${senarai.length} tarikh`);
  ul.append(...(tarikhPenuh ? senarai : senarai.slice(0, ringkas)).map(jalurTarikh));
  b.type = "button";
  b.setAttribute("aria-expanded", String(tarikhPenuh));
  b.onclick = () => { tarikhPenuh = !tarikhPenuh; lukisTarikh(false); $("tarikh").querySelector(".kepala-kotak button").focus(); };
  const kepala = el("div", "kepala-kotak");
  kepala.append(el("h2", "", "Tarikh Penting"), ...(senarai.length > ringkas ? [b] : []));
  kotak.replaceChildren(kepala, ul);
}

// ---- Jejak isu ----
function barisBerita(b, nS, tambahan) {
  const li = el("li"), a = pautan(b, "tajuk", b.tajuk), p = el("p", "meta");
  a.lang = b.bahasa;
  p.append(el("b", "", nS[b.sumber] || b.sumber));
  if (b.penulis && !b.tajuk.includes(b.penulis)) p.append(el("span", "", b.penulis));
  if (tambahan) p.append(el("span", "", tambahan));
  li.append(a, p);
  if (b.lain?.length) {
    const j = el("p", "lain", "Juga dilaporkan: ");
    b.lain.forEach((x, i) => {
      const l = pautan(x, "", nS[x.sumber] || x.sumber);
      l.title = x.tajuk;
      l.setAttribute("aria-label", `${l.textContent}: ${x.tajuk}`);
      j.append(i ? ", " : "", l);
    });
    li.append(j);
  }
  return li;
}
const isuMenaik = new Set(); // id isu yang garis masanya disusun terlama dahulu
function pilihSusunan(id, garisMasa) {
  const kotak = el("div", "susun"), label = el("label", "", "Susun ikut tarikh laporan"), pilih = el("select");
  pilih.id = `susun-${id}`;
  label.htmlFor = pilih.id;
  pilih.append(new Option("Terbaharu dahulu", "turun"), new Option("Terlama dahulu", "naik"));
  pilih.value = isuMenaik.has(id) ? "naik" : "turun";
  pilih.onchange = () => {
    if (pilih.value === "naik") isuMenaik.add(id); else isuMenaik.delete(id);
    garisMasa.append(...[...garisMasa.children].reverse());
  };
  kotak.append(label, pilih);
  return kotak;
}
function lukisIsu() {
  const nS = namaSumber(), pilihan = location.hash.split("/")[1];
  const lama = [...document.querySelectorAll("details.isu")], terbuka = new Set(lama.filter((d) => d.open).map((d) => d.id));
  return (data.jejak || []).map((isu) => {
    const d = el("details", "isu"), s = el("summary"), badan = el("div");
    d.id = `isu-${isu.id}`;
    d.open = lama.length ? terbuka.has(d.id) : pilihan === isu.id; // tertutup kecuali dibuka pembaca atau melalui pautan kongsi
    s.append(el("h2", "", isu.tajuk), el("p", "", isu.terang),
      el("p", "meta", `${isu.laporan} laporan daripada ${isu.portal} sumber. Terkini: ${tarikhPendek(isu.hari[0].tarikh)}.`));
    badan.append(butangKongsi(`Jejak isu: ${isu.tajuk}`, "", `${LAMAN}#isu/${isu.id}`, "Kongsi isu ini"));
    const ol = el("ol", "garis-masa");
    for (const h of isuMenaik.has(isu.id) ? [...isu.hari].reverse() : isu.hari) {
      const li = el("li"), ul = el("ul");
      ul.append(...h.peristiwa.map((b) => barisBerita(b, nS)));
      li.append(el("h3", "", namaHari(h.tarikh)), ul);
      if (h.lagi) li.append(el("p", "lain", `${h.lagi} laporan lain pada hari ini.`));
      ol.append(li);
    }
    if (isu.hari.length > 1) badan.append(pilihSusunan(isu.id, ol));
    badan.append(ol);
    if (isu.rencana.length) {
      const ul = el("ul", "rencana-isu");
      ul.append(...isu.rencana.map((b) => barisBerita(b, nS, tarikhPendek(b.tarikh))));
      badan.append(el("h3", "", "Rencana berkaitan"), ul);
    }
    d.append(s, badan);
    return d;
  }).concat(el("p", "nota", "Garis masa dibina daripada laporan yang dikumpul sejak 25 November 2026. Laporan yang lebih awal mungkin tiada."));
}
function lukis() {
  lukisTab();
  lukisUtama();
  $("penapis").hidden = tapis.tab === "isu";
  if (tapis.tab === "isu") {
    $("lagi").hidden = true;
    return $("senarai").replaceChildren(...lukisIsu());
  }
  lukisKategori();
  const hasil = satukan(sepadan(false)), senarai = $("senarai");
  const nS = namaSumber();
  const nK = Object.fromEntries(data.kategori.map((k) => [k.id, k.nama]));
  const keping = el("div", "hari-grid");
  let hari, ul, blok;
  for (const g of hasil.slice(0, tapis.had)) {
    const h = fmtHari.format(new Date(g.terbaharu.masa));
    if (h !== hari) {
      hari = h;
      blok = el("section", "hari-blok tunggal");
      blok.append(tajukHari(hari), (ul = el("ul", "hari-senarai")));
      keping.append(blok);
    } else blok.classList.remove("tunggal"); // lebih daripada satu berita: guna lebar penuh
    ul.append(kad(g, pecah(new Date(g.b.masa)), nS, nK));
  }
  if (!hasil.length) {
    keping.append(el("p", "kosong", tapis.disimpan ? "Tiada berita disimpan yang sepadan. Tekan Simpan pada mana-mana berita untuk menyimpannya dalam pelayar ini." : semuaBerita().length
      ? "Tiada kandungan sepadan dalam bahagian ini. Cuba kata carian lain atau pilih Semua."
      : "Belum ada berita. Berita akan masuk selepas kemas kini setiap jam yang pertama."));
  }
  senarai.replaceChildren(...[hasilLain(), keping].filter(Boolean));
  if (tapis.disimpan && hasil.length) keping.prepend(el("p", "nota", "Senarai ini disimpan dalam pelayar ini sahaja. Ia hilang jika data pelayar dipadam."));
  $("lagi").hidden = hasil.length <= tapis.had;
}

// Untuk semakan pengurus sahaja: dipaparkan apabila alamat berakhir dengan #semakan.
function lukisDitolak() {
  const semak = location.hash === "#semakan";
  const d = data.ditolak || [], nS = Object.fromEntries(data.sumber.map((s) => [s.id, s.nama]));
  $("ditolak").hidden = !semak;
  $("ditolak").open = semak;
  $("cadangan").hidden = !semak;
  if (!semak) return $("ditolak-senarai").replaceChildren();
  const senaraiTarikh = (tajuk, li) => {
    const ul = el("ul");
    ul.append(...li);
    return [el("h2", "", `${tajuk} (${li.length})`), ul];
  };
  const ikutId = new Map(data.berita.map((b) => [b.id, b]));
  const ragu = (data.gabungan_ragu || []).map((kad) => {
    const li = el("li"), ul = el("ul");
    li.append(el("b", "", `Kad: ${ikutId.get(kad[0][0])?.tajuk || ""}`), ul);
    kad.forEach((kisah, n) => {
      const x = el("li", "", `Kisah ${n + 1}: `);
      kisah.map((id) => ikutId.get(id)).filter(Boolean).forEach((b, i) => x.append(i ? "; " : "", pautan(b, "", b.tajuk), ` ${nS[b.sumber] || b.sumber}`));
      ul.append(x);
    });
    return li;
  });
  const [tajukRagu, senaraiRagu] = senaraiTarikh("Kad gabungan untuk disemak", ragu);
  $("cadangan").replaceChildren(
    tajukRagu, el("p", "nota", ragu.length ? "Adakah semua laporan dalam kad ini tentang kisah yang sama? Jika tidak, laporan yang berbeza perlu dipisahkan."
      : "Tiada kad yang meragukan."), senaraiRagu,
    ...senaraiTarikh("Tarikh menunggu pengesahan", akanDatang(tarikh.filter((t) => !t.sah)).map(barisTarikh)),
    ...senaraiTarikh("Tarikh yang dikesan dalam berita", (data.cadangan_tarikh || []).map((b) => {
      const li = el("li", "", `${tarikhPendek(b.tarikh)}: `);
      li.append(pautan(b, "", b.tajuk), ` ${nS[b.sumber] || b.sumber}`);
      return li;
    })));
  $("ditolak-tajuk").textContent = `Berita yang ditapis keluar dalam 14 hari (${d.length})`;
  $("ditolak-senarai").replaceChildren(...d.map((b) => {
    const li = el("li");
    li.append(pautan(b, "", b.tajuk), el("span", "", ` ${nS[b.sumber] || b.sumber}, ${b.sebab}`));
    return li;
  }));
}

function lukisStatus() {
  $("sumber-info").replaceChildren(...data.sumber.map((s) => el("li", "", s.nama)));
  const portal = data.berita.filter((b) => jenis(b) !== "kpm");
  $("lokasi-info").textContent = `Lokasi ${portal.filter((b) => b.disemak).length} daripada ${portal.length} laporan portal disahkan dengan membaca isi artikel. Lokasi yang lain ditentukan daripada tajuk dan bahagian laman.`;
  const t = new Date(data.dikemaskini), p = pecah(t);
  const lewat = Date.now() - t > 3 * 36e5;
  const bila = hariDekat(p.hari).toLowerCase() || namaHari(p.hari);
  if (arkib) {
    $("status").textContent = `Arkib ${namaBulan(arkib.bulan)}: ${satukan(arkib.berita).length} berita daripada ${arkib.berita.length} laporan.`;
    return;
  }
  $("status").textContent = `${satukan(data.berita).length} berita daripada ${data.berita.length} laporan. Dikemas kini ${bila}, ${masaPenuh(p)}.` +
    (lewat ? " Kemas kini terbaharu lewat daripada biasa." : "");
}

const namaBulan = (k) => `${BULAN[Number(k.slice(5)) - 1]} ${k.slice(0, 4)}`;

function lukisTempoh() {
  const pilih = $("tempoh"), semasa = pilih.value;
  pilih.replaceChildren(new Option("Terkini", ""),
    ...(data.arkib || []).map((a) => new Option(`Arkib ${namaBulan(a.bulan)} (${a.bil})`, a.bulan)));
  pilih.value = semasa;
}

async function tukarTempoh() {
  const bulan = $("tempoh").value;
  if (!bulan) { arkib = null; lukisStatus(); return mula(); }
  $("status").textContent = `Memuatkan arkib ${namaBulan(bulan)}…`;
  try {
    const r = await fetch(`data/arkib/${bulan}.json`, { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    const hasil = await r.json();
    if ($("tempoh").value !== bulan) return; // pilihan sudah ditukar semasa memuat
    arkib = hasil;
    lukisStatus();
    mula();
  } catch {
    if ($("tempoh").value !== bulan) return;
    $("tempoh").value = arkib ? arkib.bulan : "";
    $("status").textContent = `Arkib ${namaBulan(bulan)} tidak dapat dimuatkan. Semak sambungan internet, kemudian pilih semula.`;
  }
}

function mula() { tapis.had = SEHALAMAN; lukis(); }

async function muat() {
  try {
    const r = await fetch("data/berita.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    const baharu = await r.json();
    if (data && data.dikemaskini === baharu.dikemaskini) return lukisStatus();
    const pertama = !data;
    try {
      const t = await fetch("tarikh.json", { cache: "no-cache" });
      if (t.ok) tarikh = await t.json();
    } catch { /* kotak tarikh disembunyikan; berita tetap dipaparkan */ }
    data = baharu;
    if (pertama) for (const s of data.sumber) $("sumber").append(new Option(s.nama, s.id));
    lukisTempoh();
    lukisStatus();
    lukis();
    if (pertama) { tunjukSemakan(); tunjukIsu(); } else lukisDitolak();
  } catch {
    $("status").textContent = data
      ? "Tidak dapat menyemak berita baharu. Berita di bawah ialah salinan terakhir."
      : "Berita tidak dapat dimuatkan. Semak sambungan internet, kemudian muat semula halaman.";
  }
}

window.addEventListener("storage", (e) => { if (e.key === KUNCI || e.key === null) { simpanan = bacaSimpanan(); if (data) lukis(); } });
// ---- Kiraan pelawat dan perkataan carian (Google Sheet pengurus melalui Apps Script) ----
// Tiada nama, e-mel atau pengecam pembaca dihantar. Laman berfungsi seperti biasa jika perkhidmatan ini gagal.
const PENGIRA = "https://script.google.com/macros/s/AKfycbz97Q0pFluqVi39bOuOy9lyw3mYxBeA7-7gzdlo9rfUQnS-1Mc5aAE_x76zTiU66a7YIQ/exec";
const LAMAN_SEBENAR = location.origin + location.pathname === LAMAN; // salinan tempatan dan ujian tidak dikira
async function hubungiPengira(isi) {
  const r = await fetch(PENGIRA, { ...(isi && { method: "POST", body: JSON.stringify(isi) }), credentials: "omit", signal: AbortSignal.timeout(20e3) });
  const j = await r.json();
  if (!j.ok) throw new Error("tidak direkod");
  return j;
}
let hariDikira = "";
async function kiraPelawat() {
  const ini = hariIni();
  if (!LAMAN_SEBENAR || hariDikira === ini) return;
  hariDikira = ini;
  try {
    let j;
    // Satu pelayar dikira sekali sehari. Tanpa storan pelayar, kiraan dibaca sahaja.
    let sudah = true;
    try { sudah = localStorage.getItem("hari-lawatan") === ini; localStorage.setItem("hari-lawatan", ini); } catch { sudah = true; }
    try { j = await hubungiPengira(sudah ? null : { a: "lawat" }); }
    catch (ralat) { if (!sudah) localStorage.removeItem("hari-lawatan"); throw ralat; }
    if (![j.hari, j.jumlah].every((n) => Number.isSafeInteger(n) && n >= 0)) return;
    const n = (x) => x.toLocaleString("en-MY");
    $("pelawat-hari").textContent = n(j.hari);
    $("pelawat-jumlah").textContent = n(j.jumlah);
    $("pelawat").hidden = false;
  } catch { /* kiraan kekal tersembunyi */ }
}
const sudahDirekod = new Set();
let tundaRekod;
function rekodCarian() {
  clearTimeout(tundaRekod);
  tundaRekod = setTimeout(() => {
    const q = $("cari").value.trim().replace(/\s+/g, " ").toLowerCase();
    if (!LAMAN_SEBENAR || !data || q.length < 3 || q.length > 60 || q.includes("@") || q.replace(/\D/g, "").length >= 7 || sudahDirekod.has(q)) return;
    sudahDirekod.add(q);
    hubungiPengira({ a: "cari", q, n: TAB.reduce((n, t) => n + (t.id === "isu" ? 0 : hasilTab(t.id)), 0) }).catch(() => {});
  }, 2500); // selepas pembaca berhenti menaip
}

let tunda;
$("cari").oninput = () => { clearTimeout(tunda); tunda = setTimeout(() => data && mula(), 150); rekodCarian(); };
$("sumber").onchange = $("bahasa").onchange = $("lokasi").onchange = () => data && mula();
$("tempoh").onchange = () => data && tukarTempoh();
$("lagi").onclick = () => { tapis.had += SEHALAMAN; lukis(); };
window.addEventListener("hashchange", () => { tapis.tab = dariHash(); tapis.kategori = ""; tapis.disimpan = false; if (data) { mula(); tunjukSemakan(); tunjukIsu(); } });
function tunjukIsu() {
  const id = location.hash.split("/")[1];
  const d = tapis.tab === "isu" && id && $(`isu-${id}`);
  if (d) { d.open = true; d.scrollIntoView(); }
}
function tunjukSemakan() {
  lukisDitolak();
  if (location.hash === "#semakan") $("cadangan").scrollIntoView();
}
muat();
kiraPelawat();
setInterval(muat, 10 * 60e3);
document.addEventListener("visibilitychange", () => { if (!document.hidden) { muat(); kiraPelawat(); } });
