# Changelog

## 0.1.0-beta.5

- Panel, Anlagenbild: Wärmeleistung in kW unter der Heizung, Zulufttemperatur
  mit Rahmen.
- Hinweis, dass die berechnete Wärme auch Wärme enthält, die nicht vom Brenner
  kommt.

## 0.1.0-beta.4

- Wärmeleistung (W) und Wärme (kWh) der Anlage und jeder Zone, berechnet aus
  Luftmenge und Erwärmung der Luft.
- Panel, Tab „Verlauf“: Zeitraum 24 Stunden, 7 oder 30 Tage, Wärmeleistung je
  Zone, Wärme je Tag und der Verbrauch von heute und den letzten 7 Tagen.
- Mit einem Heizölpreis in den Einstellungen zeigt das Panel auch Liter und
  Kosten.
- Hinweis beim Abluftventilator: Ein von Hand geschalteter Dunstabzug ist für
  die Steuerung nicht zu sehen.

## 0.1.0-beta.3

- Übersicht mit Schema der Anlage wie am Display, zusätzlich mit den
  Zuluftklappen. Ventilatoren und Luft bewegen sich nach den Messwerten. Wie
  sich die Zuluft auf die Zonen verteilt, wird nicht gemessen; das Bild teilt
  sie nach den Sollwerten auf.
- „Betriebsart bestimmt durch“ kennt jetzt die Schaltuhr.
- Abluftventilator der Zone 1 mit Drehzahl, am Display bestätigt.
- Thermostate nutzen die neuen Namen von Home Assistant; die Hinweise im
  Protokoll entfallen.

## 0.1.0-beta.2

- Panel „Lüftung“ in der Seitenleiste: Weg der Luft, Zonen, Verlauf der letzten
  24 Stunden und Technik.
- Bedienung: Thermostate für Anlage und Zonen, Betriebsart je Zone, Luftmengen
  und Temperaturen jeder Betriebsart.
- Schalter „Nur lesen“ an der Anlage, ab Werk eingeschaltet. Solange er an ist,
  wird nichts in die Anlage geschrieben.
- Die Zonen sind jetzt Untergeräte der Anlage.
- Die Vorgabe am Display je Zone und die Einstellwerte sind keine Sensoren mehr,
  sondern Auswahl und Zahlenfelder.

## 0.1.0-beta.1

- Erste Version: liest eine Weger-Anlage mit Imperia 51 und zwei Zonen.
- Warnung, wenn die Zuluft die Sollmenge lange weit überschreitet.
