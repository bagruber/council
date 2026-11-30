"""Arbeitet die Niederschriften vom 05.10.2026 (Bauausschuss) und 19.10.2026 (Stadtrat) ein.

Beide standen nur als leerer Eintrag im Register. Geschrieben wird, was die
Niederschrift hergibt: Tagesordnung, Beschlusstext, Ergebnis, Anwesenheit.
Dossiers und Presse bleiben aussen vor, bis sie geprueft sind.

Bauausschuss: Mader fehlte, den Vorsitz fuehrte Lauterbach. Drei Sitze
vertreten, Hadersdorfer samt Stellvertreterin Kehlringer entschuldigt.
Stanglmaier kam um 19:12, beide Beschluesse zu TOP 3.1 haben 10 Stimmen.

Stadtrat: 23 als anwesend gefuehrt, jeder Beschluss mit 22 Stimmen. Wer
fehlte, sagt die Niederschrift nicht, deshalb keine Ableitung. TOP 5.9 steht
dort mit 22:2, das sind mehr Stimmen als Anwesende.

Einmal laufen lassen:
    python scripts/niederschriften_2026_oktober.py
    python scripts/niederschrift_datum.py
"""
import json, os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')


def load(n):
    return json.load(open(os.path.join(DATA, n), encoding='utf-8'))


def save(n, obj):
    with open(os.path.join(DATA, n), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')


def rat_am(members, datum):
    rat = [m['id'] for m in members
           if any((s.get('from') or '0') <= datum <= (s.get('to') or '9999') for s in m['mandates'])]
    assert len(rat) == 25, (datum, len(rat))
    return rat


def bpu_sitze(bodies, datum):
    bpu = next(b for b in bodies if b['id'] == 'bpu')
    cfg = next(c for c in bpu['seatConfigs']
               if (c.get('from') or '0') <= datum <= (c.get('to') or '9999'))
    sitze = [cfg['chair']] + [x['member'] for x in cfg.get('vicechairs', [])] \
        + [x['member'] for x in cfg['seats']]
    assert len(sitze) == 12, sitze
    return sitze


def ordnen(s, felder):
    reihe = ['id', 'date', 'type', 'niederschrift', 'start', 'end', 'location', 'title',
             'absent', 'partial', 'substitutes', 'notes', 'agenda']
    s.update(felder)
    rest = [k for k in s if k not in reihe]
    return {k: s[k] for k in reihe + rest if k in s}


def einfuegen(votes, sessions, datum, neue):
    datum_von = {x['id']: x['date'] for x in sessions}
    i = next((n for n, v in enumerate(votes) if datum_von.get(v['sessionId'], '') > datum), len(votes))
    votes[i:i] = neue


def bpu_20261005(members, sessions, votes, bodies):
    sid, datum = 'bpu_20261005', '2026-10-05'
    s = next(x for x in sessions if x['id'] == sid)
    assert s['niederschrift'] == 'keine' and 'agenda' not in s

    fehlt = ['mader', 'beibl', 'hadersdorfer', 'linz_karin', 'marschoun']
    vertretung = {'mader': 'lauterbach', 'linz_karin': 'reither', 'marschoun': 'marcus', 'beibl': 'roeck'}
    # Wer den Sitz an diesem Abend hielt: Mitglied, Vertretung oder niemand.
    platz = []
    for m in bpu_sitze(bodies, datum):
        if m not in fehlt:
            platz.append((m, True))
        elif m in vertretung:
            platz.append((vertretung[m], True))
        else:
            platz.append((m, False))
    assert sum(1 for _, da in platz if da) == 11

    neue = []

    def beschluss(top, titel, text, ja, nein, ohne=()):
        vid = f'{sid}_{len(neue) + 1:02d}'
        da = [p for p, besetzt in platz if besetzt and p not in ohne]
        leer = [p for p, besetzt in platz if not besetzt or p in ohne]
        assert ja + nein == len(da), (vid, ja, nein, len(da))
        v = {'id': vid, 'sessionId': sid, 'title': titel, 'text': text}
        if ja == 0 or nein == 0:
            v['type'] = 'named'
            v['results'] = {'yes': da if ja else [], 'no': [] if ja else da, 'absent': leer}
            v['source'] = {'tier': 'protocol-implicit'}
        else:
            v['type'] = 'anonymous'
            if ja < nein:
                v['result'] = 'rejected'
            v['results'] = {'yes': ja, 'no': nein, 'absent': 12 - ja - nein}
            v['source'] = {'tier': 'result-only'}
        neue.append(v)
        je_top.setdefault(top, []).append(vid)

    je_top = {}
    paragraph_36a = ('nach § 36 a Abs. 1 BauGB nicht zu. Das Vorhaben ist mit den Vorstellungen der Stadt '
                     'hinsichtlich der städtebaulichen Entwicklung und Ordnung in diesem Bereich nicht vereinbar.')
    beschluss('3.1', 'Drosselweg 7 – Einvernehmen erteilt',
              'Der Bauausschuss erteilt zum beantragten Bauvorhaben das gemeindliche Einvernehmen.',
              10, 0, ohne=['stanglmaier'])
    beschluss('3.1', 'Drosselweg 7 – Zustimmung nach § 36a BauGB verweigert',
              'Der Bauausschuss stimmt dem beantragten Vorhaben ' + paragraph_36a,
              10, 0, ohne=['stanglmaier'])
    beschluss('3.2', 'Merianstraße 13 – Einvernehmen mit Freiflächenplan abgelehnt',
              'Der Bauausschuss erteilt zum beantragten Vorhaben das gemeindliche Einvernehmen. '
              'Vor Erteilung einer Baugenehmigung ist ein qualifizierter Freiflächenplan gemäß § 7 '
              'der Stadtgrünverordnung der Stadt Moosburg einzureichen.', 5, 6)
    beschluss('3.2', 'Merianstraße 13 – Einvernehmen verweigert',
              'Der Bauausschuss verweigert zum beantragten Vorhaben das gemeindliche Einvernehmen. '
              'Das Vorhaben fügt sich aufgrund der massiven Bebauung und der zu hohen GRZ von 0,81 '
              'nicht in die nähere Umgebung ein.', 11, 0)
    beschluss('3.2', 'Merianstraße 13 – Zustimmung nach § 36a BauGB verweigert',
              'Die Stadt Moosburg stimmt dem beantragten Vorhaben ' + paragraph_36a, 11, 0)
    beschluss('4', 'Sonderlandeplatz „Auf der Kippe“ – keine Einwendungen gegen Verlängerung bis 2029',
              'Die Stadt Moosburg erhebt gegen den Antrag des Fliegerclubs Moosburg zur erneuten '
              'Verlängerung einer befristeten Ausnahmegenehmigung bis 31.10.2029 keine Einwendungen.', 11, 0)
    beschluss('5.1', 'Brücke Geibitzstraße – Sperrung mit Absperrpfosten (Antrag Strobl)',
              'Der Bau- Planungs- und Umweltausschuss beschließt die Sperrung der Brücke in der '
              'Geibitzstraße über den Mühlbach mittels Absperrpfosten.', 10, 1)
    beschluss('5.2', 'Wasserwerkstraße – Aufstufung zur Ortsstraße',
              'Der Bau-, Planungs-, und Umweltausschuss beschließt, den öffentlichen Feld- und Waldweg '
              'Nr. 31 „Wasserwerkstraße“ gemäß Art. 7 Abs. 1 Satz 2 Alternative 1 BayStrWG zur Ortsstraße '
              'aufzustufen und beauftragt die Verwaltung mit dem Vollzug der Aufstufung.', 11, 0)

    agenda = [
        {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
        {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 und § 36 Abs. 1 GeschO/StR', 'type': 'formal'},
        {'number': '3', 'title': 'Baugesuche und Anträge'},
        {'number': '3.1', 'title': 'Aufstockung eines Wohnhauses - Drosselweg 7'},
        {'number': '3.2', 'title': 'Neubau einer Wohnanlage mit 11 Wohnungen und Tiefgarage a.d. Merianstraße 13'},
        {'number': '4', 'title': 'Sonderlandeplatz Moosburg auf der Kippe; Antrag auf Verlängerung der Änderung '
                                 'der Genehmigung vom 06.03.2003 in der Fassung der letzten Änderung vom 24.10.2024.'},
        {'number': '5', 'title': 'Verkehrsangelegenheiten'},
        {'number': '5.1', 'title': 'Antrag von StR Alexander Strobl; Sperrung der Brücke über den Mühlbach in der '
                                   'Geibitzstraße für den PKW-Verkehr'},
        {'number': '5.2', 'title': 'Aufstufung des öffentlichen Feld- und Waldweg Nr. 31 "Wasserwerkstraße" zur Ortsstraße'},
        {'number': '6', 'title': 'Anfragen und Sonstiges', 'type': 'formal'},
    ]
    for a in agenda:
        if a['number'] in je_top:
            a['voteIds'] = je_top[a['number']]

    i = sessions.index(s)
    sessions[i] = ordnen(s, {
        'niederschrift': 'vollständig',
        'title': '3. Sitzung Bau-, Planungs- und Umweltausschuss – Oktober 2026',
        'absent': fehlt,
        'partial': [{'member': 'stanglmaier', 'from': '19:12',
                     'note': 'Beide Beschlüsse zu TOP 3.1 mit 10 Stimmen, also vor seinem Eintreffen.'}],
        'substitutes': [{'member': m, 'substitute': x} for m, x in vertretung.items()],
        'notes': ['Erster Bürgermeister Mader war entschuldigt, den Vorsitz führte Zweiter Bürgermeister Lauterbach.',
                  'Hadersdorfer und seine Stellvertreterin Kehlringer waren entschuldigt.'],
        'agenda': agenda,
    })
    einfuegen(votes, sessions, datum, neue)
    return len(neue)


def sr_20261019(members, sessions, votes):
    sid, datum = 'sr_20261019', '2026-10-19'
    s = next(x for x in sessions if x['id'] == sid)
    assert s['niederschrift'] == 'keine' and 'agenda' not in s

    fehlt = ['stanglmaier', 'sabanovic']
    rat = rat_am(members, datum)
    assert set(fehlt) <= set(rat) and len(rat) - len(fehlt) == 23

    neue, je_top = [], {}

    def beschluss(top, titel, text, ja=22, nein=0, **rest):
        vid = f'{sid}_{len(neue) + 1:02d}'
        v = {'id': vid, 'sessionId': sid, 'title': titel, 'text': text, 'type': 'anonymous'}
        if ja + nein <= 23:
            v['results'] = {'yes': ja, 'no': nein, 'absent': 25 - ja - nein}
            # 23 anwesend, 22 Stimmen: wer fehlte, ist unbekannt
            v['inferable'] = False
            v['source'] = {'tier': 'protocol-implicit'}
        else:
            # Mehr Stimmen als Anwesende, eine Abwesenheitszahl waere erfunden.
            v['results'] = {'yes': ja, 'no': nein}
            v['source'] = {'tier': 'result-only'}
        v.update(rest)
        neue.append(v)
        je_top.setdefault(top, []).append(vid)

    na = 'Einbeziehungssatzung „Niederambach Süd“'
    abw = ' zur Kenntnis und schließt sich dem Abwägungsvorschlag der Verwaltung an.'
    beschluss('3', 'Genehmigung der Niederschrift vom 07.09.2026',
              'Der Stadtrat genehmigt den öffentlichen Teil der Niederschrift der Stadtratssitzung vom 07.09.2026.')
    beschluss('4', 'Gebietsänderung mit Buch a. Erlbach – Einverständnis',
              'Von Seiten der Stadt Moosburg besteht mit der geplanten Gebietsänderung Einverständnis. '
              'Der Stadtrat stimmt der Anpassung des Orts- bzw. Kreisrechts an die neuen Grenzen zu.')
    beschluss('5.1', na + ' – Stellungnahmen ohne Einwendungen',
              'Der Stadtrat nimmt die abgegebenen Stellungnahmen ohne Äußerung/Einwendungen der Fachstellen '
              'zur Kenntnis. Eine Planänderung ist nicht erforderlich.')
    beschluss('5.2', na + ' – Landratsamt, Bodenschutz und Altlasten',
              'Der Stadtrat nimmt die Stellungnahme des Landratsamt Freising SG 41 Bodenschutz u. Altlasten '
              'vom 31.08.2026' + abw + ' Die Hinweise werden in den Satzungstext eingearbeitet.')
    beschluss('5.3', na + ' – Amt für Ernährung, Landwirtschaft und Forsten',
              'Der Stadtrat nimmt die Stellungnahme des Amts für Ernährung, Landwirtschaft und Forsten '
              'Ebersberg-Erding vom 02.09.2026' + abw + ' Eine Planänderung ist nicht erforderlich.')
    beschluss('5.4', na + ' – Landratsamt, Kreisarchäologie',
              'Der Stadtrat nimmt die Stellungnahme des Landratsamt Freising SG 01a Kreisarchäologie vom '
              '19.08.2026' + abw + ' Der Satzungstext wird entsprechend angepasst.')
    beschluss('5.5', na + ' – Landratsamt, Naturschutz',
              'Der Stadtrat nimmt die Stellungnahme des Landratsamt Freising SG 42 Naturschutz vom '
              '04.08.2026' + abw + ' Die Änderungen sind in den Satzungstext oder in den Hinweisen einzuarbeiten.')
    beschluss('5.6', na + ' – Landratsamt, Wasserrecht',
              'Der Stadtrat nimmt die Stellungnahme des Landratsamt Freising SG 41 Wasserrecht vom '
              '04.08.2026' + abw + ' Die Planänderungen sind einzuarbeiten.')
    beschluss('5.7', na + ' – Regierung von Oberbayern',
              'Der Stadtrat nimmt die Stellungnahme der Regierung von Oberbayern vom 05.08.2026 zur Kenntnis '
              'und stellt fest, dass die vorgelegte Planung den Erfordernissen der Raumordnung grundsätzlich '
              'nicht entgegensteht.')
    beschluss('5.8', na + ' – Landesamt für Denkmalpflege',
              'Der Stadtrat nimmt die Stellungnahme des Bayerischen Landesamt für Denkmalpflege vom '
              '06.08.2026' + abw + ' Die Hinweise sind in die Planunterlagen einzuarbeiten.')
    beschluss('5.9', na + ' – Wasserwirtschaftsamt München',
              'Der Stadtrat nimmt die Stellungnahme des Wasserwirtschaftsamt München vom 24.08.2026' + abw
              + ' Eine Planänderung ist nicht erforderlich. Die Stellungnahme wird dem Antragsteller zur '
              'Kenntnisnahme und Beachtung weitergeleitet.', 22, 2,
              note='Die Niederschrift druckt 22:2. Das sind 24 Stimmen bei 23 Anwesenden, alle übrigen '
                   'Beschlüsse der Sitzung stehen bei 22:0. Beschlossen ist der Punkt so oder so.')
    beschluss('5.10', na + ' – Satzungsbeschluss',
              'Der Stadtrat beschließt hiermit die Einbeziehungssatzung „Niederambach Süd“ in der Fassung vom '
              '19.10.2026 nebst Begründung und Bestand- und Bewertungsplan. Der Erste Bürgermeister wird '
              'beauftragt die Satzung entsprechend auszufertigen und durch ortsübliche Bekanntmachung in Kraft '
              'zu setzen.')
    beschluss('6', 'Gemeindeverfassungsrecht – Pauschalversteuerung gestrichen',
              'Der Stadtrat beschließt den Erlass der Änderungssatzung zur Satzung zur Regelung von Fragen des '
              'örtlichen Gemeindeverfassungsrechts mit der Streichung des § 3 Abs. 10 (Pauschalversteuerung).')

    vorsatz = 'Einbeziehungssatzung "Niederambach Süd"; Beschlussfass. über die im Rahmen der Behörden- u. ' \
              'Öffentlichkeitsbeteilig. eingegang. Stellungnahmen: '
    agenda = [
        {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
        {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 GeschO/StR', 'type': 'formal'},
        {'number': '3', 'title': 'Genehmigung der öffentlichen Niederschriften (StR 07.09.2026)'},
        {'number': '4', 'title': 'Beschluss über die Zustimmung zur Gebietsänderung im Bereich der Gemeinde '
                                 'Buch a. Erlbach und der Stadt Moosburg a.d. Isar'},
        {'number': '5', 'title': 'Einbeziehungssatzung "Niederambach Süd" - Beschlussfassung'},
        {'number': '5.1', 'title': vorsatz + 'Stellungnahmen ohne Einwendungen'},
        {'number': '5.2', 'title': vorsatz + 'LRA Freising SG 41 Bodenschutz u. Altlasten v. 31.08.2026'},
        {'number': '5.3', 'title': vorsatz + 'Amt f. Ernährung, Landwirtschaft u. Forsten v. 02.09.2026'},
        {'number': '5.4', 'title': vorsatz + 'LRA Freising SG Kreisarchäologie v. 19.08.2026'},
        {'number': '5.5', 'title': vorsatz + 'LRA Freising SG 41 Naturschutz v. 04.08.2026'},
        {'number': '5.6', 'title': vorsatz + 'LRA Freising SG 41 Wasserrecht v. 04.08.2026'},
        {'number': '5.7', 'title': vorsatz + 'Regierung von Oberbayern v. 05.08.2026'},
        {'number': '5.8', 'title': vorsatz + 'Bayerisches Landesamt f. Denkmalpflege v. 06.08.2026'},
        {'number': '5.9', 'title': vorsatz + 'Wasserwirtschaftsamt München v. 24.08.2026'},
        {'number': '5.10', 'title': 'Einbeziehungssatzung "Niederambach Süd"; Satzungsbeschluss'},
        {'number': '6', 'title': 'Beschluss über die Änderung bzw. den Neuerlass der Satzung zur Regelung von '
                                 'Fragen des örtlichen Gemeindeverfassungsrechts'},
        {'number': '7', 'title': 'Anfragen', 'type': 'formal'},
    ]
    for a in agenda:
        if a['number'] in je_top:
            a['voteIds'] = je_top[a['number']]

    i = sessions.index(s)
    sessions[i] = ordnen(s, {
        'niederschrift': 'vollständig',
        'title': '14. Stadtratssitzung – Oktober 2026',
        'absent': fehlt,
        'notes': ['Die Niederschrift führt 23 Stimmberechtigte als anwesend, weist bei jedem Beschluss aber '
                  'nur 22 Stimmen aus. Wer nicht mitgestimmt hat, nennt sie nicht; Einzelstimmen werden '
                  'deshalb nicht abgeleitet.'],
        'agenda': agenda,
    })
    einfuegen(votes, sessions, datum, neue)
    return len(neue)


def main():
    members = load('members.json')
    bodies = load('bodies.json')
    sessions = load('sessions.json')
    votes = load('votes.json')
    n = bpu_20261005(members, sessions, votes, bodies)
    n += sr_20261019(members, sessions, votes)
    save('sessions.json', sessions)
    save('votes.json', votes)
    print(f'2 Sitzungen, {n} Beschlüsse')


if __name__ == '__main__':
    main()
