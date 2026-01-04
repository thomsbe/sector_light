# Sector Light Controller

Der **Sector Light Controller** ist eine intelligente Lichtsteuerung für Home Assistant, die Sektoren (Bereiche) basierend auf Anwesenheit verwaltet. Er wechselt Szenen dynamisch je nach Kontext (z.B. Tageszeit oder Helligkeit) und stellt den vorherigen Zustand der Geräte originalgetreu wieder her, sobald der Bereich verlassen wird.

## Funktionsweise & Einstellungen

Hier findest Du eine detaillierte Erklärung der Konfigurationsmöglichkeiten:

### 1. Trigger (Bewegungs- & Präsenzsensoren)
Hier trägst Du alle Sensoren ein, die erkennen sollen, ob jemand im Sektor ist.
*   **Was passiert?** Sobald einer dieser Sensoren auf `an` (on) geht, wird der Sektor aktiv.
*   **Unterschied Präsenz/Bewegung:** Ein einfacher Bewegungsmelder wird nach kurzer Zeit wieder `aus`. Ein Präsenzmelder (wie der Aqara FP2) bleibt `an`, solange Du im Raum bist. Der Sektor bleibt aktiv, solange mindestens ein Trigger `an` meldet.

### 2. Ziel-Entitäten (Lampen & Geräte) - WICHTIG!
Hier solltest Du alle Lampen und Geräte eintragen, die durch die Szenen in diesem Sektor gesteuert werden.
*   **Muss ich das extra eintragen?** Ja, aus einem wichtigen Grund: **Snapshot & Restore**.
*   **Warum?** Bevor der Sektor eine Szene aktiviert, macht er ein "Foto" (Snapshot) vom aktuellen Zustand genau dieser Geräte. Wenn Du den Sektor verlässt und die Zeit abläuft, stellt der Controller genau diesen Zustand wieder her. 
*   **Vorteil:** Wenn Du eine Lampe manuell hell gedreht hast, wird sie nach der Automatik wieder auf genau diese Helligkeit zurückgesetzt, statt einfach nur auszugehen.

### 3. Bedingungen (Blockier-Boolean / Blocker)
Dies sind "Türsteher" für Deinen Sektor.
*   **Wie nutze ich das?** Trage hier z.B. einen `input_boolean` (Helfer) ein. Wenn dieser Helfer auf `aus` steht, wird der Sektor **niemals** aktiv, egal wie viel Bewegung erkannt wird.
*   **Anwendungsfall:** Ein "Automatik Aus" Schalter im Dashboard. Nur wenn dieser Schalter `an` ist, arbeitet der Sector Light Controller.

### 4. Kontext-Sensor & Mapping
Dies ist das Herzstück der intelligenten Steuerung.
*   **Kontext-Sensor:** Meistens der `Daylight Phase` Sensor. Er liefert Zustände wie `DAY`, `NIGHT` oder `DUSK`.
*   **Mapping:** Hier sagst Du: "Wenn es `DAY` ist, aktiviere Szene `schreibtisch_tags`. Wenn es `NIGHT` ist, aktiviere `schreibtisch_nacht`."
*   **Dynamik:** Ändert sich der Kontext (z.B. von DUSK auf NIGHT), während Du noch am Schreibtisch sitzt, wechselt der Controller automatisch die Szene für Dich.

### 5. Ausschaltverzögerung (Off-Delay)
Die Zeit in Sekunden, die gewartet wird, nachdem der **letzte** Triggersensor auf `aus` gegangen ist.
*   Hilft bei einfachen Bewegungsmeldern, damit das Licht nicht sofort ausgeht, wenn Du Dich mal kurz nicht bewegst.

## Beispiel-Setup: Schreibtisch
1.  **Trigger**: FP2 Präsenzsensor (Zone Schreibtisch).
2.  **Ziel-Entitäten**: Schreibtischlampe, Monitor-Lightbar, LED-Streifen hinterm Tisch.
3.  **Bedingung**: `input_boolean.anwesenheit_thomas` (Sektor arbeitet nur, wenn ich überhaupt zuhause bin).
4.  **Kontext**: `sensor.daylight_phase`.
5.  **Mapping**:
    *   `DAY` -> `scene.schreibtisch_hell`
    *   `NIGHT` -> `scene.schreibtisch_warm_gedimmt`
    *   `default` -> `scene.schreibtisch_standard`

## Fehlersuche & Debugging

Die Integration bietet einen Service an, um den aktuellen Status eines Sektors im Detail zu prüfen. Dies ist nützlich, wenn das Licht nicht wie erwartet an- oder ausgeht.

### Service: `sector_light.debug`

Dieser Service gibt ein JSON-Objekt zurück (sichtbar in den Home Assistant Entwicklerwerkzeugen unter "Dienste"), das folgende Informationen enthält:

- **is_active**: Ist der Sektor gerade aktiv (Licht an)?
- **any_trigger_active**: Meldet gerade einer der Sensoren Bewegung?
- **conditions_met**: Sind alle Zusatzbedingungen (z.B. Schalter oder Anwesenheit) erfüllt?
- **context_state**: Welchen Zustand hat der Kontext-Sensor (z.B. `DAY`, `NIGHT`) gerade?
- **expected_scene**: Welche Szene sollte laut Mapping gerade aktiv sein?
- **trigger_states / condition_states**: Einzelaufschlüsselung der Zustände aller beteiligten Sensoren.

---

## Installation via HACS
Kopiere den Ordner `sector_light` in Deinen `custom_components` Ordner und starte Home Assistant neu. Danach kannst Du die Integration über die Benutzeroberfläche hinzufügen.

---
Viel Spaß mit Deiner intelligenten Lichtsteuerung! 💡✨🧭
