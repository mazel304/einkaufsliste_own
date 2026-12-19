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

In der Rezeptansicht kannst du mit **Zufällig planen** ein Startdatum und die Anzahl der Tage auswählen. Die Integration markiert bis zu dieser Anzahl zufälliger Rezepte als „Diese Woche“. Das Startdatum wird derzeit nur im Dialog erfasst und noch nicht zur Zuordnung einzelner Wochentage verwendet.

Diese Integration ist eine eigenständige Variante der [offiziellen Einkaufsliste](https://github.com/misterm2310/einkaufslisten-card). Lizenz- und Urheberrechtshinweise sind in diesem Repository enthalten.
