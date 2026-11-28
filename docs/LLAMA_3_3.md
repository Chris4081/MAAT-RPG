# Llama 3.3 70B Instruct · English / Deutsch

## English

MAAT RPG supports **Llama 3.3 70B Instruct GGUF** through its existing
hardware-selected GGUF adapters. On Apple Silicon, **Auto** uses a Metal-enabled
runtime with GPU offload and Flash Attention. The default context stays at
**20,000 tokens**, and the existing memory check still applies.

### Download and select the model

The **Q4_K_M** file from
[bartowski/Llama-3.3-70B-Instruct-GGUF](https://huggingface.co/bartowski/Llama-3.3-70B-Instruct-GGUF)
was tested on an **M1 Max with 64 GB RAM**. It is about **42.52 GB**. With the
[Hugging Face CLI](https://huggingface.co/docs/huggingface_hub/guides/cli) installed,
download this one file to a folder of your choice. For example, on macOS:

```bash
hf download bartowski/Llama-3.3-70B-Instruct-GGUF \
  Llama-3.3-70B-Instruct-Q4_K_M.gguf \
  --local-dir "$HOME/Library/Application Support/MAAT-RPG/models"
```

On Linux, the same command can use `--local-dir "$HOME/Models/MAAT-RPG"` instead.
Keep model files outside the repository. After the download finishes, open
**AI & Models → Choose model from file** and select the GGUF. On the tested Mac,
use **Auto** and **20,000** context tokens; close other large models first.
This quantization is one complete GGUF. The RPG memory check currently requires
single-file models rather than split GGUFs.

Model weights are downloaded separately and retain their own license. No
weights or third-party replacement chat template are included in this repository.

### Memory and conversation behavior

For this 70B model at 20,000 tokens, the conservative RPG calculation estimates
about **56 GiB**, including loading buffers and a 20% margin. The FP16 KV cache
alone accounts for about **6.1 GiB**. This is an estimate, not measured runtime
usage; other applications and the operating system also need memory. More
context needs more RAM. Compatibility on another Intel/AMD or ARM machine does
not guarantee that its memory or performance is sufficient for 70B.

The adapter uses the GGUF's embedded chat template. Llama 3 stop-token IDs are
resolved from its vocabulary, so replies stop at turn boundaries rather than
continuing into a simulated next speaker. Missing templates or templates that
discard the system prompt produce an error. Reply language, memories, direct
streaming and Esc cancellation use the existing RPG paths. Llama keeps its
existing exclusion of additional game/battle context.

### Tested configuration

A development test on **27 November 2026** used the real RPG worker and
Llama 3.3 70B Instruct Q4_K_M on an M1 Max with 64 GiB, Metal, Flash Attention,
8 generation threads and 20,000 context tokens. Loading took **35 seconds**.
The first German answer began after **28 seconds**; an explicitly requested
English follow-up began after **21 seconds**. Both replies arrived incrementally,
the follow-up recalled the previous test word, and unloading completed cleanly.
These two short chats are not a long-session benchmark or a speed guarantee.
The test observed the actual worker-to-GUI text stream, without a visible game
window. The same adapter changes are included in this source edition.

Regression coverage is in `tests/test_llama33.py` and runs with the source checks
on GitHub. Those tests use synthetic metadata and controlled model output;
they do not download or allocate a 70B model.

## Deutsch

MAAT RPG unterstützt **Llama 3.3 70B Instruct als GGUF** über die bestehenden,
passend zur Hardware ausgewählten Adapter. Auf Apple Silicon nutzt **Auto**
eine Metal-fähige Laufzeit mit GPU-Offload und Flash Attention. Der
Standardkontext bleibt **20.000 Tokens**; die Speicherprüfung bleibt aktiv.

### Modell herunterladen und auswählen

Die oben verlinkte **Q4_K_M-Datei von bartowski** wurde auf einem **M1 Max mit
64 GB RAM** getestet. Sie ist etwa **42,52 GB** groß. Der Downloadbefehl oben lädt
genau diese vollständige GGUF in den macOS-Modellordner. Unter Linux kannst du
stattdessen `--local-dir "$HOME/Models/MAAT-RPG"` verwenden. Voraussetzung ist
das installierte Hugging-Face-CLI; Modelle außerhalb des Repositorys ablegen.

Nach abgeschlossenem Download im Spiel **KI & Modelle → Modell aus Pfad wählen**
öffnen und die GGUF auswählen. Auf dem getesteten Mac zunächst **Auto** und
**20.000 Tokens** verwenden; andere große Modelle vorher schließen. Diese
Quantisierung benötigt keine Teilstücke. Die RPG-Speicherprüfung unterstützt
derzeit vollständige Einzeldateien, keine geteilten GGUFs.

Modellgewichte werden separat heruntergeladen und behalten ihre eigene Lizenz.
Dieses Repository enthält weder die Gewichte noch eine fremde Ersatz-Chatvorlage.

### Speicher und Gesprächsverhalten

Die konservative RPG-Schätzung liegt für dieses 70B-Modell bei 20.000 Tokens
einschließlich Ladepuffern und 20 % Reserve bei ungefähr **56 GiB**. Der
FP16-KV-Cache allein benötigt etwa **6,1 GiB**. Das ist eine Berechnung, keine
Messung des laufenden Modells. Andere Programme und das Betriebssystem benötigen
ebenfalls RAM. Mehr Kontext erhöht den Bedarf. Die Adapter-Kompatibilität sagt
nicht aus, ob ein anderes Intel-/AMD- oder ARM-Gerät genügend Speicher und
Leistung für 70B hat.

Die eingebettete Chatvorlage bleibt maßgeblich. Der Adapter liest die IDs der
Llama-3-Steuerzeichen aus dem Modell und beendet Antworten an der passenden
Stelle, statt weitere Sprecher zu erzeugen. Fehlende Vorlagen oder ein
verlorener Systemprompt führen zu einer Fehlermeldung. Sprache, Erinnerungen,
Streaming und Esc-Abbruch nutzen die bisherigen RPG-Funktionen. Llama erhält
weiterhin keinen zusätzlichen Spiel-/Kampfkontext.

### Getestete Konfiguration

Beim Entwicklungstest am **27. November 2026** lief die echte Q4_K_M-Datei im
RPG-Spielprozess auf einem M1 Max mit 64 GiB: Metal, Flash Attention,
8 Antwortthreads und 20.000 Tokens Kontext. Das Laden dauerte **35 Sekunden**.
Die erste deutsche Antwort begann nach **28 Sekunden**, die ausdrücklich
gewünschte englische Anschlussantwort nach **21 Sekunden**. Beide Antworten
wurden stückweise ausgegeben; das vorherige Testwort blieb im Verlauf erhalten.
Das Modell wurde sauber entladen. Zwei kurze Chats sind kein Langzeittest und
keine allgemeine Geschwindigkeitsgarantie. Geprüft wurde die echte Textausgabe
an die GUI-Schnittstelle, ohne sichtbares Spielfenster. Die gleichen
Adapteränderungen sind in dieser Quellcode-Ausgabe enthalten.

`tests/test_llama33.py` wird in den GitHub-Quellcodeprüfungen mit ausgeführt.
Diese Regressionstests verwenden künstliche Metadaten und kontrollierte
Modellausgaben; sie laden kein 70B-Modell herunter oder in den Arbeitsspeicher.

## References / Quellen

- [Meta: model card](https://github.com/meta-llama/llama-models/blob/main/models/llama3_3/MODEL_CARD.md)
- [Meta: message format](https://github.com/meta-llama/llama-models/blob/main/models/llama3_3/prompt_format.md)
- [Q4_K_M file](https://huggingface.co/bartowski/Llama-3.3-70B-Instruct-GGUF/blob/main/Llama-3.3-70B-Instruct-Q4_K_M.gguf)
