# Teleprompter — CLAUDE.md

## Přehled projektu

Webový teleprompter jako **single HTML file** s vestavěným Speech-to-Text (Web Speech API). Určeno pro Chromium-based prohlížeče (Chrome, Edge). Celá aplikace běží client-side, žádný backend.

**Spouštění:** Vyžaduje HTTP server (ne `file://` — Chrome blokuje Web Speech API na `file://` protokolu).
```bash
python -m http.server 8080
# → http://localhost:8080/teleprompter.html
```

## Architektura

Jeden soubor `teleprompter.html` obsahuje vše — HTML + CSS + JS. Žádné build tooly, žádné dependencies, žádné npm.

### Stav aplikace

Centrální `state` objekt drží veškerý stav:

```
state = {
  text            — raw text ze scriptu (se syntax pro hinty a cue pointy)
  isPlaying       — play/pause stav
  isEditing       — editor mode
  isMicOn         — mikrofon aktivní
  isMirrored      — horizontální zrcadlení
  speed           — rychlost auto-scrollu (0.5–8)
  fontSize        — velikost písma prompteru (1–6 rem)
  focusPercent    — pozice focus line (0.1–0.85, default 0.38)
  mode            — 'manual' | 'auto' | 'voice' | 'tracking'

  // Word tracking (STT → prompter)
  words[]         — normalizovaná slova skriptu (lowercase, bez diakritiky/interpunkce)
  wordIsHint[]    — bool[] paralelní k words[], true = hint slovo (přeskočit v matchingu)
  spokenIndex     — aktuální pozice zvýraznění (max z confirmed/tentative)
  confirmedIndex  — zamčená pozice z finálních STT výsledků
  tentativeIndex  — spekulativní pozice z interim STT výsledků

  // Off-script detekce
  missCount       — počet po sobě jdoucích FINÁLNÍCH výsledků s 0 matchy
  isOffScript     — true = mimo skript badge je viditelný

  // STT
  sttLang         — BCP-47 kód jazyka ('cs-CZ', 'en-US', ...)
  recognition     — instance SpeechRecognition
  sttTranscript   — kumulativní přepis (finální výsledky)
  sttInterim      — aktuální interim přepis

  // Cue pointy
  cues[]          — [{index: number, label: string}]
  currentCue      — index aktuálního cue

  // Timer
  timerRunning, timerStart, timerElapsed, timerInterval
}
```

### Klíčové funkce

| Funkce | Účel |
|--------|------|
| `renderText()` | Parsuje raw text → HTML se `<span class="word">`, hinty, cue markery. Plní `state.words[]` a `state.cues[]`. |
| `matchSpokenWords(transcript, isFinal)` | Porovnává STT výstup proti `state.words[]`. Dvouúrovňový tracking: confirmed (finální) + tentative (interim). |
| `jumpToWord(idx)` | Přeskok na slovo — resetuje confirmed/tentative/missCount. |
| `jumpToCue(cueIdx)` | Navigace na cue point. |
| `updateHighlights()` | Aktualizuje CSS třídy `.spoken` / `.current` na word spanech. |
| `scrollToCurrentWord()` | Scrolluje prompter tak, aby `.word.current` bylo na focus line. Anti-jitter: ignoruje diff < 20px. |
| `normalizeWord(str)` | Lowercase + strip interpunkce. Zachovává českou diakritiku. |
| `levenshtein(a, b)` | Standardní edit distance pro fuzzy matching. |
| `startSTT()` | Inicializuje Web Speech API s `continuous: true, interimResults: true`. |
| `toggleMic()` | Zapne/vypne STT panel + audio vizualizaci. |

### Script syntax

```
Normální text se zobrazí a matchuje proti STT.

[pauza — nadechni se]     ← Inline hint: zobrazí se oranžově kurzívou, STT ho ignoruje
[podívej se do kamery]    ← Další hint

{{CUE: Úvod}}             ← Cue point: vizuální marker + navigace Home/End/tlačítky
{{CUE: Hlavní část}}      ← Cue pointy se zobrazují jako oranžové lišty
```

### Režimy scrollování

- **Manuální** — žádný auto-scroll, jen ruční ovládání
- **Auto-scroll** — konstantní rychlost (slider), pozastaví se na 2s při ručním scrollu
- **Voice-scroll** — scrolluje jen když mluvíte (detekce přes STT interim/final eventy), zastaví se po 800ms ticha
- **Word tracking** — sleduje řeč a zvýrazňuje slova, scrolluje k aktuálnímu slovu

### Off-script detekce

Spustí se když **3+ po sobě jdoucích finálních STT výsledků** nemají žádný match. Interim výsledky off-script nikdy nespustí (volají se příliš často). Badge "Mimo skript" zmizí jakmile se najde jakýkoliv match (i interim).

### Word matching algoritmus

1. Hledá od `confirmedIndex + 1` dopředu v okně 25 slov
2. Přeskakuje hint slova (`wordIsHint[i] === true`)
3. Match: exact nebo Levenshtein ≤ 1 (nebo ≤ 2 pro slova delší než 4 znaky)
4. Finální výsledek → zamkne `confirmedIndex` (nikdy se nevrací)
5. Interim výsledek → posune `tentativeIndex` jen dopředu

## Klávesové zkratky

| Klávesa | Akce |
|---------|------|
| `Space` | Play / Pauza |
| `←` `→` | Skok ±5 slov |
| `↑` `↓` | Skok ±15 slov |
| `Home` / `End` | Předchozí / další cue point |
| `Backspace` | Reset timeru |
| `Escape` | Opustit fullscreen |

## UI elementy

- **Header:** logo, mode select, language select, edit/mic/play/fullscreen tlačítka
- **Prompter:** text s word spany, focus line (přetahovatelná myší), gradient overlays, off-script badge
- **STT panel:** vpravo, zobrazí se při zapnutí mikrofonu (split layout 1fr / 340px)
- **Footer:** speed slider, font size +/−, mirror toggle, cue navigace, timer, word count

## Styling

- Dark theme: `--bg: #0a0a0f`, accent `--accent: #00e5a0` (zelená)
- Fonty: **Outfit** (UI), **JetBrains Mono** (mono prvky, STT panel, timer)
- CSS variables pro konzistentní theming
- Responzivní: na mobilech se STT panel přesouvá pod prompter, skryjí se labely tlačítek

## Známá omezení a TODO

### Omezení
- Web Speech API funguje jen v Chromium (Chrome, Edge). Firefox/Safari nepodporuje.
- Vyžaduje HTTP/HTTPS server — nefunguje z `file://` protokolu
- STT vyžaduje internetové připojení (Google cloud recognition), offline nefunguje
- `normalizeWord()` strip diakritiku jen pro matching — mohlo by způsobit false negatives u jazyků s hodně diakritikou

### Možná vylepšení
- [ ] LocalStorage / IndexedDB persistence skriptů
- [ ] Import/export skriptů (.txt, .docx, .pptx notes)
- [ ] Remote control (WebSocket — druhé zařízení ovládá prompter)
- [ ] Vertikální mirror (kromě horizontálního)
- [ ] Konfigurovatelné barvy / themes (light mode)
- [ ] OpenDyslexic font option
- [ ] Progress bar (% přečteného textu)
- [ ] Countdown timer (cílový čas místo stopek)
- [ ] Zvukový/vizuální alert při dosažení cue pointu
- [ ] Rich text formátování v editoru (bold, barvy)
- [ ] Offline STT fallback (Whisper.js / on-device)
- [ ] PWA manifest + service worker pro offline shell
- [ ] Foot pedal / gamepad / Bluetooth remote support (Gamepad API)
- [ ] Vylepšit matching: n-gram based místo per-word Levenshtein
- [ ] Director mode (remote live editing skriptu přes WebSocket)

## Konvence pro vývoj

- Vše v jednom souboru `teleprompter.html` — nerozdělovat na separátní CSS/JS soubory
- State management: prostý `state` objekt, žádný framework
- Přidávání features: přidat stav do `state`, logiku do nové sekce s `// ═══════════` komentářem
- DOM elementy: přístup přes `const $ = id => document.getElementById(id)`
- Testovat vždy přes `python -m http.server 8080`, ne přes `file://`
- Primární jazyk UI: čeština, ale kód a komentáře v angličtině
