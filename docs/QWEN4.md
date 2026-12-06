# Qwen 4 in MAAT RPG

[Deutsch](#deutsch) · [English](#english)

## Deutsch

Qwen 4 kann Maatis im lokalen Textchat übernehmen. Antworten erscheinen während
der Erzeugung im Chat; Systemprompt, Gesprächsverlauf, Erinnerungen und die
ausgewählte Spielsprache werden weiterhin vom RPG verwaltet. Bild-, Video- und
Tool-Funktionen des Modells sind hier nicht eingebunden.

### Einmal einrichten

1. Beende das Spiel und entlade große Modelle in anderen KI-Programmen.
2. **macOS:** Öffne `Setup Qwen4.command` im Spielordner per Doppelklick.
   Alternativ im Terminal in diesem Ordner: `bash "Setup Qwen4.command"`.
3. **Linux:** Öffne ein Terminal im Spielordner und starte
   `bash "Setup Qwen4.sh"`.
4. Die Einrichtung prüft die normale Spielumgebung und baut zusätzlich die
   Qwen-4-Laufzeit für diesen Rechner. Beim ersten Mal braucht sie Internet,
   Build-Werkzeuge und einige Minuten Zeit. Apple kann die Installation der
   Command Line Tools anbieten; unter Linux können Systempakete nötig sein.
5. Danach startet das Spiel. Später verwendest du wieder `Start GUI.command`
   bzw. `Start Linux.sh`. Die Einrichtung ist kein täglicher Startschritt.

Modelle werden nicht automatisch heruntergeladen. Spielstände, Profilnamen und
die bisherige Modellauswahl bleiben erhalten. Die Laufzeit wird pro Spielkopie
unter `.runtime/qwen4/` erzeugt; sie gehört nicht ins GitHub-Repository und muss
auf einem anderen Rechner passend zu dessen Hardware neu gebaut werden.

### Modell auswählen

Öffne im Spiel **KI-Modelle → Modell aus Pfad wählen** und wähle deine GGUF-Datei.
Es gibt keinen zusätzlichen Adapter, den du von Hand einstellen musst:
Qwen 4 wird anhand der GGUF-Metadaten erkannt.

Bei einem aufgeteilten Download müssen **alle Teile unverändert im selben
Ordner** liegen. Beispiel:

```text
Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf
Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf
```

Wähle am besten Teil `00001`. Auch die Auswahl von Teil `00002` wird auf den
ersten Teil zurückgeführt. Du musst nichts zusammenfügen. Fehlende Teile oder
widersprüchliche Teilnummern werden vor dem Laden gemeldet. Die Speicherprüfung
zählt die Größe **aller** Teile, nicht nur die angeklickte Datei.

### Einstellungen und Arbeitsweise

- **Kontext:** weiterhin standardmäßig **20.000 Tokens**, im vorhandenen Menü
  bis **100.000** einstellbar. Mehr Kontext braucht mehr Speicher und Rechenzeit.
- **Hardware:** Apple Silicon nutzt Metal; der Intel/AMD-Adapter arbeitet mit
  der CPU. Auto- und manuelle Einstellungen für Threads, Batches, mmap und
  GPU-Auslagerung werden an die neue Laufzeit übergeben. Intel bleibt beim
  CPU-Betrieb. Linux ARM wird ebenfalls beim Bau erkannt.
- **Thinking:** Qwens eigener Denkmodus ist standardmäßig **aus** (`off`).
  Der bestehende Modell-Thinking-Schalter aktiviert `high`. **MAAT Thinking**
  ist ein eigenes RPG-Plugin und bleibt von diesem Modellschalter getrennt.
- **Sprache und Erinnerungen:** Es gelten weiterhin Spielsprache,
  ausdrückliche Sprachwünsche sowie deine Verlauf- und Memory-Einstellungen.
  Interne Denktexte werden nicht als zusätzliche Gesprächshistorie angehängt.
- **Esc:** bricht die Erzeugung ab; die bestehende Regel für abgebrochene
  Chatnachrichten bleibt erhalten. Du kannst danach weiterchatten.
- **Beenden/Modellwechsel:** das RPG beendet seinen Qwen-Prozess und gibt dessen
  Modellspeicher frei. Auch ein unerwartetes Ende des RPG-Workers schließt den
  zugehörigen nativen Prozess über dessen Besitzerprozess.

Qwen 4 benötigt eine neuere native llama.cpp-Version als die bisherige
Python-Bibliothek des Spiels. Deshalb startet das RPG dafür automatisch einen
eigenen, lokal gebundenen Prozess auf `127.0.0.1`, mit zufälligem Port und
Zugriffsschlüssel. Die Unterhaltung geht nicht an einen Cloud-Dienst. Andere
Modellfamilien behalten ihre bisherige Python-Laufzeit.

### Speicher und Fehlerbehebung

Die hier geprüfte **Qwen4-35B-A3B UD-Q4_K_XL** besteht aus rund **36,24 GB**
Modelldateien. Kontext, Arbeitsbereiche und Betriebssystem brauchen zusätzlich
RAM. „A3B“ bedeutet aktive Modellparameter pro Token; es bedeutet nicht, dass
das gesamte Modell nur so viel RAM wie ein gewöhnliches 3B-Modell benötigt.

Ein M1 Max mit 64 GB RAM wurde für den Entwicklungstest verwendet. Das ist
keine Zusage, dass diese Quantisierung auf einem 16-GB-Intel-Mac sinnvoll läuft.
Lade nicht gleichzeitig ein weiteres großes Modell und verkleinere bei knappem
Speicher den Kontext oder wähle eine passende kleinere Modellvariante.

| Meldung / Verhalten | Was hilft |
| --- | --- |
| „Qwen 4 benötigt seine native Laufzeit“ | `Setup Qwen4.command` bzw. `Setup Qwen4.sh` in genau dieser Spielkopie ausführen. |
| Fehlender GGUF-Teil | Download vervollständigen; alle Originaldateinamen im selben Ordner behalten. |
| Laden schlägt fehl | Den angezeigten nativen Logpfad prüfen; RAM, Dateivollständigkeit und Einrichtung kontrollieren. |
| Erste Antwort dauert länger | Beim ersten Start werden Modellseiten und GPU-Kernels vorbereitet; folgende Antworten können schneller sein. |
| Rechner wird langsam | Andere große Modelle entladen; Kontext reduzieren. Die Speicherabschätzung ist keine Garantie gegen Speicherdruck. |

## English

Qwen 4 can power Maatis' local text chat. Replies stream as they are generated;
the RPG continues to manage the system prompt, conversation history, memories
and game language. Image, video and tool execution are not integrated here.

### One-time setup

1. Close the game and unload large models in other AI applications.
2. **macOS:** double-click `Setup Qwen4.command` in the game folder, or run
   `bash "Setup Qwen4.command"` from a terminal in that folder.
3. **Linux:** run `bash "Setup Qwen4.sh"` from the game folder.
4. Setup checks the regular game environment and builds an additional native
   Qwen 4 runtime for your computer. The first build needs internet access,
   compiler tools and several minutes. Follow Apple's Command Line Tools
   installer or the Linux system-package instructions if prompted.
5. Afterwards, use the usual `Start GUI.command` or `Start Linux.sh`.

Setup does not download model weights or change your saved games and selected
model. Each game copy stores its generated runtime in `.runtime/qwen4/`.
Do not commit that directory or reuse a CPU-specific build on another computer;
run setup there instead.

### Select a model

Open **AI models → Choose model from path** and select your GGUF. Recognition is
automatic from its metadata; no additional adapter selection is necessary.
For split GGUFs, keep every part in the same folder with its original filename.
Choose `…-00001-of-00002.gguf`. Selecting the second part also resolves to the
first one. No manual merging is needed. The game validates the part sequence
and includes every part in its memory estimate before loading.

### Settings

- Context remains **20,000 tokens by default**, configurable up to **100,000**.
- Apple Silicon uses Metal. Intel/AMD uses the CPU adapter; Linux ARM is also
  recognized during the build. Automatic/manual thread, batch, mmap and offload
  settings remain available. Intel stays CPU-only.
- The model's own thinking mode defaults to **off**. Enabling the existing
  model-thinking switch selects **high** reasoning effort. **MAAT Thinking**
  remains a separate RPG plugin.
- Game-language preferences, explicit language requests, history limits and
  memory settings continue to apply. Internal reasoning is not added as extra
  conversation history.
- **Esc** cancels generation under the RPG's existing cancelled-turn rules.
  Quitting or changing models releases the native model process. Its supervisor
  also shuts it down if the owning RPG worker exits unexpectedly.

Qwen 4 uses a separate, pinned llama.cpp process because the game's existing
Python binding does not fully support the new tokenizer. It binds only to
`127.0.0.1`, uses a random port and access key, and sends no chat to a cloud
service. Other model families retain their existing Python runtime.

### Memory and troubleshooting

The tested **Qwen4-35B-A3B UD-Q4_K_XL** has approximately **36.24 GB** of model
files, plus runtime/context/OS memory. “A3B” describes active parameters per
token, not the total model's RAM requirement. Development inference was checked
on an **M1 Max with 64 GB RAM**; this does not establish suitability for a
16-GB Intel Mac or performance on Linux/Intel hardware.

If the native runtime is missing, run the Qwen setup in that game copy. If a
part is missing, complete the download without renaming individual parts. Load
failures report a native log path. For memory pressure, unload other models and
reduce context or choose a smaller suitable quantization. Memory estimates
cannot guarantee that a computer will never experience memory pressure.

### Sources / Quellen

- [Official Qwen 4 model card](https://huggingface.co/Qwen/Qwen4-35B-A3B)
- [Pinned llama.cpp source](https://github.com/ggml-org/llama.cpp/tree/d8c5a344f5c090eb2bbccdf43659911ca369a850)
- [llama.cpp MIT license](https://github.com/ggml-org/llama.cpp/blob/d8c5a344f5c090eb2bbccdf43659911ca369a850/LICENSE)

The installer downloads this pinned source and checks its SHA-256 before building.
Model weights are supplied separately and keep their own license.
