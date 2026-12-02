// Statische Leseseiten je Thema und Sitzung, dazu zwei Übersichten und die
// Sitemap. Die App routet über den Hash (#/session/sr_20200120): Für eine
// Suchmaschine, eine Linkvorschau oder einen Abruf ohne JavaScript ist sie eine
// leere Hülle mit einem einzigen Titel. Diese Seiten geben jedem Thema und
// jeder Sitzung eine eigene Adresse mit Text und verweisen für alles Weitere in
// die App.
//
// Sie entstehen im Deploy und sind nicht eingecheckt (.gitignore). Lokal:
//
//   node scripts/seiten.mjs
//
// Wie einzelne Ratsmitglieder gestimmt haben oder wer fehlte, steht hier nicht,
// und eine Zusammenfassung von uns mit Namen bleibt in der App. Beschlusstexte
// stehen im Wortlaut, auch mit Namen. Warum, steht in PLATTFORM.md.

import { readFileSync, writeFileSync, mkdirSync, rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as d from "../js/daten.js";
import { Council } from "../js/core.js";
import { formatDate, formatDuration, kategorieTon } from "../js/hilfen.js";
import { html, maskieren } from "../js/html.js";

const WURZEL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const BASIS = "https://moosburg.eu/stadtrat/";

// daten.js holt die JSON-Dateien per fetch relativ zur Seite. Hier kommen
// dieselben Dateien von der Platte, damit Maps und Ableitungen dieselben sind
// wie in der App; die Tests machen es genauso.
const echtesFetch = globalThis.fetch;
globalThis.fetch = async pfad => ({
  ok: true,
  json: async () => JSON.parse(readFileSync(path.join(WURZEL, pfad), "utf8")),
});
await d.ladeDaten();
globalThis.fetch = echtesFetch;

const INDEX = readFileSync(path.join(WURZEL, "index.html"), "utf8");

// Dieselben Stylesheets wie die App, mit derselben Kennung aus
// scripts/stamp_assets.py.
const STILE = [...INDEX.matchAll(/<link rel="stylesheet" href="(css\/[^"]+)">/g)].map(m => m[1]);
const KENNUNG = (STILE.find(s => s.startsWith("css/style.css")) || "").split("?")[1];
STILE.push("css/seiten.css" + (KENNUNG ? "?" + KENNUNG : ""));

// Die Symbole stehen als Sprite in index.html, eines je Zeile.
const SYMBOLE = new Map(INDEX.split("\n")
  .filter(z => z.startsWith('<symbol id="i-'))
  .map(z => [z.match(/id="i-(\w+)"/)[1], z]));

const NAME = new RegExp("(?<!\\p{L})(?:" + [...new Set(d.members.map(m => m.lastName))]
  .map(n => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")(?!\\p{L})", "u");

// Nicht jeder Beschlusstext ist Wortlaut: Manche sind unsere Kurzfassung und
// sagen, wer fehlte oder nicht mitstimmte. Mit einem Namen bleiben die in der
// App.
const VERHALTEN = /abwesend|enth(?:ä|ie)lt|befangen|beteilig|nicht teil|dagegen|Gegenstimm/i;

// -- Kurznamen --

export function kurzform(text) {
  return text.toLowerCase()
    .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss")
    .normalize("NFKD").replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
}

// Wer zuerst da war, behält den Namen. Themen-IDs wachsen mit der Zeit, ein
// späteres Thema gleichen Titels bekommt deshalb die Ergänzung, nicht das alte.
export function themenNamen(topics) {
  const namen = new Map(), vergeben = new Set();
  [...topics].sort((a, b) => a.id.slice(1) - b.id.slice(1)).forEach(t => {
    let n = kurzform(t.title) || t.id;
    if (vergeben.has(n)) n += "-" + t.id;
    vergeben.add(n);
    namen.set(t.id, n);
  });
  return namen;
}

// Datum und Gremium. Das Schema erlaubt je Gremium eine Sitzung am Tag
// (sr_JJJJMMTT); fiele das einmal, bekäme die zweite ihre id angehängt.
export function sitzungsNamen(sessions) {
  const namen = new Map(), vergeben = new Set();
  [...sessions].sort((a, b) => a.id.localeCompare(b.id)).forEach(s => {
    let n = s.date + "-" + s.type;
    if (vergeben.has(n)) n += "-" + kurzform(s.id);
    vergeben.add(n);
    namen.set(s.id, n);
  });
  return namen;
}

// -- Bausteine --

function kuerzen(text, max = 155) {
  if (text.length <= max) return text;
  const schnitt = text.lastIndexOf(" ", max - 1);
  return text.slice(0, schnitt > 0 ? schnitt : max - 1).replace(/[\s,;:–-]+$/, "") + "…";
}

const icon = name => html`<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;

// Jede Seite bekommt nur die Symbole, die sie zeigt; ein Symbol, das auf ein
// anderes verweist (i-cancel auf i-close), zieht dieses mit.
function sprite(markup) {
  const namen = new Set();
  const nimm = n => {
    if (namen.has(n) || !SYMBOLE.has(n)) return;
    namen.add(n);
    const ziel = SYMBOLE.get(n).match(/<use href="#i-(\w+)"/);
    if (ziel) nimm(ziel[1]);
  };
  for (const m of markup.matchAll(/href="#i-(\w+)"/g)) nimm(m[1]);
  if (!namen.size) return "";
  return '<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">\n'
    + [...namen].map(n => SYMBOLE.get(n)).join("\n") + "\n</svg>\n";
}

// Ein Text von uns (Chronik, Zusammenfassung) mit dem Nachnamen eines
// Ratsmitglieds bleibt in der App. Getroffen werden auch Straßen und Firmen
// gleichen Namens; dann fehlt hier ein Text, der hätte stehen dürfen, nie
// umgekehrt.
function ohneNamen(text, was, ziel) {
  if (!NAME.test(text)) return null;
  return html`<p class="ohne-namen">${was} enthält Namen und steht deshalb nur in der <a href="${ziel}">Stadtratstransparenz</a>.</p>`;
}

// Wie die Status-Pille in views/voten.js; dort steht sie mitten im DOM-Code.
const STATUS = {
  rejected:  { cls: "rejected",  text: "Abgelehnt" },
  deferred:  { cls: "deferred",  text: "Vertagt" },
  withdrawn: { cls: "withdrawn", text: "Zurückgezogen" },
};

function ergebnis(v) {
  const st = STATUS[v.result] || { cls: "approved", text: "Angenommen" };
  // Benannte Abstimmungen führen Listen von Personen; hier zählen nur die Längen.
  const r = v.type === "named"
    ? { yes: v.results.yes.length, no: v.results.no.length, absent: v.results.absent.length }
    : v.results;
  return html`<p class="ergebnis"><span class="vote-result-tag ${st.cls}">${st.text}</span><span><span class="legend-dot yes" aria-hidden="true"></span>${
    r.yes} Ja</span><span><span class="legend-dot no" aria-hidden="true"></span>${
    r.no} Nein</span><span><span class="legend-dot absent" aria-hidden="true"></span>${r.absent} abwesend</span></p>`;
}

function appVerweis(ziel) {
  return html`<div class="app-verweis">
  <a class="app-knopf" href="${ziel}">In der Stadtratstransparenz öffnen</a>
  <p>Privates Projekt, kein Auftritt der Stadt. Verbindlich bleibt die amtliche Niederschrift.</p>
</div>`;
}

// Fehlt die Niederschrift und liegt aus demselben Gremium auch keine spätere
// vor, steht sie nur noch aus. Gibt es eine spätere, ist diese ausgeblieben.
const juengste = {};
for (const s of d.sessions) {
  if (s.niederschrift !== "keine" && !(s.date <= juengste[d.gremium(s).art])) juengste[d.gremium(s).art] = s.date;
}
const stehtAus = s => d.istGehalten(s) && s.niederschrift === "keine" && !(s.date < juengste[d.gremium(s).art]);

const sitzungsName = s => `${d.gremium(s).name}, Sitzung vom ${formatDate(s.date)}`;

function sitzungsListe(liste, ziel, info) {
  return html`<ul class="liste">${liste.map(s => html`
  <li><a href="${ziel(s)}"><span class="liste-datum">${formatDate(s.date)}</span><span class="liste-titel">${
    d.gremium(s).name}</span>${info && html`<span class="liste-info">${info(s)}</span>`}</a></li>`)}
</ul>`;
}

function seite({ pfad, wurzel, titel, beschreibung, bereich, uebersicht, inhalt }) {
  const adresse = BASIS + pfad;
  const tab = (name, text) => html`<a class="kopf-tab${bereich === name ? " active" : ""}" href="${
    wurzel}${name}/"${bereich === name && uebersicht ? html` aria-current="page"` : ""}>${text}</a>`;
  const koerper = String(html`
<header class="kopf">
  <div class="rainbow-stripe" aria-hidden="true">${Array(9).fill(html`<span></span>`)}</div>
  <div class="kopf-zeile">
    <a class="kopf-familie" href="https://moosburg.eu/"><span class="rose" aria-hidden="true"></span>moosburg.eu</a>
    <span class="kopf-trenner" aria-hidden="true"></span>
    <a href="${wurzel}" class="nav-logo"><span class="rose rose--logo" aria-hidden="true"></span><span>Stadtrat Moosburg</span></a>
    <nav class="kopf-nav" aria-label="Übersichten">${tab("thema", "Themen")}${tab("sitzung", "Sitzungen")}</nav>
  </div>
</header>
<main>
${inhalt}
</main>
<footer class="seiten-fuss">
  <a href="https://moosburg.eu/impressum/">Impressum</a> · <a href="https://moosburg.eu/datenschutz/">Datenschutz</a> · <a href="https://github.com/bagruber/council">Quellcode</a>
</footer>
`);
  return String(html`<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${titel}</title>
  <meta name="description" content="${beschreibung}">
  <link rel="canonical" href="${adresse}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="de_DE">
  <meta property="og:site_name" content="Stadtratstransparenz · moosburg.eu">
  <meta property="og:title" content="${titel}">
  <meta property="og:description" content="${beschreibung}">
  <meta property="og:url" content="${adresse}">
${STILE.map(href => html`  <link rel="stylesheet" href="${wurzel}${href}">
`)}</head>
<body class="seite"${uebersicht ? html` data-uebersicht` : ""}>
`) + sprite(koerper) + koerper + `<script src="/assets/zaehler.js" defer></script>
</body>
</html>
`;
}

// -- Sitzung --

function sitzungsSeite(s, themen, sitzungen) {
  const g = d.gremium(s);
  const titel = `${g.name} Moosburg, Sitzung vom ${formatDate(s.date)}`;
  const app = "../../#/session/" + s.id;
  const agenda = s.agenda || [];
  const jahr = s.date.slice(0, 4);

  const dauer = d.dauerMin(s);
  const zeit = [s.start && s.start + (s.end ? "–" + s.end : "") + " Uhr",
    dauer && formatDuration(dauer), s.location].filter(Boolean).join(" · ");

  let quelle = null;
  if (s.niederschrift === "vollständig") {
    quelle = html`<a class="session-pdf" href="../../${d.protocolUrl(s)}">${icon("description")} Niederschrift (PDF)</a>`;
  } else if (d.isWebauszug(s) && (s.source || {}).url) {
    quelle = html`<a class="session-pdf" href="${s.source.url}" rel="noopener">${icon("language")} Beschlussauszug der Stadt Moosburg</a>`;
  }

  // Die Hinweise im Wortlaut von views/sitzungen.js. Nur der für kommende
  // Sitzungen ist umgestellt: „hat noch nicht stattgefunden“ stünde nach dem
  // Termin weiter da, bis der nächste Deploy die Seite neu schreibt.
  let hinweis = null;
  if (!d.istGehalten(s)) {
    hinweis = html`<strong>Noch keine Niederschrift.</strong> ${s.agenda
      ? "Hier steht die Tagesordnung, wie die Stadt sie veröffentlicht hat. Beschlüsse,"
      : "Die Tagesordnung veröffentlicht die Stadt wenige Tage vorher. Beschlüsse,"} Abstimmungen und die Niederschrift kommen nach der Sitzung dazu.`;
  } else if (stehtAus(s) && !s.veroeffentlicht) {
    hinweis = html`<strong>Die Niederschrift ist noch nicht eingearbeitet.</strong> Beschlüsse und Abstimmungen fehlen hier noch.`;
  } else if (s.niederschrift === "keine") {
    hinweis = s.veroeffentlicht
      ? html`<strong>Noch nicht eingearbeitet.</strong> Die Stadt hat die <a href="../../${d.protocolUrl(s)}">Niederschrift</a> am ${
        formatDate(s.veroeffentlicht)} veröffentlicht. Beschlüsse und Abstimmungen fehlen hier noch.`
      : html`<strong>Nichts veröffentlicht.</strong> Dass diese Sitzung stattgefunden hat, steht im Sitzungsregister der Stadt. Weder Niederschrift noch Beschlussauszug liegen vor — was beschlossen wurde, ist deshalb nicht nachvollziehbar.`;
  } else if (d.isWebauszug(s)) {
    hinweis = html`<strong>Keine Niederschrift veröffentlicht.</strong> Beschlüsse und Ergebnisse dieser Sitzung stammen aus dem Beschlussauszug auf der Website der Stadt.`;
  }

  // Ein Beschluss heißt oft wie sein Punkt, nur gekürzt; dann bleibt sein
  // Titel weg.
  const punkte = agenda.map(p => {
    const thema = p.topicId && d.topicMap[p.topicId];
    return html`
  <article class="agenda-item">
    <div class="ai-number">TOP ${p.number}</div>
    <h3>${p.title}</h3>${thema && html`
    <a class="ai-thema" href="../../thema/${themen.get(thema.id)}/">Thema: ${thema.title}</a>`}${
    (p.voteIds || []).map(id => d.voteMap[id]).filter(Boolean).map(v => html`
    <div class="beschluss">${!p.title.startsWith(v.title.replace(/…$/, "")) && html`
      <h4>${v.title}</h4>`}
      ${VERHALTEN.test(v.text) && ohneNamen(v.text, "Der Beschlusstext", app) || html`<p class="vote-text">${v.text}</p>`}
      ${ergebnis(v)}
    </div>`)}
  </article>`;
  });

  // Ohne Tagesordnung sagt der Hinweis alles; mit ihr zuerst die inhaltlichen
  // Punkte. Punkte mit Namen bleiben aus der Beschreibung, die steht in jeder
  // Trefferliste.
  const ohne = agenda.filter(p => !NAME.test(p.title));
  const inhaltlich = ohne.filter(p => p.type !== "formal");
  const beschreibung = (inhaltlich.length ? inhaltlich : ohne).length
    ? "Tagesordnung: " + (inhaltlich.length ? inhaltlich : ohne).map(p => p.title).join("; ")
    : titel + ". " + (stehtAus(s) ? "Die Niederschrift ist noch nicht eingearbeitet."
      : d.istGehalten(s) ? "Weder Niederschrift noch Beschlussauszug liegen vor."
      : "Die Tagesordnung veröffentlicht die Stadt wenige Tage vorher.");

  return seite({
    pfad: "sitzung/" + sitzungen.get(s.id) + "/",
    wurzel: "../../",
    titel,
    beschreibung: kuerzen(beschreibung),
    bereich: "sitzung",
    inhalt: html`<div class="session-header band" data-gremium="${g.art}">
  <nav class="crumbs" aria-label="Pfad"><a href="../">Sitzungen</a><span aria-hidden="true">›</span><a href="../#${jahr}">${jahr}</a></nav>
  <h1>${titel}</h1>${zeit && html`
  <p class="session-time">${icon("schedule")}${zeit}</p>`}${quelle && html`
  ${quelle}`}
</div>${hinweis && html`
<div class="source-note">${icon("info")}<div>${hinweis}</div></div>`}${agenda.length > 0 && html`
<div class="agenda-list">
  <h2 class="section-label">Tagesordnung</h2>${punkte}
</div>`}
${appVerweis(app)}`,
  });
}

// -- Thema --

// Wie DOSSIER_TYPE und der Klecks in views/themen.js; das Modul greift beim
// Laden aufs DOM zu.
const DOSSIER = {
  vorhaben:    ["Vorhaben", "flag"],
  konflikt:    ["Streitfall", "swap_horiz"],
  einrichtung: ["Einrichtung", "account_balance"],
  regelwerk:   ["Regelwerk", "description"],
  gebiet:      ["Gebiet", "architecture"],
  zyklus:      ["Wiederkehrend", "schedule"],
};
const KLECKS = "M25 3.5c8.6.3 17.8 5.2 19.2 14.6 1.5 9.8-4 21.5-14.4 24.9C19.7 46.3 6.6 41.5 4.3 30.7 2 19.6 12.2 3 25 3.5z";
const TL_ICON = { proposal: "description", committee: "groups", milestone: "flag" };

function katZeile(tid) {
  const tag = d.tagMap[tid];
  if (!tag) return null;
  return html`<span class="cat-line" style="--cat-color:${kategorieTon(tag.color || "#888888").text}">${
    tag.icon && icon(tag.icon)}<span>${tag.name}</span></span>`;
}

function klecks(tid) {
  const tag = d.tagMap[tid];
  if (!tag || !tag.icon) return null;
  const ton = kategorieTon(tag.color || "#888888");
  return html`<span class="klecks" style="--klecks-flaeche:${ton.flaeche};--klecks-ton:${
    ton.text}" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="${KLECKS}"/></svg>${icon(tag.icon)}</span>`;
}

function themaSeite(t, themen, sitzungen) {
  const app = "../../#/topic/" + t.id;
  const typ = DOSSIER[t.type];
  const jahre = t.history.map(h => h.date).sort();
  const von = jahre.length && jahre[0].slice(0, 4);
  const bis = jahre.length && jahre[jahre.length - 1].slice(0, 4);
  const stand = !jahre.length ? null
    : t.status === "abgeschlossen" ? html`<span class="dossier-status done">abgeschlossen ${bis}</span>`
    : t.status === "laufend" ? html`<span class="dossier-status open">läuft seit ${von}</span>`
    : html`<span class="dossier-status">${von === bis ? von : von + "–" + bis}</span>`;
  const abstimmungen = new Set([
    ...d.votes.filter(v => (v.topicIds || []).includes(t.id)).map(v => v.id),
    ...t.history.map(h => h.voteId).filter(Boolean),
  ]).size;

  const eintraege = t.history.map(h => {
    const v = h.voteId && d.voteMap[h.voteId];
    const s = h.sessionId && d.sessionMap[h.sessionId];
    const weggabelung = h.key === true || h.type === "milestone"
      || (v && (v.result === "rejected" || !Council.isUnanimous(v)));
    const [punkt, zeichen] = h.type === "vote"
      ? (v && v.result === "rejected" ? ["vote-rejected", "cancel"] : ["vote-approved", "check_circle"])
      : [h.type, TL_ICON[h.type]];
    return html`
  <div class="tl-entry${weggabelung ? " tl-key" : ""}">
    <div class="tl-dot ${punkt}">${zeichen && icon(zeichen)}</div>
    <div class="tl-date">${formatDate(h.date)}</div>
    <h3>${h.title}</h3>
    ${ohneNamen(h.text, "Der Eintrag", app) || html`<p>${h.text}</p>`}${v && html`
    ${ergebnis(v)}`}${s && html`
    <a class="tl-session-link" href="../../sitzung/${sitzungen.get(s.id)}/">${icon("open_in_new")} ${sitzungsName(s)}</a>`}
  </div>`;
  });

  const zugehoerig = [...new Set([
    ...t.history.map(h => h.sessionId),
    ...d.votes.filter(v => (v.topicIds || []).includes(t.id)).map(v => v.sessionId),
    ...d.sessions.filter(s => (s.agenda || []).some(p => p.topicId === t.id)).map(s => s.id),
  ])].map(id => d.sessionMap[id]).filter(Boolean).sort((a, b) => b.date.localeCompare(a.date));

  const beschreibung = NAME.test(t.summary)
    ? `${t.title}: ${typ ? typ[0] + ", " : ""}Chronik mit ${t.history.length} Einträgen${von ? ` von ${von} bis ${bis}` : ""}.`
    : t.summary;

  return seite({
    pfad: "thema/" + themen.get(t.id) + "/",
    wurzel: "../../",
    titel: t.title + " – Stadtrat Moosburg",
    beschreibung: kuerzen(beschreibung),
    bereich: "thema",
    inhalt: html`<nav class="crumbs" aria-label="Pfad"><a href="../">Themen</a></nav>
<div class="topic-header">
  <div class="dossier-meta">${typ && html`<span class="dossier-type">${icon(typ[1])}${typ[0]}</span>`}${stand}${
    abstimmungen > 0 && html`<span class="dossier-count">${abstimmungen} Abstimmung${abstimmungen === 1 ? "" : "en"}</span>`}</div>
  <div class="topic-title">${klecks((t.tags || [])[0])}<h1>${t.title}</h1></div>
  ${ohneNamen(t.summary, "Die Zusammenfassung", app) || html`<div class="topic-summary">${t.summary}</div>`}
  <div class="topic-tags">${(t.tags || []).map(katZeile)}</div>
</div>
<h2 class="section-label">Chronik</h2>
<div class="timeline">${eintraege}
</div>${zugehoerig.length > 0 && html`
<section class="abschnitt">
  <h2 class="section-label">Sitzungen zu diesem Thema</h2>
  ${sitzungsListe(zugehoerig, s => "../../sitzung/" + sitzungen.get(s.id) + "/")}
</section>`}
${appVerweis(app)}`,
  });
}

// -- Übersichten --

function themenUebersicht(themen) {
  const felder = d.tags
    .map(tag => ({ tag, liste: d.topics.filter(t => t.field === tag.id)
      .sort((a, b) => a.title.localeCompare(b.title, "de")) }))
    .filter(f => f.liste.length);
  const meta = `${d.topics.length} Themen, nach Themenfeld geordnet, jedes mit seiner Chronik.`;
  return seite({
    pfad: "thema/",
    wurzel: "../",
    titel: "Themen im Stadtrat Moosburg",
    beschreibung: meta,
    bereich: "thema",
    uebersicht: true,
    inhalt: html`<header class="seitenkopf">
  <h1 class="seitentitel hat-script"><span class="script" aria-hidden="true">nachvollziehbar</span><span class="titel-text">Themen im Stadtrat Moosburg</span></h1>
  <p class="seitenkopf-meta">${meta}</p>
</header>${felder.map(f => html`
<section class="abschnitt">
  <h2 class="section-label">${f.tag.name}</h2>
  <div class="topic-list">${f.liste.map(t => html`
    <a class="topic-card" href="${themen.get(t.id)}/">
      <div class="topic-categories">${(t.tags || []).map(katZeile)}</div>
      <h3>${t.title}</h3>${!NAME.test(t.summary) && html`
      <div class="topic-summary">${t.summary}</div>`}
    </a>`)}
  </div>
</section>`)}
${appVerweis("../")}`,
  });
}

function sitzungsUebersicht(sitzungen) {
  const jahre = [...new Set(d.sessionsSorted.map(s => s.date.slice(0, 4)))];
  const gremien = d.SITZUNGSARTEN.map(a => d.gremium({ type: a.type }).name);
  const meta = `${d.sessions.length} Sitzungen von ${gremien.slice(0, -1).join(", ")} und ${
    gremien[gremien.length - 1]} seit ${jahre[jahre.length - 1]}.`;
  const stufe = s => d.NIEDERSCHRIFT.find(n => n.stufe === s.niederschrift);
  const info = s => {
    if (!d.istGehalten(s)) return "angesetzt";
    const punkte = (s.agenda || []).length, voten = d.votenVon(s).length;
    const teile = [];
    if (s.niederschrift !== "vollständig") teile.push(stehtAus(s) ? "noch nicht eingearbeitet" : stufe(s).label);
    if (punkte) teile.push(`${punkte} Punkt${punkte === 1 ? "" : "e"}`);
    if (voten) teile.push(`${voten} Abstimmung${voten === 1 ? "" : "en"}`);
    return teile.join(", ");
  };
  return seite({
    pfad: "sitzung/",
    wurzel: "../",
    titel: "Sitzungen im Stadtrat Moosburg",
    beschreibung: meta,
    bereich: "sitzung",
    uebersicht: true,
    inhalt: html`<header class="seitenkopf">
  <h1 class="seitentitel hat-script"><span class="script" aria-hidden="true">öffentlich</span><span class="titel-text">Sitzungen im Stadtrat Moosburg</span></h1>
  <p class="seitenkopf-meta">${meta}</p>
</header>${jahre.map(j => html`
<section class="abschnitt" id="${j}">
  <h2 class="section-label">${j}</h2>
  ${sitzungsListe(d.sessionsSorted.filter(s => s.date.startsWith(j)), s => sitzungen.get(s.id) + "/", info)}
</section>`)}
${appVerweis("../")}`,
  });
}

// -- Alles zusammen --

// Pfad relativ zur Repo-Wurzel → Inhalt. Schreibt nichts.
export function seiten() {
  const themen = themenNamen(d.topics);
  const sitzungen = sitzungsNamen(d.sessions);
  const aus = new Map();
  aus.set("thema/index.html", themenUebersicht(themen));
  aus.set("sitzung/index.html", sitzungsUebersicht(sitzungen));
  d.topics.forEach(t => aus.set(`thema/${themen.get(t.id)}/index.html`, themaSeite(t, themen, sitzungen)));
  d.sessionsSorted.forEach(s => aus.set(`sitzung/${sitzungen.get(s.id)}/index.html`, sitzungsSeite(s, themen, sitzungen)));

  // Ohne <lastmod>: ein Datum je Seite gäben die Daten nicht verlässlich her,
  // und ein geratenes schadet mehr als ein fehlendes.
  const adressen = [BASIS, ...[...aus.keys()].map(p => BASIS + p.replace(/index\.html$/, ""))];
  aus.set("sitemap.xml",
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + adressen.map(a => `  <url><loc>${maskieren(a)}</loc></url>\n`).join("")
    + "</urlset>\n");
  return aus;
}

function schreiben() {
  const aus = seiten();
  // Vorher leeren: ein umbenanntes Thema soll nicht unter dem alten Namen
  // weiter ausgeliefert werden.
  rmSync(path.join(WURZEL, "thema"), { recursive: true, force: true });
  rmSync(path.join(WURZEL, "sitzung"), { recursive: true, force: true });
  let bytes = 0;
  for (const [pfad, inhalt] of aus) {
    const ziel = path.join(WURZEL, pfad);
    mkdirSync(path.dirname(ziel), { recursive: true });
    writeFileSync(ziel, inhalt);
    bytes += Buffer.byteLength(inhalt);
  }
  const zahl = praefix => [...aus.keys()].filter(p => p.startsWith(praefix) && p !== praefix + "index.html").length;
  console.log(`${zahl("thema/")} Themen, ${zahl("sitzung/")} Sitzungen, 2 Übersichten, sitemap.xml mit ${
    aus.get("sitemap.xml").split("<loc>").length - 1} Adressen; zusammen ${Math.round(bytes / 1024)} KB`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) schreiben();
