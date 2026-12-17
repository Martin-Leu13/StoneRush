# StoneRush online: Supabase einrichten

Dauer: ungefähr 15 Minuten. Kosten: keine (kostenloser Plan, ohne Kreditkarte).

## Worum geht es?

In StoneRush kann man eigene Level bauen, veröffentlichen, liken und anderen Spielern folgen
(„CUSTOM LEVELS“). Im Moment bleibt das auf dem eigenen Gerät. Damit alle Spieler die Level von
allen sehen, braucht das Spiel einen kleinen Online-Speicher. Dafür nehmen wir **Supabase**.

Das Konto sollte ein Erwachsener anlegen, denn es läuft auf seine E-Mail-Adresse.

**Was online gespeichert wird:**
- Spielernamen aus dem Spiel (höchstens 10 Zeichen, nur A–Z, 0–9, Leerzeichen und Strich)
- Skin und Dash-Spur
- die veröffentlichten Level
- Likes und wer wem folgt

**Was nicht gespeichert wird:** keine E-Mail-Adressen der Spieler, keine echten Namen und keine
Passwörter. Jedes Gerät meldet sich ohne Konto an. Supabase gibt ihm dafür automatisch eine
unsichtbare Kennung.

**Wichtig für Kinder:** Spielernamen und Levelnamen kann jeder sehen. Bitte keine echten Vor- und
Nachnamen als Spielernamen verwenden.

## Schritt 1: Konto anlegen

1. <https://supabase.com> öffnen und auf **Start your project** klicken.
2. Mit E-Mail-Adresse oder GitHub-Konto registrieren und die E-Mail bestätigen.

## Schritt 2: Projekt anlegen

1. **New project** klicken und diese Angaben machen:
   - **Name:** `stonerush`
   - **Database Password:** am besten mit **Generate a password** erzeugen lassen. Speichert es
     sicher, z. B. im Passwort-Manager. Gebt es niemandem weiter, auch nicht an Claude. Das Spiel
     braucht es nicht.
   - **Region:** *Central EU (Frankfurt)*
   - **Plan:** *Free*
2. **Create new project** klicken und 1–2 Minuten warten, bis das Projekt fertig ist.

## Schritt 3: Datenbank einrichten

1. Links im Menü **SQL Editor** öffnen und **New query** wählen.
2. Die Datei `supabase_setup.sql` aus dem StoneRush-Ordner öffnen (z. B. mit dem Editor). Den
   **gesamten Inhalt** kopieren und in das leere Feld einfügen.
3. **Run** klicken. Fragt Supabase nach, ob ihr die Abfrage wirklich ausführen wollt, bestätigt
   das. Das Skript räumt nur eigene, alte Regeln weg, falls ihr es zweimal ausführt.
4. Unten sollte **Success. No rows returned** stehen.
5. Zur Kontrolle links **Table Editor** öffnen. Dort stehen jetzt die vier Tabellen `players`,
   `levels`, `likes` und `follows`.
6. Habt ihr die Datenbank schon früher eingerichtet? Dann macht Schritt 3 nach einem Update des
   Spiels einfach nochmal (z. B. für Welt 5, Welt 6 und Level bis 2000 Blöcke). Gespeicherte Spieler und
   Level bleiben dabei erhalten.

## Schritt 4: Anmeldung ohne E-Mail erlauben

1. Links auf **Authentication** gehen.
2. Dort **Sign In / Providers** öffnen. Der Menüpunkt kann auch etwas anders heißen.
3. **Allow anonymous sign-ins** einschalten und speichern.

## Schritt 5: Zwei Angaben an Claude geben

Diese zwei Werte braucht das Spiel. Sie sind dafür gedacht, im Spiel zu stehen. Jeder darf sie
sehen, denn die Regeln aus Schritt 3 schützen die Daten.

1. Die **Project URL**, z. B. `https://abcdefghijklmnop.supabase.co`. Ihr findet sie unter
   **Project Settings → Data API** oder ganz oben auf der Projekt-Startseite.
2. Den **Publishable key**. Er beginnt mit `sb_publishable_...` und steht unter
   **Project Settings → API Keys**. Bei älteren Projekten heißt er **anon public**.

**Diese drei Dinge niemals weitergeben:**
- das Datenbank-Passwort
- den **Secret key** (`sb_secret_...`)
- den **service_role**-Schlüssel

Wer diese hat, kann alles in der Datenbank ändern und löschen.

## Gut zu wissen

- **Pause:** Wird das Projekt eine Woche lang nicht benutzt, pausiert Supabase es im kostenlosen
  Plan. Im Dashboard weckt ihr es mit **Restore project** wieder auf. Daten gehen dabei nicht
  verloren.
- **Aufräumen:** Im **Table Editor** könnt ihr unpassende Level oder Spieler löschen. Dazu die
  Zeile anhaken und löschen.
  - Löscht ihr einen Spieler in `players`, verschwinden auch seine Level, Likes und Folgen.
- **Grenzen gegen Spam:** Ein Gerät kann höchstens 8 Spieler anlegen. Ein Spieler kann höchstens
  100 Level veröffentlichen.
- **Wie es weitergeht:** Sobald Claude die zwei Angaben aus Schritt 5 hat, baut es den
  Online-Speicher ins Spiel ein und testet ihn. Entwürfe, die noch nicht veröffentlicht sind,
  bleiben weiter nur auf dem eigenen Gerät.
