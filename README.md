# Weger Lüftung (Modbus) für Home Assistant

Bindet Lüftungsanlagen von **Weger mit der Regelung Imperia 51** über Modbus TCP
ein: Betriebsart, Luftmengen, Drücke, Temperaturen, Ventilatoren, Heizung und
Klappen, mit Thermostaten, Reglern und einem eigenen Panel „Lüftung“.

**Der Schalter „Nur lesen“ ist ab Werk eingeschaltet.** Solange er an ist,
schreibt die Integration nichts in die Anlage.

> **Beta.** Weger veröffentlicht keine Registerliste. Die Adressen wurden an
> einer einzigen AL66 (zwei Zonen, Software V0.10.01) durch
> Vergleich mit dem Display ermittelt. Bei einer anderen Anlage können sie
> abweichen: Werte zuerst mit dem Display vergleichen.

## Voraussetzungen

- Home Assistant 2026.12 oder neuer
- Die Adresse der **Steuerung** (im Netzwerk als „Siemens“ zu sehen), Port 502.
  Das Display („Weintek“) antwortet auch auf Modbus, reicht aber nicht aus.

## Installation

1. `https://github.com/Taumi007/ha-weger-modbus` in HACS als benutzerdefiniertes
   Repository vom Typ *Integration* hinzufügen und Vorabversionen einschalten.
2. Herunterladen und Home Assistant neu starten.
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen → Weger Lüftung*.

Es entsteht ein Gerät für die Anlage mit den zwei Zonen als Untergeräten.

## Bedienen

Erst „Nur lesen“ am Gerät der Anlage ausschalten. Dann lassen sich ändern:

| Was | Womit |
| --- | --- |
| Betriebsart je Zone: Auto, Comfort, Eco, Aus | Thermostat oder Auswahl der Zone |
| Raumtemperatur Heizen und Kühlen der aktuellen Betriebsart, für beide Zonen | Thermostat „Raumtemperatur“ |
| Temperaturen und Luftmengen jeder Betriebsart (bis 3000 m³/h) | Zahlenfelder |

- **Auto** heißt: Schaltuhr und Fernschalter entscheiden. Eine feste Betriebsart
  gilt, bis wieder Auto gewählt wird, wie am Display.
- Jede Änderung wird zurückgelesen. Übernimmt die Anlage sie nicht, erscheint
  ein Fehler.
- Die Anlage speichert Einstellungen dauerhaft. Temperaturen und Luftmengen
  deshalb nicht ständig durch Automationen ändern.
- Standby und Nachtkühlung sind nicht wählbar, weil ihre Codes nicht belegt
  sind. Druck und Zuluftgrenzen bleiben nur lesbar.
- **Das Schreiben wurde noch nicht an einer echten Anlage erprobt.** Beim ersten
  Mal am Display mitschauen.

## Warnung „Luftmenge viel zu hoch“

Der Zuluftventilator regelt auf einen festen Kanaldruck; die Luftmenge begrenzen
die Klappen der Zonen. Bewegen sie sich nicht, fördert er ein Vielfaches der
Sollmenge. Der Sensor meldet ein Problem, wenn die Zuluft länger als zwei Minuten
mehr als das 1,5-Fache der Summe aller Zonen-Sollwerte beträgt.

## Wie sicher sind die Werte?

| Werte | Stand |
| --- | --- |
| Temperaturen, Betriebsart der Zonen, Schaltuhr, Sollmengen, Klappen, Drucksollwert | mit dem Display verglichen |
| Luftmengen, Zuluftdruck, Drehzahlen, Heizleistung, Betriebsart der Anlage | reagieren im Testlauf passend, noch nicht mit dem Display verglichen |
| Abluftventilator der Zone 1, Kühlung, Betriebsart Zonen | nur aus dem Aufbau abgeleitet, deshalb ausgeschaltet |

Die Diagnosedaten enthalten alle Register mit ihrem Rohwert.
Störmeldungen der Anlage sind noch nicht gefunden.

Dieses Projekt hat keine Verbindung zu Weger.
