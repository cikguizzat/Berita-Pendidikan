"use strict";
const SEHALAMAN = 60, JAM_BAHARU = 3, ZON = "Asia/Kuala_Lumpur";
const $ = (id) => document.getElementById(id);
const tapis = { kategori: "", had: SEHALAMAN };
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
  const tarikh = `${HARI[new Date(Date.UTC(y, b - 1, h)).getUTCDay()]}, ${h} ${BULAN[b - 1]}`;
  if (kunci === fmtHari.format(new Date())) return `Hari ini, ${tarikh}`;
  if (kunci === fmtHari.format(new Date(Date.now() - 864e5))) return `Semalam, ${tarikh}`;
  return `${tarikh} ${y}`;
}

function sepadan(abaiKategori) {
  const kata = $("cari").value.toLowerCase().split(/\s+/).filter(Boolean);
  const s = $("sumber").value, bh = $("bahasa").value, lok = $("lokasi").value;
  return (arkib || data).berita.filter((b) =>
    (!s || b.sumber === s) && (!bh || b.bahasa === bh) && (!lok || (lok === "luar") === Boolean(b.luar)) &&
    (abaiKategori || !tapis.kategori || b.kategori.includes(tapis.kategori)) &&
    kata.every((k) => `${b.tajuk} ${b.ringkasan}`.toLowerCase().includes(k)));
}

// Satu kad bagi setiap berita: laporan portal lain disenaraikan di bawahnya.
function satukan(senarai) {
  const ikut = new Map();
  for (const b of senarai) {
    const k = b.kumpulan || b.id;
    if (ikut.has(k)) ikut.get(k).lain.push(b);
    else ikut.set(k, { b, lain: [] });
  }
  return [...ikut.values()];
}

function lukisKategori() {
  const semua = sepadan(true), kotak = $("kategori");
  const fokus = document.activeElement?.dataset?.id, skrol = kotak.scrollLeft;
  kotak.replaceChildren(...[{ id: "", nama: "Semua" }, ...data.kategori].map((k) => {
    const b = el("button", `k-${k.id || "semua"}`, k.nama);
    b.type = "button";
    b.dataset.id = k.id;
    b.setAttribute("aria-pressed", String(tapis.kategori === k.id));
    b.append(el("span", "", satukan(k.id ? semua.filter((x) => x.kategori.includes(k.id)) : semua).length));
    b.onclick = () => { tapis.kategori = k.id; mula(); };
    return b;
  }));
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

function kad(b, lain, p, namaSumber, namaKategori) {
  const li = el("li");
  if (Date.now() - new Date(b.masa) < (b.tanpa_jam ? 24 : JAM_BAHARU) * 36e5) li.append(el("span", "baharu", "Baharu"));
  if (b.luar) li.append(el("span", "luar", "Luar Negara"));
  const a = pautan(b, "tajuk", b.tajuk);
  a.lang = b.bahasa;
  li.append(a);
  if (b.ringkasan) { const r = el("p", "ringkasan", b.ringkasan); r.lang = b.bahasa; li.append(r); }
  const meta = el("p", "meta");
  meta.append(el("b", "", namaSumber[b.sumber] || b.sumber));
  if (!b.tanpa_jam) { const t = el("time", "", masaPenuh(p)); t.dateTime = b.masa; meta.append(t); }
  for (const k of b.kategori) meta.append(el("span", `label k-${k}`, namaKategori[k]));
  li.append(meta);
  if (lain.length) {
    const j = el("p", "lain", "Juga dilaporkan: ");
    lain.forEach((x, i) => {
      const l = pautan(x, "", namaSumber[x.sumber] || x.sumber);
      l.title = x.tajuk;
      l.setAttribute("aria-label", `${l.textContent}: ${x.tajuk}`);
      j.append(i ? ", " : "", l);
    });
    li.append(j);
  }
  return li;
}

function lukis() {
  lukisKategori();
  const hasil = satukan(sepadan(false)), senarai = $("senarai");
  const nS = Object.fromEntries(data.sumber.map((s) => [s.id, s.nama]));
  const nK = Object.fromEntries(data.kategori.map((k) => [k.id, k.nama]));
  const keping = document.createDocumentFragment();
  let hari, jam, jadual, ul;
  for (const { b, lain } of hasil.slice(0, tapis.had)) {
    const p = pecah(new Date(b.masa));
    if (p.hari !== hari) {
      hari = p.hari; jam = undefined;
      keping.append(el("h2", "", namaHari(hari)), (jadual = el("div", "jadual")));
    }
    if (b.tanpa_jam) p.jam = null;
    if (p.jam !== jam) {
      jam = p.jam;
      const baris = el("section", "jam");
      ul = el("ul");
      baris.append(el("h3", "", jam === null ? "Tiada jam" : `${jam12(jam)} ${waktu(jam)}`), ul);
      jadual.append(baris);
    }
    ul.append(kad(b, lain, p, nS, nK));
  }
  if (!hasil.length) {
    keping.append(el("p", "kosong", (arkib || data).berita.length
      ? "Tiada berita sepadan. Cuba kata carian lain atau pilih Semua."
      : "Belum ada berita. Berita akan masuk selepas kemas kini setiap jam yang pertama."));
  }
  senarai.replaceChildren(keping);
  $("lagi").hidden = hasil.length <= tapis.had;
}

function lukisDitolak() {
  const d = data.ditolak || [], nS = Object.fromEntries(data.sumber.map((s) => [s.id, s.nama]));
  $("ditolak").hidden = !d.length;
  $("ditolak-tajuk").textContent = `Berita yang ditapis keluar dalam 14 hari (${d.length})`;
  $("ditolak-senarai").replaceChildren(...d.map((b) => {
    const li = el("li");
    li.append(pautan(b, "", b.tajuk), el("span", "", ` ${nS[b.sumber] || b.sumber}, ${b.sebab}`));
    return li;
  }));
}

function lukisStatus() {
  $("sumber-info").textContent = `Sumber: ${data.sumber.map((s) => s.nama).join(", ")}.`;
  const t = new Date(data.dikemaskini), p = pecah(t);
  const lewat = Date.now() - t > 3 * 36e5;
  const hari = namaHari(p.hari).split(",")[0].toLowerCase();
  const bila = /^(hari ini|semalam)$/.test(hari) ? hari : namaHari(p.hari);
  if (arkib) {
    $("status").textContent = `Arkib ${namaBulan(arkib.bulan)}: ${satukan(arkib.berita).length} berita daripada ${arkib.berita.length} laporan.`;
    return;
  }
  $("status").textContent = `${satukan(data.berita).length} berita daripada ${data.berita.length} laporan dalam 30 hari. Dikemas kini ${bila}, ${masaPenuh(p)}.` +
    (lewat ? " Kemas kini terbaharu lewat daripada biasa." : "");
}

const namaBulan = (k) => `${BULAN[Number(k.slice(5)) - 1]} ${k.slice(0, 4)}`;

function lukisTempoh() {
  const pilih = $("tempoh"), semasa = pilih.value;
  pilih.replaceChildren(new Option("30 hari terkini", ""),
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
    lukisDitolak();
    lukis();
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
muat();
setInterval(muat, 10 * 60e3);
document.addEventListener("visibilitychange", () => { if (!document.hidden) muat(); });
