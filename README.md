# eNet Mobile Gate für Home Assistant

Experimentelle Custom Integration, portiert aus dem Gateway-Teil von
[stoffel7/ioBroker.enet](https://github.com/stoffel7/ioBroker.enet) (MIT).
Upstream-Basis: `118f8114b0caa084639c3b36f7c38989bbd82381`, Adapter 2.0.10.

Unterstützt das ältere **Jung/Gira eNet Mobile Gate** über lokales TCP,
Port 9050, Protokoll 0.03. Für den neueren eNet Smart Home Server ist diese
Integration nicht geeignet.

## Installation

### Mit HACS

Dieses Repository in HACS als benutzerdefiniertes Repository der Kategorie
**Integration** hinzufügen: `https://github.com/mtoensing/ha-enet-mobile-gate`.
Danach **eNet Mobile Gate** herunterladen, Home Assistant neu starten und
die Integration unter **Einstellungen → Geräte & Dienste** hinzufügen.

### Manuell

1. Den Ordner `custom_components/enet_mobile_gate` nach
   `<Home-Assistant-Konfiguration>/custom_components/enet_mobile_gate` kopieren.
2. Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen**
   nach **eNet Mobile Gate** suchen.
4. IP-Adresse und TCP-Port (9050) angeben. Benutzername und Passwort sind
   für diese Gateway-Schnittstelle nicht erforderlich.

Die Verbindung benötigt direkten Netzwerkzugriff zum Gateway.
Die Integration arbeitet eigenständig und benötigt keinen ioBroker.

## Funktionen

| eNet-Typ | Home Assistant | Funktionen |
| --- | --- | --- |
| Binaer | Schalter | Ein/Aus, Zustandsabfrage |
| Dimmer | Licht | Ein/Aus, Helligkeit 0–100 % |
| Jalousie | Rollladen | Öffnen, Schließen, Position |
| Scene | Szene | Abrufen; standardmäßig deaktiviert |

Es werden nur konfigurierte Kanäle angelegt; Typ NONE wird ignoriert.
Szenen sind zunächst deaktiviert, weil das Gateway auch unbenutzte
Szenenplätze und globale Sammelfunktionen meldet. Gewünschte Szenen können
in der Entitätenverwaltung einzeln aktiviert werden.

Zustände werden alle 15 Sekunden gesammelt abgefragt. Die Verbindung ist
kurzlebig wie beim ursprünglichen Adapter. Nach einem Verbindungsfehler
werden Entitäten nicht verfügbar; die nächste Abfrage versucht die Verbindung
neu. Schaltbefehle werden bei Fehlern nicht automatisch wiederholt.

Unbekannte Werte (`-1`, `UNDEFINED`) bleiben unbekannt. Eine bestätigte
Befehlsannahme ist noch kein Nachweis einer ausgeführten physischen Bewegung.

## Grenzen der ersten Version

- Am echten Gateway sind Projektliste und alle zehn aktiven Kanalzustände
  erfolgreich gelesen worden (Firmware 0.91, 29.11.2026).
- Physisches Schalten, Dimmen, Szenenabruf und Rollladenbewegung sind noch
  nicht am echten Gerät getestet. Die Befehle folgen dem ioBroker-Quellcode.
- Home Assistant definiert 100 % als offen. Standardmäßig wird eNet 0 %
  als offen angenommen und die Position invertiert. Diese Richtung muss bei
  der ersten kontrollierten Fahrt geprüft werden; sie kann bei der Einrichtung
  über „Rollladenposition umkehren“ geändert werden.
- Keine Stopptaste und keine Lamellensteuerung: Im ausgewerteten
  Gateway-Adapter gibt es dafür keinen eindeutigen Befehl.
- Kein automatisches Anlernen, keine UDP-Suche und keine Übernahme von
  ioBroker-Automationen. Änderungen der Gateway-Kanalkonfiguration werden
  nach Neuladen der Integration übernommen.
- Parallelbetrieb mit ioBroker wurde nur durch einzelne Leseabfragen
  geprüft; ein Dauertest steht aus.
- Experimentelle erste Version; noch kein vollständiger Test in einer laufenden
  Home-Assistant-Installation.

## Entwicklung

```sh
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/ruff check custom_components tests
```

Tests verwenden ein lokales simuliertes TCP-Gateway; sie schalten keine
realen Geräte. Die Lizenz und Urheberhinweise des ioBroker-Adapters stehen
in `LICENSE`.
