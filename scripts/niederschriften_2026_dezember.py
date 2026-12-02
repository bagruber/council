"""Arbeitet die sechs Niederschriften ein, die am 01.12.2026 als PDF erschienen sind.

Drei Sitzungen des Hauptverwaltungs- und Finanzausschusses zum Haushalt 2026
(20., 24. und 27.11.2025), die erste Sitzung des neuen Ausschusses (15.10.2026)
und die Stadtratssitzungen vom 26.10. und 09.11.2026. Geschrieben wird, was die
Niederschrift hergibt; Dossiers und Presse bleiben aussen vor.

HVFA 20.11.2025: zehn Ausschussmitglieder da, Gruber und Grundner fehlten. Als
Stellvertreter stehen Beibl, Karin Linz und Marcus in der Liste, deren
Fraktionen aber vollstaendig vertreten waren. Jeder Beschluss hat 10 Stimmen.

HVFA 24.11.2025: acht da, vier fehlten. Stellvertreter Beibl, Marcus, Reif,
ohne Angabe, fuer wen. Reif kann nur Grundner vertreten haben. Beibl hat
mitgestimmt (Vermerk zu 4.4.1), fuer Stanglmaier oder von Pressentin; welcher
Sitz, sagt die Niederschrift nicht, deshalb keine namentlichen Listen.

HVFA 27.11.2025: alle zwoelf Sitze besetzt, die Vertretungen stehen dabei.
Der Austritt aus BIUKAT hat nur 11 Stimmen, wer fehlte, ist unbekannt.

Stadtrat 26.10.2026: 23 da, alle Beschluesse mit 23 Stimmen. TOP 5 steht ohne
Beschluss in der Niederschrift.

Einmal laufen lassen:
    python scripts/niederschriften_2026_dezember.py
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


def hvfa_sitze(bodies, datum):
    hvfa = next(b for b in bodies if b['id'] == 'hvfa')
    cfg = next(c for c in hvfa['seatConfigs']
               if (c.get('from') or '0') <= datum <= (c.get('to') or '9999'))
    sitze = [cfg['chair']] + [x['member'] for x in cfg['seats']]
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


def leerer_eintrag(sessions, sid):
    s = next(x for x in sessions if x['id'] == sid)
    assert s['niederschrift'] == 'keine' and 'agenda' not in s
    return s


def tagesordnung(agenda, je_top):
    for a in agenda:
        if a['number'] in je_top:
            a['voteIds'] = je_top[a['number']]
    return agenda


def ausschuss(bodies, sid, datum, fehlt, vertretung):
    """Beschluesse eines HVFA-Abends. Namentlich nur, wenn die Stimmen genau die
    besetzten Sitze ergeben und einstimmig sind."""
    platz = []
    for m in hvfa_sitze(bodies, datum):
        if m not in fehlt:
            platz.append((m, True))
        elif m in vertretung:
            platz.append((vertretung[m], True))
        else:
            platz.append((m, False))
    neue, je_top = [], {}

    def beschluss(top, titel, text, ja, nein, namentlich=True, **rest):
        vid = f'{sid}_{len(neue) + 1:02d}'
        da = [p for p, besetzt in platz if besetzt]
        leer = [p for p, besetzt in platz if not besetzt]
        v = {'id': vid, 'sessionId': sid, 'title': titel, 'text': text}
        if namentlich and (ja == 0 or nein == 0) and ja + nein == len(da):
            v['type'] = 'named'
            v['results'] = {'yes': da if ja else [], 'no': [] if ja else da, 'absent': leer}
            v['source'] = {'tier': 'protocol-implicit'}
        else:
            v['type'] = 'anonymous'
            if ja <= nein:
                v['result'] = 'rejected'
            v['results'] = {'yes': ja, 'no': nein, 'absent': 12 - ja - nein}
            v['source'] = {'tier': 'protocol-implicit' if ja == 0 or nein == 0 else 'result-only'}
        v.update(rest)
        neue.append(v)
        je_top.setdefault(top, []).append(vid)

    return beschluss, neue, je_top


def hvfa_20251120(sessions, votes, bodies):
    sid, datum = 'hvfa_20251120', '2025-11-20'
    s = leerer_eintrag(sessions, sid)
    fehlt = ['gruber', 'grundner']
    beschluss, neue, je_top = ausschuss(bodies, sid, datum, fehlt, {})

    beschluss('4.4.1', 'Stadtbücherei als „stillfreundlicher Ort“ (Antrag Beibl)',
              'Der HVFA beschließt die Ausweisung der Stadtbücherei als „stillfreundlicher Ort“ entsprechend '
              'dem Antrag der StRin Beibl und bestätigt die Einstellung der benötigen Mittel für die '
              'Anschaffung eines Wickeltischs.', 10, 0)
    beschluss('4.4.2', 'Kath. Kreisbildungswerk – 1.500 € für das Eltern-Kind-Programm',
              'Der Zuschuss für das Eltern-Kind-Programm wird in Höhe von 1.500 € genehmigt. Die '
              'entsprechenden Haushaltsmittel werden auf der Haushaltsstelle 4600.7099 zur Verfügung '
              'gestellt. Ein Zuschuss für Erwachsenenbildung wird mit Verweis auf die vorhandenen '
              'Möglichkeiten in der VHS nicht gewährt.', 10, 0)
    beschluss('4.4.3', 'Seniorenbeirat – Zuschuss auf 2.500 € erhöht',
              'Der städtische Zuschuss an den Seniorenbeirat wird gemäß dem Antrag der StRin Linz auf '
              '2.500 € erhöht. Im Haushaltsplan wird der Ansatz der Haushaltsstelle 4001.6620 von '
              '16.500 € auf 17.500 € erhöht.', 10, 0)

    agenda = [
        {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
        {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 GeschO/StR', 'type': 'formal'},
        {'number': '3', 'title': 'Finanzbericht zum 15.11.2025', 'type': 'discussion'},
        {'number': '4', 'title': 'Haushaltberatungen 2026'},
        {'number': '4.1', 'title': 'Vorstellung des Verwaltungshaushaltes 2026', 'type': 'discussion'},
        {'number': '4.2', 'title': 'Vorstellung des Vermögenshaushaltes 2026', 'type': 'discussion'},
        {'number': '4.3', 'title': 'Vorstellung der Finanzplanung 2025 bis 2029', 'type': 'discussion'},
        {'number': '4.4', 'title': 'Anträge zum Haushalt 2026'},
        {'number': '4.4.1', 'title': 'Ausweisung der Stadtbücherei als "Stillfreundlicher Ort" '
                                     '(Antrag StRin Beibl, Bündnis90/Die Grünen)'},
        {'number': '4.4.2', 'title': 'Zuschussanträge Kath. Kreisbildungswerk Freising e. V.'},
        {'number': '4.4.3', 'title': 'Erhöhung des städtischen Zuschusses an den Seniorenbeirat auf jährlich '
                                     '2.500 € (Antrag Seniorenbeirat und Seniorenreferentin)'},
        {'number': '5', 'title': 'Anfragen', 'type': 'formal'},
    ]
    i = sessions.index(s)
    sessions[i] = ordnen(s, {
        'niederschrift': 'vollständig',
        'title': '3. Sitzung Hauptverwaltungs- und Finanzausschuss – November 2025',
        'absent': fehlt,
        'partial': [{'member': 'weber', 'from': '19:07'}],
        'notes': ['Als Stellvertreter führt die Niederschrift Beibl, Karin Linz und Marcus. Vertreten haben '
                  'sie niemanden: Ihre Fraktionen waren vollständig da, und jeder Beschluss hat zehn '
                  'Stimmen, so viele Ausschussmitglieder waren anwesend.'],
        'agenda': tagesordnung(agenda, je_top),
    })
    einfuegen(votes, sessions, datum, neue)
    return len(neue)


def hvfa_20251124(sessions, votes, bodies):
    sid, datum = 'hvfa_20251124', '2025-11-24'
    s = leerer_eintrag(sessions, sid)
    fehlt = ['stanglmaier', 'grundner', 'von_pressentin', 'welter']
    beschluss, neue, je_top = ausschuss(bodies, sid, datum, fehlt, {'grundner': 'reif'})

    beschluss('3', 'Umbau des Archivs im Feyerabendhaus – Mittel bereitgestellt',
              'Der HVFA beschließt die Mittelbereitstellung für den Umbau des Archivs im Feyerabendhaus '
              'mit Erweiterung der Anlage.', 10, 0, namentlich=False)
    beschluss('4.4.1', 'Nebenfahrbahn der St 2350 für die Motorradausbildung',
              '1) Der Antrag auf Nutzung der Nebenfahrbahn der St 2350 zur Motorradausbildung wird '
              'genehmigt. 2) Eine Sanierung der Fahrbahn soll nicht stattfinden. 3) Eine Sanierung der '
              'Fahrbahn zu Lasten der Fahrschulen wird genehmigt.', 9, 0, namentlich=False,
              excluded=[{'member': 'beibl', 'reason': 'kurz_abwesend'}])
    beschluss('4.4.2', 'Begegnungsplatz Hodschager Straße – 30.000 € aus Haushaltsresten (Antrag Beibl)',
              'Die auf der Haushaltsstelle 5612.9400 vorhandenen Haushaltsreste aus 2025 in Höhe von 30T€ '
              'werden für die Wiederherstellung und Erweiterung des Begegnungsplatzes an der Hodschager '
              'Straße verwendet.', 10, 0, namentlich=False)
    bikepark = ('Die Maßnahme zur Reaktivierung des Bike Parks an der alten Thalbacher Straße wird mit {} '
                'gefördert vorbehaltlich der Genehmigung des Landratsamts aufgrund der Lage im '
                'Überschwemmungsgebiet.')
    beschluss('4.4.3', 'Bike Park Alte Thalbacher Straße – 70.000 € abgelehnt (Antrag Beibl)',
              bikepark.format('70T €'), 4, 6)
    beschluss('4.4.3', 'Bike Park Alte Thalbacher Straße – Änderungsantrag 35.000 € bei Stimmengleichheit abgelehnt',
              bikepark.format('35T €'), 5, 5,
              note='Damit wird das Thema laut Niederschrift auf die Haushaltsberatungen 2027 verschoben, '
                   'sofern der Antrag erneut eingereicht wird.')

    agenda = [
        {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
        {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 GeschO/StR', 'type': 'formal'},
        {'number': '3', 'title': 'Umbau Archiv im Feyerabendhaus mit Erweiterung einer neuen Anlage'},
        {'number': '4', 'title': 'Fortsetzung der Tagesordnung vom 20.11.2025'},
        {'number': '4.1', 'title': 'Vorstellung des Verwaltungshaushaltes 2026', 'type': 'discussion'},
        {'number': '4.2', 'title': 'Vorstellung des Vermögenshaushaltes 2026', 'type': 'discussion'},
        {'number': '4.3', 'title': 'Vorstellung der Finanzplanung 2025 bis 2029', 'type': 'discussion'},
        {'number': '4.4', 'title': 'Anträge zum Haushalt 2026'},
        {'number': '4.4.1', 'title': 'Antrag der Fahrschulen auf Nutzung der Nebenfahrbahn der St 2350 zur '
                                     'Motorradausbildung'},
        {'number': '4.4.2', 'title': 'Wiederherstellung und Erweiterung des Begegnungsplatzes an der Hodschager '
                                     'Straße (Antrag StRin Beibl, Bündnis 90/Die Grünen)'},
        {'number': '4.4.3', 'title': 'Antrag auf Reaktivierung des Bike Parks an der Alten Thalbacher Straße '
                                     '(Antrag StRin Beibl, Bündnis 90/Die Grünen)'},
        {'number': '5', 'title': 'Anfragen', 'type': 'formal'},
    ]
    i = sessions.index(s)
    sessions[i] = ordnen(s, {
        'niederschrift': 'vollständig',
        'title': '4. Sitzung Hauptverwaltungs- und Finanzausschuss – November 2025',
        'absent': fehlt,
        'partial': [{'member': 'weber', 'from': '19:05'}],
        'substitutes': [{'member': 'grundner', 'substitute': 'reif'}],
        'notes': ['Als Stellvertreter führt die Niederschrift Beibl, Marcus und Reif, ohne zu sagen, wen sie '
                  'vertraten. Reif kann nur für Grundner gestimmt haben, den einzigen fehlenden Freien '
                  'Wähler. Beibl hat mitgestimmt, für Stanglmaier oder von Pressentin; Marcus nicht, '
                  'Pschorr war selbst da. Das ergibt die zehn Stimmen, aber keine namentliche Liste.'],
        'agenda': tagesordnung(agenda, je_top),
    })
    einfuegen(votes, sessions, datum, neue)
    return len(neue)


def hvfa_20251127(sessions, votes, bodies):
    sid, datum = 'hvfa_20251127', '2025-11-27'
    s = leerer_eintrag(sessions, sid)
    fehlt = ['grundner', 'von_pressentin']
    vertretung = {'von_pressentin': 'beibl', 'grundner': 'reif'}
    beschluss, neue, je_top = ausschuss(bodies, sid, datum, fehlt, vertretung)

    lastenrad = ('Der Hauptverwaltungs- und Finanzausschuss der Stadt Moosburg beschließt: Die Verwaltung wird '
                 'beauftragt, die Anschaffung {} einschließlich der Prüfung geeigneter Standorte sowie die '
                 'Ausarbeitung eines Zuständigkeitskonzepts vorzubereiten und durchzuführen. Die Mittel werden '
                 'im Haushalt 2026 zur Verfügung gestellt und unter folgenden Haushaltsstellen berücksichtigt: '
                 'Anschaffung: 1.1141.9350{}, Unterhalt: 0.7709.5510, Lizenz: 0.7709.6322.')
    beschluss('3.1', 'Weitere Lastenfahrräder – abgelehnt (Antrag Strobl u. a.)',
              lastenrad.format('weiterer Lastenfahrräder', ''), 4, 8)
    beschluss('3.1', 'Ein weiteres Lastenfahrrad für die Neustadt',
              lastenrad.format('eines weiteren Lastenfahrrades für die Neustadt', ' (rd. 11.500 €)')
              + ' Die Ausleihe ist zunächst gebührenfrei.', 8, 4)
    beschluss('4', 'Austritt aus dem Verein BIUKAT e.V.',
              'Der HVFA beschließt den Austritt aus dem Verein BIUKAT e.V. zum nächstmöglichen Zeitpunkt.',
              11, 0, inferable=False,
              note='Alle zwölf Sitze waren besetzt, abgestimmt haben elf. Wer nicht mitgestimmt hat, sagt die '
                   'Niederschrift nicht.')
    beschluss('5', 'Moosburg Marketing – Zuschuss bleibt bei 150.000 €',
              'Der Stadtrat beschließt, den Zuschuss für Moosburg Marketing von bisher 150.000 € auf '
              '160.000 € zu erhöhen.', 1, 11,
              note='Die Niederschrift schreibt „Der Stadtrat beschließt“, abgestimmt hat der Ausschuss.')
    beschluss('7.2.1', 'Jugendparlament – Zuschuss auf 2.500 € erhöht',
              'Der HVFA beschließt, den Ansatz bei 0.4606.7180 – Jugendparlament von bisher 1.500 € auf '
              '2.500 € zu erhöhen.', 12, 0)
    beschluss('7.2.2', 'Christkindlmarkt ab 2026 wieder auf dem Plan prüfen (Antrag Freie Wähler)',
              'Der HVFA beschließt, zu prüfen, den Moosburger Christkindlmarkt ab dem Adventszeitraum 2026 '
              'wieder auf dem Plan durchzuführen. Für die Durchführung des Christkindlmarktes am Standort Plan '
              'wären zusätzlich 10 -15 Marktbuden zu beschaffen bzw. vom Bauhof herzustellen, im städtischen '
              'Haushalt sind hierfür 2026 Haushaltsmittel in Höhe von 95.000 € bereitzustellen. Die '
              'Bevölkerung ist in die Entscheidung mit einzubinden, eine Umfrage wird durchgeführt und das '
              'Ergebnis dem Stadtrat nochmals zur Entscheidung vorgelegt. Die Moosburg Marketing eG wird mit '
              'der Planung, Organisation und Durchführung des Christkindlmarktes beauftragt.', 8, 4)
    beschluss('7.2.3', 'BRK – 4.570 € für ein Notstromaggregat',
              'Der HVFA stimmt dem Zuschuss des BRK Kreisverband Freising zur Anschaffung eines '
              'Notstromaggregats in Höhe von 4.570 € zu. Der Betrag ist verbindlich in den Haushalt '
              'einzustellen (HHSt. 1.1600.9880).', 12, 0)
    beschluss('7.2.4', 'MakerSpace – 6.000 € Anschubfinanzierung (Antrag Gruber)',
              'Der HVFA beschließt, für die Einrichtung eines öffentlich zugänglichen MakerSpace Moosburg '
              'einen Betrag von 6.000 € in den Haushalt 2026 einzustellen. Dem Stadtrat ist ein Konzept für '
              'die Realisierung des Projektes vorzulegen, zur abschließenden Beauftragung.', 12, 0)

    agenda = [
        {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
        {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 GeschO/StR', 'type': 'formal'},
        {'number': '3', 'title': 'Bericht zum aktuellen Stand der Haushaltsberatungen und ggf. Fragen an die '
                                 'Verwaltung', 'type': 'discussion'},
        {'number': '3.1', 'title': 'Antrag zur Erweiterung des (Leih)-Lastenradangebots der Stadt Moosburg '
                                   '(Antrag StR Strobl u. a.)'},
        {'number': '4', 'title': 'Vorstellung des Wirtschaftsplanes der Kläranlage Moosburg GmbH'},
        {'number': '5', 'title': 'Vorstellung der Jahresplanung 2026 Moosburg Marketing'},
        {'number': '6', 'title': 'Anschaffungen der Feuerwehren Moosburg, Thonstetten und Pfrombach-Aich',
         'type': 'discussion'},
        {'number': '7', 'title': 'Fortsetzung der Tagesordnungen vom 20.11.2025 und 24.11.2025 - '
                                 'Haushaltsberatung'},
        {'number': '7.1', 'title': 'Fortsetzung Verwaltungs- und Vermögenshaushalt - ggf. Fragen an die '
                                   'Verwaltung', 'type': 'discussion'},
        {'number': '7.2', 'title': 'Anträge zum Haushalt 2026'},
        {'number': '7.2.1', 'title': 'Antrag des Jugendparlamentes Moosburg auf Erhöhung des jährlichen Zuschusses'},
        {'number': '7.2.2', 'title': 'Antrag Freie Wähler, Verlegung des Christkindlmarktes 2026 auf den Plan'},
        {'number': '7.2.3', 'title': 'Antrag des BRK Kreisverbandes auf Bezuschussung eines Notstromaggregates'},
        {'number': '7.2.4', 'title': 'Antrag StR Gruber - Aufbau und Anschubfinanzierung eines städtischen '
                                     'MakerSpace'},
        {'number': '8', 'title': 'Anfragen', 'type': 'formal'},
    ]
    i = sessions.index(s)
    sessions[i] = ordnen(s, {
        'niederschrift': 'vollständig',
        'title': '5. Sitzung Hauptverwaltungs- und Finanzausschuss – November 2025',
        'absent': fehlt,
        'substitutes': [{'member': m, 'substitute': x} for m, x in vertretung.items()],
        'agenda': tagesordnung(agenda, je_top),
    })
    einfuegen(votes, sessions, datum, neue)
    return len(neue)


def hvfa_20261015(sessions, bodies):
    sid = 'hvfa_20261015'
    assert sid not in {x['id'] for x in sessions}
    assert {'grundner', 'heinz'} <= set(hvfa_sitze(bodies, '2026-10-15'))
    neu = ordnen({'id': sid, 'date': '2026-10-15', 'type': 'hvfa'}, {
        'niederschrift': 'vollständig',
        'start': '18:00',
        'end': '18:30',
        'location': 'Sitzungssaal des Feyerabendhauses, Stadtplatz 14',
        'title': '1. Sitzung Hauptverwaltungs- und Finanzausschuss – Oktober 2026',
        'absent': ['grundner', 'heinz'],
        'substitutes': [{'member': 'heinz', 'substitute': 'schweiger'}],
        'agenda': [
            {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
            {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 GeschO/StR', 'type': 'formal'},
            {'number': '3', 'title': 'Quartalsbericht zum 30.09.2026 - Haushalt 2026', 'type': 'discussion'},
            {'number': '4', 'title': 'Anfragen', 'type': 'formal'},
        ],
    })
    i = next(n for n, x in enumerate(sessions) if x['date'] > '2026-10-15')
    sessions.insert(i, neu)


def stadtrat(members, sid, datum, fehlt):
    da = [m for m in rat_am(members, datum) if m not in fehlt]
    assert len(da) == 23
    neue, je_top = [], {}

    def beschluss(top, titel, text, ja=23, nein=0, **rest):
        vid = f'{sid}_{len(neue) + 1:02d}'
        v = {'id': vid, 'sessionId': sid, 'title': titel, 'text': text}
        if nein == 0 and ja == len(da):
            v['type'] = 'named'
            v['results'] = {'yes': da, 'no': [], 'absent': fehlt}
            v['source'] = {'tier': 'protocol-implicit'}
        else:
            v['type'] = 'anonymous'
            v['results'] = {'yes': ja, 'no': nein, 'absent': 25 - ja - nein}
            v['source'] = {'tier': 'result-only'}
        v.update(rest)
        neue.append(v)
        je_top.setdefault(top, []).append(vid)

    return beschluss, neue, je_top


def sr_20261026(members, sessions, votes):
    sid, datum = 'sr_20261026', '2026-10-26'
    s = leerer_eintrag(sessions, sid)
    fehlt = ['stanglmaier', 'schweiger']
    beschluss, neue, je_top = stadtrat(members, sid, datum, fehlt)

    beschluss('3', 'Genehmigung der Niederschrift vom 28.09.2026',
              'Genehmigung der öffentlichen Niederschriften (StR 28.09.2026)')
    beschluss('4', 'Verkehrsführung Thalbacher Straße/Bahnhofstraße – vertagt',
              'Der Stadtrat beschließt, den Tagesordnungspunkt zu vertagen.', 13, 10,
              voters={'dick': {'vote': 'yes', 'tiers': ['protocol-explicit'],
                               'note': 'Abstimmungsvermerk: „StRin Dick stimmte für die Vertagung.“'}})
    beschluss('6.1', 'Landshuter Str. 6 – Einvernehmen erteilt',
              'Der Stadtrat erteilt zum beantragten Vorhaben das gemeindliche Einvernehmen. Vor Erteilung der '
              'Baugenehmigung ist ein Ablösevertrag entsprechend der Spielplatzsatzung der Stadt Moosburg '
              'abzuschließen. Das Landratsamt wird aufgefordert, die Fassadengestaltung der Baukörper zu prüfen.')
    beschluss('6.1', 'Landshuter Str. 6 – Zustimmung nach § 36a BauGB verweigert',
              'Die Stadt Moosburg stimmt dem beantragten Vorhaben nach § 36 a Abs. 1 BauGB nicht zu. Das '
              'Vorhaben ist mit den Vorstellungen der Stadt hinsichtlich der städtebaulichen Entwicklung und '
              'Ordnung in diesem Bereich nicht vereinbar.')
    beschluss('7', 'Vorbereitende Untersuchungen der Stadt Erding – Belange nicht berührt',
              'Der Stadtrat nimmt den Entwurf für die Vorbereitende Untersuchung der Großen Kreisstadt Erding in '
              'der Fassung vom 01.09.206 zur Kenntnis und stellt fest, dass Belange der Stadt Moosburg nicht '
              'berührt sind.')
    beschluss('8', 'Netzergänzende Maßnahme NeM08 St. Koloman–Aufhausen – zustimmend zur Kenntnis',
              'Der Stadtrat der Stadt Moosburg nimmt die Planungen für die Netzergänzende Maßnahme NeM08 '
              'Begegnungsabschnitt St. Koloman – Aufhausen zustimmend zur Kenntnis. Belange der Stadt Moosburg '
              'sind durch das Vorhaben nicht berührt.')

    agenda = [
        {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
        {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 GeschO/StR', 'type': 'formal'},
        {'number': '3', 'title': 'Genehmigung der öffentlichen Niederschriften (StR 28.09.2026)'},
        {'number': '4', 'title': 'Änderung der Verkehrsführung an der Thalbacher Straße/Bahnhofstraße - '
                                 'Beschluss über weiteres Vorgehen'},
        {'number': '5', 'title': 'Kleiner Kreisverkehr Landshuter Straße/Stadtwaldstraße - Beschluss Stadtrat '
                                 'vom 10.11.2025 - erneute Beschlussfassung über weiteres Vorgehen',
         'note': 'Die Niederschrift führt zu diesem Punkt weder Beschluss noch Ergebnis.'},
        {'number': '6', 'title': 'Baugesuche und Anträge'},
        {'number': '6.1', 'title': 'Neubau eines Mehrfamilienhauses mit Gewerbeeinheit und Stellplätzen, '
                                   'Landshuter Str. 6'},
        {'number': '7', 'title': 'Städtebauliche Sanierungen - vorbereitende Untersuchungen der Stadt Erding - '
                                 'Beteiligung der Stadt Moosburg a.d. Isar'},
        {'number': '8', 'title': 'Planfeststellungsverfahren Bauvorhaben Netzergänzende Maßnahme NeM08 '
                                 'Begegnungsabschnitt St. Koloman-Aufhausen - Beteiligung der Stadt'},
        {'number': '9', 'title': 'Anfragen', 'type': 'formal'},
    ]
    i = sessions.index(s)
    sessions[i] = ordnen(s, {
        'niederschrift': 'vollständig',
        'title': '15. Stadtratssitzung – Oktober 2026',
        'absent': fehlt,
        'partial': [{'member': 'hadersdorfer', 'to': '20:30',
                     'note': 'Alle Beschlüsse mit 23 Stimmen, also vor seinem Gehen.'}],
        'agenda': tagesordnung(agenda, je_top),
    })
    einfuegen(votes, sessions, datum, neue)
    return len(neue)


def sr_20261109(members, sessions, votes):
    sid, datum = 'sr_20261109', '2026-11-09'
    s = leerer_eintrag(sessions, sid)
    fehlt = ['beibl', 'marschoun']
    beschluss, neue, je_top = stadtrat(members, sid, datum, fehlt)

    beschluss('3', 'Genehmigung der Niederschriften vom 05.10. (Bauausschuss) und 19.10.2026',
              'Der Stadtrat genehmigt die öffentlichen Niederschriften des BA vom 05.10.2026 und des '
              'Stadtrates vom 19.10.2026.')
    beschluss('4', 'Bebauungsplan Nr. 3 „Thalbacher Au Südost“, 2. Änderung – geänderter Entwurf gebilligt',
              'Der Stadtrat nimmt den geänderten Entwurf der 2. Änderung des Bebauungsplans Nr. 3 „Thalbacher '
              'Au Südost“ i.d.F. vom 22.10.2026 sowie die Begründung und die weiteren Unterlagen zur Kenntnis. '
              'Der Stadtrat beschließt, die Planunterlagen i.d.F. vom 22.10.2026 zum Zwecke der öffentlichen '
              'Auslegung nach § 3 Abs. 2 BauGB sowie zur Beteiligung der Behörden und sonstigen Träger '
              'öffentlicher Belange nach § 4 Abs. 2 BauGB zu billigen. Die Verwaltung wird beauftragt, die '
              'erforderlichen Beteiligungen der Öffentlichkeit gem. § 3 Abs. 2 BauGB und der Behörden und '
              'sonstigen Träger öffentlicher Belange gem. § 4 Abs. 2 BauGB durchzuführen.')

    agenda = [
        {'number': '1', 'title': 'Mitteilungen des Ersten Bürgermeisters', 'type': 'formal'},
        {'number': '2', 'title': 'Bürgerfragen gem. § 27 Abs. 2 GeschO/StR', 'type': 'formal'},
        {'number': '3', 'title': 'Genehmigung der öffentlichen Niederschriften (BA 05.10.2026, StR 19.10.2026)'},
        {'number': '4', 'title': 'Bebauungsplan Nr. 3 "Thalbacher Au Südost" 2. Änderung - erneuter '
                                 'Billigungsbeschluss aufgrund Änderung der Planung'},
        {'number': '5', 'title': 'Anfragen', 'type': 'formal'},
    ]
    i = sessions.index(s)
    sessions[i] = ordnen(s, {
        'niederschrift': 'vollständig',
        'title': '16. Stadtratssitzung – November 2026',
        'absent': fehlt,
        'agenda': tagesordnung(agenda, je_top),
    })
    einfuegen(votes, sessions, datum, neue)
    return len(neue)


def main():
    members = load('members.json')
    bodies = load('bodies.json')
    sessions = load('sessions.json')
    votes = load('votes.json')
    n = hvfa_20251120(sessions, votes, bodies)
    n += hvfa_20251124(sessions, votes, bodies)
    n += hvfa_20251127(sessions, votes, bodies)
    hvfa_20261015(sessions, bodies)
    n += sr_20261026(members, sessions, votes)
    n += sr_20261109(members, sessions, votes)
    save('sessions.json', sessions)
    save('votes.json', votes)
    print(f'6 Sitzungen, {n} Beschlüsse')


if __name__ == '__main__':
    main()
