"use strict";
const SEHALAMAN = 60, JAM_BAHARU = 3, ZON = "Asia/Kuala_Lumpur";
const $ = (id) => document.getElementById(id);
const TAB = [
  { id: "berita", nama: "Berita" }, { id: "kpm", nama: "KPM" }, { id: "rencana", nama: "Rencana" },
];
const dariHash = () => (TAB.some((t) => "#" + t.id === location.hash) ? location.hash.slice(1) : "berita");
const tapis = { tab: dariHash(), kategori: "", had: SEHALAMAN };
let data = null;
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

function sepadan(abaiKategori) {
  const kata = $("cari").value.toLowerCase().split(/\s+/).filter(Boolean);
  const kpm = tapis.tab === "kpm"; // satu sumber, satu bahasa: penapis itu disembunyikan
  const s = kpm ? "" : $("sumber").value, bh = kpm ? "" : $("bahasa").value, lok = kpm ? "" : $("lokasi").value;
  return dalamTab(tapis.tab).filter((b) =>
    (!s || b.sumber === s) && (!bh || b.bahasa === bh) && (!lok || (lok === "luar") === Boolean(b.luar)) &&
    (abaiKategori || !tapis.kategori || b.kategori.includes(tapis.kategori)) &&
    kata.every((k) => `${b.tajuk} ${b.ringkasan} ${b.penulis || ""}`.toLowerCase().includes(k)));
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
    a.append(el("span", "", satukan(dalamTab(t.id)).length));
    return a;
  }));
  if (fokus) [...$("tab").children].find((a) => a.hash === fokus)?.focus({ preventScroll: true });
  for (const id of ["sumber", "bahasa", "lokasi"]) $(id).hidden = tapis.tab === "kpm";
}

// Di atas tab Berita: kenyataan rasmi terbaharu dan isu yang dilaporkan paling banyak portal.
function lukisUtama() {
  const kotak = $("utama"), nS = namaSumber();
  const ditapis = $("cari").value.trim() || $("sumber").value || $("bahasa").value || $("lokasi").value || tapis.kategori;
  kotak.hidden = tapis.tab !== "berita" || Boolean(arkib) || Boolean(ditapis);
  if (kotak.hidden) return;
  const panel = (kelas, tajuk, item) => {
    const s = el("section", kelas), ul = el("ul");
    ul.append(...item);
    s.append(el("h2", "", tajuk), ul);
    return s;
  };
  const baris = (b, nota) => {
    const li = el("li"), a = pautan(b, "", b.tajuk);
    a.lang = b.bahasa;
    const p = el("p");
    p.append(...[nota].flat());
    li.append(a, p);
    return li;
  };
  const kumpulan = new Map(satukan(dalamTab("berita")).map((g) => [g.b.kumpulan, g]));
  const isu = (data.isu || []).map((id) => kumpulan.get(id)).filter(Boolean).map((g) => {
    // Satu pautan setiap portal: laporan utama dahulu, kemudian laporan terbaharu portal itu.
    const portal = new Map([[g.b.sumber, g.b]]);
    for (const x of g.lain) if (!portal.has(x.sumber)) portal.set(x.sumber, x);
    return baris(g.b, [`${portal.size} portal: `, ...[...portal.values()].flatMap((x, i) => {
      const l = pautan(x, "portal", nS[x.sumber]);
      l.title = x.tajuk;
      l.setAttribute("aria-label", `${l.textContent}: ${x.tajuk}`);
      return i ? [", ", l] : [l];
    })]);
  });
  const rasmi = dalamTab("kpm").slice(0, 3).map((b) => baris(b, namaHari(fmtHari.format(new Date(b.masa)))));
  const panelRasmi = panel("p-rasmi", "Rasmi KPM", rasmi), semua = el("a", "semua", "Lihat semua kenyataan KPM");
  semua.href = "#kpm";
  panelRasmi.append(semua);
  kotak.replaceChildren(...(rasmi.length ? [panelRasmi] : []), ...(isu.length ? [panel("p-isu", "Isu Utama", isu)] : []));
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
    b.setAttribute("aria-pressed", String(tapis.kategori === k.id));
    b.append(el("span", "", bil));
    b.onclick = () => { tapis.kategori = k.id; mula(); };
    return b;
  }).filter(Boolean));
  kotak.scrollLeft = skrol;
  if (fokus !== undefined) [...kotak.children].find((b) => b.dataset.id === fokus)?.focus({ preventScroll: true });
}

function pautan(b, kelas, teks) {
  const a = el("a", kelas, teks);
  if (/^https:\/\//.test(b.url)) a.href = b.url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function kad({ b, lain, terbaharu, rasmi }, p, namaSumber, namaKategori) {
  const li = el("li");
  if (Date.now() - new Date(terbaharu.masa) < (b.tanpa_jam ? 24 : JAM_BAHARU) * 36e5) li.append(el("span", "baharu", "Baharu"));
  if (b.luar) li.append(el("span", "luar", "Luar Negara"));
  const a = pautan(b, "tajuk", b.tajuk);
  a.lang = b.bahasa;
  li.append(a);
  if (b.ringkasan) { const r = el("p", "ringkasan", b.ringkasan); r.lang = b.bahasa; li.append(r); }
  const meta = el("p", "meta");
  meta.append(el("b", "", namaSumber[b.sumber] || b.sumber));
  if (b.penulis && !b.tajuk.includes(b.penulis)) meta.append(el("span", "", b.penulis));
  if (!b.tanpa_jam) { const t = el("time", "", masaPenuh(p)); t.dateTime = b.masa; meta.append(t); }
  for (const k of b.kategori) meta.append(el("span", `label k-${k}`, namaKategori[k]));
  li.append(meta);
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
  return li;
}

function lukis() {
  lukisTab();
  lukisUtama();
  lukisKategori();
  const hasil = satukan(sepadan(false)), senarai = $("senarai");
  const nS = namaSumber();
  const nK = Object.fromEntries(data.kategori.map((k) => [k.id, k.nama]));
  const keping = document.createDocumentFragment();
  let hari, ul;
  for (const g of hasil.slice(0, tapis.had)) {
    const h = fmtHari.format(new Date(g.terbaharu.masa));
    if (h !== hari) {
      hari = h;
      keping.append(tajukHari(hari), (ul = el("ul", "hari-senarai")));
    }
    ul.append(kad(g, pecah(new Date(g.b.masa)), nS, nK));
  }
  if (!hasil.length) {
    keping.append(el("p", "kosong", semuaBerita().length
      ? "Tiada kandungan sepadan dalam bahagian ini. Cuba kata carian lain atau pilih Semua."
      : "Belum ada berita. Berita akan masuk selepas kemas kini setiap jam yang pertama."));
  }
  senarai.replaceChildren(keping);
  $("lagi").hidden = hasil.length <= tapis.had;
}

// Untuk semakan pengurus sahaja: dipaparkan apabila alamat berakhir dengan #semakan.
function lukisDitolak() {
  const semak = location.hash === "#semakan";
  const d = data.ditolak || [], nS = Object.fromEntries(data.sumber.map((s) => [s.id, s.nama]));
  $("ditolak").hidden = !semak;
  $("ditolak").open = semak;
  if (!semak) return $("ditolak-senarai").replaceChildren();
  $("ditolak-tajuk").textContent = `Berita yang ditapis keluar dalam 14 hari (${d.length})`;
  $("ditolak-senarai").replaceChildren(...d.map((b) => {
    const li = el("li");
    li.append(pautan(b, "", b.tajuk), el("span", "", ` ${nS[b.sumber] || b.sumber}, ${b.sebab}`));
    return li;
  }));
}

function lukisStatus() {
  $("sumber-info").textContent = `Sumber: ${data.sumber.map((s) => s.nama).join(", ")}.`;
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
    data = baharu;
    if (pertama) for (const s of data.sumber) $("sumber").append(new Option(s.nama, s.id));
    lukisTempoh();
    lukisStatus();
    lukis();
    if (pertama) tunjukSemakan(); else lukisDitolak();
  } catch {
    $("status").textContent = data
      ? "Tidak dapat menyemak berita baharu. Berita di bawah ialah salinan terakhir."
      : "Berita tidak dapat dimuatkan. Semak sambungan internet, kemudian muat semula halaman.";
  }
}

let tunda;
$("cari").oninput = () => { clearTimeout(tunda); tunda = setTimeout(() => data && mula(), 150); };
$("sumber").onchange = $("bahasa").onchange = $("lokasi").onchange = () => data && mula();
$("tempoh").onchange = () => data && tukarTempoh();
$("lagi").onclick = () => { tapis.had += SEHALAMAN; lukis(); };
window.addEventListener("hashchange", () => { tapis.tab = dariHash(); tapis.kategori = ""; if (data) { mula(); tunjukSemakan(); } });
function tunjukSemakan() {
  lukisDitolak();
  if (location.hash === "#semakan") $("ditolak").scrollIntoView();
}
muat();
setInterval(muat, 10 * 60e3);
document.addEventListener("visibilitychange", () => { if (!document.hidden) muat(); });
