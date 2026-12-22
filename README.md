# Einkaufsliste eigene Version

Eigenständige Einkaufsliste für Home Assistant mit Rezeptverwaltung, gemeinsamer Synchronisierung und Offline-Unterstützung. Die Integration verwendet die Domain `einkaufsliste_own` und einen eigenen Datenspeicher.

## Installation

1. Füge dieses öffentliche GitHub-Repository in HACS als **Integration** hinzu und installiere es.
2. Starte Home Assistant neu.
3. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und wähle **Einkaufsliste eigene Version**.
4. Füge die Karte in deinem Dashboard hinzu:

```yaml
type: custom:einkaufsliste-own-card
```

## Rezeptplanung

Die Rezeptansicht zeigt eine Datumsübersicht von Montag bis Sonntag und erweitert sie um weitere geplante Tage. Mit **Zufällig planen** wird pro ausgewähltem Tag ein zufälliges Rezept eingetragen. Bereits datierte Rezepte bleiben dabei erhalten.

Diese Integration ist eine eigenständige Variante der [offiziellen Einkaufsliste](https://github.com/misterm2310/einkaufslisten-card). Lizenz- und Urheberrechtshinweise sind in diesem Repository enthalten.
