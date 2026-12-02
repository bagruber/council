// Prüft scripts/seiten.mjs am echten Bestand: Kurznamen, Maskierung, Verweise
// und dass Namen einzelner Ratsmitglieder nur in Titeln und Beschlusstexten
// stehen.

import { test, before } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { maskieren } from "../js/html.js";

let g, d, seiten;
const WURZEL = new URL("../", import.meta.url);

before(async () => {
  g = await import("../scripts/seiten.mjs");
  d = await import("../js/daten.js");
  seiten = g.seiten();
});

test("Kurznamen sind eindeutig und bestehen nur aus a-z, 0-9 und Bindestrich", () => {
  for (const namen of [g.themenNamen(d.topics), g.sitzungsNamen(d.sessions)]) {
    const werte = [...namen.values()];
    assert.equal(new Set(werte).size, werte.length);
    for (const n of werte) assert.match(n, /^[a-z0-9]+(-[a-z0-9]+)*$/);
  }
});

test("Sitzungen heißen nach Datum und Gremium, Themen nach ihrem Titel", () => {
  assert.equal(g.sitzungsNamen(d.sessions).get("sr_20200120"), "2020-01-20-stadtrat");
  assert.equal(g.kurzform("Bürgerbegehren „Lebenswertes Moosburg“"), "buergerbegehren-lebenswertes-moosburg");
  assert.equal(g.kurzform("Sanierungsgebiet Innenstadt–Bahnhof"), "sanierungsgebiet-innenstadt-bahnhof");
  assert.equal(g.kurzform("Straße & Café"), "strasse-cafe");
});

test("Ein neues Thema gleichen Titels ändert keinen vorhandenen Kurznamen", () => {
  const vorher = g.themenNamen(d.topics);
  const neu = { id: "t999", title: d.topicMap.t16.title };
  const nachher = g.themenNamen([neu, ...d.topics]);
  for (const t of d.topics) assert.equal(nachher.get(t.id), vorher.get(t.id));
  assert.equal(nachher.get("t999"), vorher.get("t16") + "-t999");
});

test("Zwei Sitzungen desselben Gremiums am selben Tag bekommen verschiedene Namen", () => {
  const a = { id: "sr_20300101", date: "2030-01-01", type: "stadtrat" };
  const b = { id: "sr_20300101b", date: "2030-01-01", type: "stadtrat" };
  const namen = g.sitzungsNamen([b, a]);
  assert.equal(namen.get("sr_20300101"), "2030-01-01-stadtrat");
  assert.notEqual(namen.get("sr_20300101b"), namen.get("sr_20300101"));
  assert.match(namen.get("sr_20300101b"), /^[a-z0-9-]+$/);
});

test("Titel aus den Daten werden maskiert", () => {
  const t = d.topicMap.t1;
  const alt = t.title;
  t.title = 'Plan "A" & <b>B</b>';
  try {
    const seite = g.seiten().get(`thema/${g.themenNamen(d.topics).get("t1")}/index.html`);
    assert.ok(seite.includes("<title>Plan &quot;A&quot; &amp; &lt;b&gt;B&lt;/b&gt;"));
    assert.ok(seite.includes("<h1>Plan &quot;A&quot; &amp; &lt;b&gt;B&lt;/b&gt;</h1>"));
    assert.ok(!seite.includes("<b>B</b>"));
  } finally {
    t.title = alt;
  }
});

// Titel dürfen Namen tragen (ein Antrag heißt nach dem, der ihn stellt),
// Beschlusstexte stehen im Wortlaut. Unsere eigenen Texte nicht: Abgezogen
// wird jeder Titel und jeder Beschlusstext aus den Daten, danach darf kein
// Nachname mehr übrig sein.
test("Außer in Titeln und Beschlusstexten steht kein Nachname eines Ratsmitglieds auf den Seiten", () => {
  const titel = new Set([
    ...d.sessions.flatMap(s => [s.title, ...(s.agenda || []).map(p => p.title)]),
    ...d.votes.flatMap(v => [v.title, v.text]),
    ...d.topics.flatMap(t => [t.title, ...t.history.map(h => h.title)]),
  ].filter(Boolean).map(maskieren));
  const lang = [...titel].sort((a, b) => b.length - a.length);
  const nachnamen = [...new Set(d.members.map(m => m.lastName))];
  const treffer = [];
  for (const [pfad, inhalt] of seiten) {
    let rest = inhalt;
    for (const t of lang) rest = rest.split(t).join("");
    for (const n of nachnamen) {
      const muster = n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      if (new RegExp("(?<!\\p{L})" + muster + "(?!\\p{L})", "u").test(rest)) treffer.push(pfad + ": " + n);
    }
  }
  assert.deepEqual(treffer, []);
});

test("Ein Beschlusstext mit Namen steht im Wortlaut auf der Seite der Sitzung", () => {
  const nachnamen = [...new Set(d.members.map(m => m.lastName))];
  const namen = g.sitzungsNamen(d.sessions);
  let geprueft = 0;
  for (const s of d.sessions) {
    const seite = seiten.get(`sitzung/${namen.get(s.id)}/index.html`);
    for (const v of (s.agenda || []).flatMap(p => p.voteIds || []).map(id => d.voteMap[id])) {
      if (!v || !v.text || !nachnamen.some(n => v.text.includes(n))) continue;
      if (seite.includes(maskieren(v.text))) geprueft++;
    }
  }
  assert.ok(geprueft > 70);
  assert.ok(seiten.get("sitzung/2020-07-06-stadtrat/index.html").includes("bestimmt Herrn Philipp Fincke zum Referenten"));
});

// sr_20221024_07 und sr_20250728_05 sind Kurzfassungen von uns.
test("Ein Beschlusstext, der sagt, wer fehlte oder nicht mitstimmte, bleibt in der App", () => {
  assert.ok(!seiten.get("sitzung/2022-10-24-stadtrat/index.html").includes("kurz abwesend"));
  assert.ok(!seiten.get("sitzung/2025-07-28-stadtrat/index.html").includes("nehmen an der Abstimmung nicht teil"));
  assert.ok(seiten.get("sitzung/2025-07-28-stadtrat/index.html").includes("Der Beschlusstext enthält Namen"));
});

// Fehlt die Niederschrift, entscheidet die Reihenfolge: Liegt aus demselben
// Gremium eine spätere vor, ist diese ausgeblieben, sonst steht sie noch aus.
test("Eine Sitzung ohne Niederschrift gilt nur als ausgeblieben, wenn eine spätere vorliegt", () => {
  const namen = g.sitzungsNamen(d.sessions);
  const uebersicht = seiten.get("sitzung/index.html");
  const ohne = d.sessions.filter(s => d.istGehalten(s) && s.niederschrift === "keine" && !s.veroeffentlicht);
  for (const s of ohne) {
    const spaeter = d.sessions.some(x => (x.type || "stadtrat") === (s.type || "stadtrat")
      && x.date > s.date && x.niederschrift !== "keine");
    const seite = seiten.get(`sitzung/${namen.get(s.id)}/index.html`);
    assert.equal(seite.includes("Die Niederschrift ist noch nicht eingearbeitet."), !spaeter, s.id);
    assert.equal(seite.includes("Nichts veröffentlicht."), spaeter, s.id);
    const zeile = uebersicht.split(`href="${namen.get(s.id)}/"`)[1].split("</li>")[0];
    assert.equal(zeile.includes("noch nicht eingearbeitet"), !spaeter, s.id);
  }
});

test("Benannte Abstimmungen erscheinen als Zahlen, nicht als Liste", () => {
  // sr_20200120_02 führt 24 Personen unter Ja, darunter linz_karin.
  const seite = seiten.get("sitzung/2020-01-20-stadtrat/index.html");
  assert.match(seite, /24 Ja/);
  assert.ok(!seite.includes("linz_karin"));
});

test("Jeder Verweis zeigt auf eine erzeugte Seite, eine Datei oder eine Route der App", () => {
  const routing = readFileSync(new URL("js/routing.js", WURZEL), "utf8");
  const fehler = [];
  for (const [pfad, inhalt] of seiten) {
    if (!pfad.endsWith(".html")) continue;
    for (const [, href] of inhalt.matchAll(/(?:href|src)="([^"]+)"/g)) {
      if (/^(https?:|mailto:|#i-)/.test(href) || href === "/assets/zaehler.js") continue;
      const [ort, anker] = href.split("#");
      const ziel = path.posix.normalize(path.posix.join(path.posix.dirname(pfad), ort.split("?")[0]));
      const app = ziel === "." || ziel === "./";
      if (app && anker && anker.startsWith("/")) {
        const [, route, id] = anker.split("/");
        const daten = { session: d.sessionMap, topic: d.topicMap }[route];
        if (!daten || !routing.includes(`"/${route}/"`) || !daten[id]) fehler.push(pfad + " → " + href);
      } else if (app) {
        continue;
      } else if (ziel.endsWith("/") || !path.posix.extname(ziel)) {
        if (!seiten.has(ziel.replace(/\/?$/, "/") + "index.html")) fehler.push(pfad + " → " + href);
        if (anker && !seiten.get(ziel.replace(/\/?$/, "/") + "index.html")?.includes(`id="${anker}"`)) {
          fehler.push(pfad + " → " + href);
        }
      } else if (!existsSync(new URL(ziel, WURZEL))) {
        fehler.push(pfad + " → " + href);
      }
    }
  }
  assert.deepEqual(fehler, []);
});

test("Jede Seite ist von ihrer Übersicht aus verlinkt", () => {
  for (const art of ["thema", "sitzung"]) {
    const uebersicht = seiten.get(art + "/index.html");
    const fehlend = [...seiten.keys()]
      .filter(p => p.startsWith(art + "/") && p !== art + "/index.html")
      .filter(p => !uebersicht.includes(`href="${p.slice(art.length + 1, -"index.html".length)}"`));
    assert.deepEqual(fehlend, []);
  }
});

test("Die Sitemap nennt die App, beide Übersichten und jede Seite", () => {
  const xml = seiten.get("sitemap.xml");
  const adressen = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]);
  assert.equal(adressen.length, 1 + d.topics.length + d.sessions.length + 2);
  assert.equal(new Set(adressen).size, adressen.length);
  assert.ok(adressen.includes("https://moosburg.eu/stadtrat/"));
  assert.ok(adressen.includes("https://moosburg.eu/stadtrat/thema/"));
  assert.ok(adressen.includes("https://moosburg.eu/stadtrat/sitzung/2020-01-20-stadtrat/"));
  assert.ok(!xml.includes("lastmod"));
});
