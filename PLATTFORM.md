# Plattform-Kontext

Wo diese App läuft und was beim Ändern zu beachten ist. Der übergreifende
Kontext steht im Repo `bagruber/moosburg-eu` in `BRIEFING.md`.

*Stand: August 2026*

---

## Diese App läuft zweifach

| | Adresse | Quelle |
|---|---|---|
| GitHub Pages | `bagruber.github.io/council/` | Branch `main`, roh ausgeliefert |
| moosburg.eu | `moosburg.eu/stadtrat/` | Branch `main` über `.github/workflows/moosburg-eu.yml` |

**Beide kommen aus `main`.** Ein Commit dorthin erreicht beide Varianten, es
braucht keine Doppelpflege. Der frühere Arbeitsbranch `parliament-v2` ist im
August 2026 nach `main` gemergt und gelöscht worden.

## Was nicht mit auf den Server geht

Der Workflow schließt aus:

| Ausschluss | Warum |
|---|---|
| Werkzeug-Ordner mit führendem Punkt | Konkrete Einträge siehe `moosburg-eu.yml`. `**/.git*` deckt `.github` und `.gitignore` ab, **nicht** beliebige Punkt-Ordner: Deren `.md`-Dateien fielen zwar unter `**/*.md`, die leeren Verzeichnisse landeten trotzdem auf dem Server. Wer einen neuen anlegt, trägt ihn nach. |
| `docs/**`, `scripts/**`, `**/*.md` | Gehört nicht zur ausgelieferten Seite. |
| `quellen/**` | Rohquellen und Arbeitsnotizen. Steht ohnehin in der `.gitignore`, der Ausschluss gilt dem lokalen Arbeitsstand. |

Die 167 MB PNG-Vorlagen unter `img/members/originals/` standen hier früher als
Ausschluss. Seit Oktober 2026 sind sie in der `.gitignore` — der Checkout des
Workflows kennt sie gar nicht mehr, der Ausschluss wäre wirkungslos.

Der erste Deploy überträgt rund 32 MB und dauert etwa zwei Minuten, danach
läuft er inkrementell.

**Ein Ausschluss vom Deploy reicht nicht.** GitHub Pages liefert `main` roh
aus — ohne Workflow, ohne Ausschlussliste. Was nicht öffentlich sein soll,
muss deshalb aus dem Repo und nicht bloß aus dem Deploy. Dafür gibt es
`quellen/`: in der `.gitignore`, lokal vollständig. Die Historie bleibt davon
unberührt; einmal eingecheckt, bleibt eine Datei über alte Commits abrufbar.

## Wenn ein Ordner aus dem Bestand fällt

Die FTP-Deploy-Action löscht serverseitig nach, was lokal verschwunden ist.
Zu löschende Ordner adressiert sie absolut (`/stadtrat/…`), während der
FTP-Login schon in `stadtrat/` wurzelt — der Server antwortet mit `550 No such
file or directory`. Bis v4.3.5 brach der Lauf daran ab, ohne seinen Sync-Stand
zu speichern, und jeder weitere Deploy scheiterte an derselben Stelle. Am
06.10.2026 so geschehen mit `data/vote_tracking/` und `data/knowledge/`.

Seit **v4.4.0** ist der 550 eine Warnung: der Ordner bleibt leer auf dem Server
stehen, der Lauf läuft durch. Leere Ordner sind harmlos, solange die
Verzeichnisauflistung aus ist. Wer sie trotzdem weghaben will, löscht sie
einmalig per FTP von Hand.

## Pfade müssen relativ bleiben

Die App liegt auf moosburg.eu in einem Unterordner. Alle Verweise sind relativ
(`fetch("data/topics.json")`, `src="js/app.js"`) — deshalb funktioniert sie
dort ohne jede Anpassung. Ein führender Slash würde das brechen.

## Statische Seiten für Suchmaschinen

Die App routet über den Hash. Für Google, die Vorschau eines geteilten Links
oder einen Abruf ohne JavaScript gibt es deshalb genau eine Adresse, einen
Titel und eine leere Hülle. `scripts/seiten.mjs` erzeugt im Deploy zusätzlich
je Thema und Sitzung eine Leseseite:

| Adresse | Inhalt |
|---|---|
| `sitzung/2020-01-20-stadtrat/` | Stand der Niederschrift, Tagesordnung, Beschlusstexte, Ergebnisse als Zahlen |
| `thema/hallenbad/` | Zusammenfassung, Stand, Chronik, Schlagworte, zugehörige Sitzungen |
| `thema/`, `sitzung/` | Übersichten, verlinkt aus dem Fuß der App |
| `sitemap.xml` | die App, beide Übersichten und jede Seite, ohne `<lastmod>` |

- **Nicht eingecheckt.** Die Ordner stehen in der `.gitignore`, der Workflow
  erzeugt sie vor dem Upload, und die Ausschlussliste lässt sie durch. GitHub
  Pages hat sie deshalb nicht; die beiden Links im Fuß der App zeigen absolut
  auf moosburg.eu. Lokal: `node scripts/seiten.mjs`, dann
  `python -m http.server` und `/sitzung/` öffnen.
- **Kein eigenes JavaScript**, nur die Zählung. Dieselben Stylesheets wie die
  App mit derselben Kennung, dazu `css/seiten.css`.
- **Adressen.** Sitzungen heißen nach Datum und Gremium, Themen nach ihrem
  Titel. Ein neues Thema ändert keinen vorhandenen Namen, bei gleichem Titel
  bekommt das spätere seine ID angehängt. Wird ein Thema umbenannt, ändert
  sich aber seine Adresse, und die alte fällt weg; was dann mit dem Ordner auf
  dem Server passiert, steht unter „Wenn ein Ordner aus dem Bestand fällt“.
- **Kein Stimmverhalten.** Die Seiten sagen nicht, wie einzelne
  Ratsmitglieder gestimmt haben oder wer fehlte; Ergebnisse stehen nur als
  Zahlen. Ein Text von uns (Eintrag der Chronik, Zusammenfassung), der den
  Nachnamen eines Mitglieds enthält, bleibt in der App; an seiner Stelle
  steht ein Verweis dorthin. Der Grund: Eine Fundstelle bei Google zu „wie
  hat Frau X abgestimmt“ wiegt für die Betroffenen schwerer als ein Profil in
  der App, und Herkunft und Widerspruchsweg der Einzelstimmen sind noch offen.
  Beschlusstexte stehen dagegen im Wortlaut, auch mit Namen („bestimmt Herrn X
  zum Referenten“): Das ist amtlicher, öffentlicher Text und kein
  Stimmverhalten (entschieden 02.12.2026). Ausgenommen sind die wenigen
  Beschlusstexte, die unsere Kurzfassung sind und sagen, wer fehlte oder nicht
  mitstimmte; sie bleiben in der App. Titel dürfen ebenfalls Namen
  tragen, ein Antrag heißt nach dem, der ihn stellt.
  `tests/seiten.test.mjs` prüft das bei jedem Deploy.
- **Niederschrift steht aus oder blieb aus.** Fehlt sie, entscheidet die
  Reihenfolge: Liegt aus demselben Gremium eine spätere vor, heißt es wie in
  der App „Nichts veröffentlicht“. Sonst steht „Die Niederschrift ist noch
  nicht eingearbeitet.“: Bei den jüngsten Sitzungen eines Gremiums lässt sich
  noch nicht sagen, dass nichts veröffentlicht wird.
- **Sitemap.** Gefunden wird sie über den Sitemap-Index des Portals
  (`moosburg-eu`, `public/sitemap.xml`). Dort muss die Zeile für
  `https://moosburg.eu/stadtrat/sitemap.xml` stehen; Stand 30.11.2026 fehlt sie
  noch.

## Was die serverweite `.htaccess` vorgibt

Auf moosburg.eu wirkt eine `.htaccess` aus dem Repo `moosburg-eu` auf alle
Unterordner mit. Relevant hier:

- **JS und CSS werden nicht gecacht** — die Pfade sind fest und ohne Hash.
  Nach einem Deploy kann trotzdem ein harter Reload nötig sein, weil Browser
  auch ohne Anweisung heuristisch cachen.
- **Verzeichnisauflistung ist aus**, `/stadtrat/data/` ist also nicht browsebar.
- **Punkt-Pfade liefern 403.**

Auf GitHub Pages gilt davon nichts — dort greift keine `.htaccess`.

## Datenmodell: Herkunft der Stimmen

Jede Abstimmung trägt optional ein `source`-Objekt. Die Stufe entscheidet, was
`renderVoteSource` anzeigt:

```json
"source": { "tier": "tracked", "by": "gruber", "byName": "Vorname Nachname" }
```

| `tier` | Bedeutung |
|---|---|
| `protocol-explicit` | Die Niederschrift nennt jeden Namen. |
| `protocol-implicit` | Einstimmig, aus der Anwesenheit erschlossen. |
| `tracked` | Von einer benannten Person im Saal erfasst. |
| `press` | Aus einem Zeitungsartikel rekonstruiert. |

`by` ist eine Mitglieds-ID aus `data/members.json` und verlinkt aufs Profil.
`byName` fängt alle ab, die **kein Mandat** haben — Presseleute etwa. Ohne
diesen Fallback stünde die Stufe „mitgeschrieben" da, ohne zu sagen von wem,
und das ist der halbe Wert der Angabe.

### Woher `tracked`-Daten kommen

Das Sitzungstool (`bagruber/council-voting-tool`) kann den öffentlichen Teil
einer Sitzung nach `moosburg.eu/api/sessions` übermitteln. Das ist ein
**Posteingang**, kein Live-Feed: Der Weg von dort in `data/votes.json` ist
Handarbeit, weil erst dabei die Zuordnung zu Dossiers, Anträgen und Presse
entsteht — genau das, was diese App ausmacht.

Abholen und übertragen ist im README von `moosburg-eu` beschrieben. Das Feld
`erfasstVon` des abgeholten Datensatzes liefert `by` und `byName`.

## Gestaltung

Die Farbwerte kommen aus dem Kanon in
[bagruber/moosburg-design](https://github.com/bagruber/moosburg-design). Weil
diese App ohne Build-Step läuft und die Domain-CSP `style-src 'self'` setzt,
liegen sie als erzeugte Kopie in `css/tokens.css`; `node scripts/hole-tokens.mjs`
holt sie, danach `python scripts/stamp_assets.py`. In `css/style.css` stehen nur
noch die Rollen, die diese App daraus bildet (`--primary`, `--accent` und so
weiter), plus die Farben, die es im Kanon nicht gibt: die Abstimmungs-Semantik
und das ausgewaschene Gold.

Bis September 2026 lag daneben eine `DESIGN.md` mit einer abgeschriebenen
Farbtabelle. Ihre Werte stammten aus der Zeit vor dem Kanon und stimmten nicht
mehr; wer sie las, bekam ein anderes Rot als die App zeigt. Sie ist deshalb
weg.

### Verbotenes Muster: der einseitige Kantenakzent

Ein dekorativer Farbbalken entlang **einer** Kante einer Karte oder Box ist in
allen Moosburg-Projekten unerwünscht — er ist die Standardausgabe gängiger
Vorlagen und dekoriert eine Unterscheidung, die die Hierarchie ohnehin trägt.

Stattdessen typografisch unterscheiden oder über die ganze Fläche (eigener
Grundton samt Rahmen).

**Keine Verstöße:** Der Aktiv-Unterstrich der Tab-Navigation ist eine
Zustandsanzeige, die Zeitstrahl-Schiene in `Geschichte` ist Struktur, der
Zitat-Einzug von `.vote-text` ist klassische Typografie mit neutraler
Haarlinie. Diese drei bleiben.

### Ein Aufklapp-Muster im Haus

Für zusammenklappbare Abschnitte gibt es genau eine Sprache: `<details>` mit
`+`/`–` als Marker rechts, ohne den nativen Dreiecks-Marker. Verwendet von
`.voting-stats` und `.home-meta`. Neue Aufklapper übernehmen sie, statt eine
zweite einzuführen.

### Rangfolge auf der Startseite

Die Zahlen zum Bestand (Statistik, Datenlage, Presse) stehen **über** der
Themenliste, aber zugeklappt. Sie ordnen ein, was folgt — dafür müssen sie
davor stehen. Aufgeklappt würden sie die Themen unter die Falz drücken, und
die sind der eigentliche Einstieg.

## Zählung

Eingebunden: `<script src="/assets/zaehler.js" defer></script>` am Ende von
`index.html`, dazu der Routenwechsel am Ende von `route()` in
`js/routing.js`, weil diese App über den Hash routet und sonst nur der
Einstieg in der Auswertung stünde. Die statischen Seiten binden dieselbe Datei
ein; sie haben eigene Adressen und brauchen nichts weiter.

Warum die Zählung ohne Einwilligungsbanner auskommt, warum deshalb hier
niemals eine Sitzungs-ID in `sessionStorage` oder `localStorage` nachgerüstet
werden darf und warum der Aufruf auf GitHub Pages absichtlich ins Leere läuft,
steht in `bagruber/moosburg-eu`, `README.md`, Abschnitt „Zählen".
