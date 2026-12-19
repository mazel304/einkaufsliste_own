# Einkaufsliste eigene Version

Eine eigenständige Home-Assistant-Integration für eine gemeinsame Einkaufsliste mit Rezepten und Offline-App. Sie verwendet die eigene Domain `einkaufsliste_own` und einen getrennten Datenspeicher.

## Installation

1. In HACS dieses Repository als **Integration** hinzufügen und herunterladen.
2. Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** die **Einkaufsliste eigene Version** hinzufügen.
4. Im Dashboard die Karte **Einkaufsliste eigene Version** hinzufügen. Der YAML-Kartentyp ist:

```yaml
type: custom:einkaufsliste-own-card
```

Die zufällige Wochenplanung für Rezepte ist eine Ergänzung dieser Version. Sie setzt bis zu sieben zufällig ausgewählte Rezepte auf „Diese Woche“.

Die Version basiert auf der [offiziellen Einkaufsliste](https://github.com/misterm2310/einkaufslisten-card). Die Lizenz und der ursprüngliche Lizenzhinweis bleiben im Repository erhalten.
