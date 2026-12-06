# Llama 4 Scout · English / Deutsch

## English

MAAT RPG supports **Llama 4 Scout Instruct GGUF** for local text chat,
including streamed replies and the model's own chat format. On Apple Silicon,
**Auto** selects Metal acceleration when the installed backend supports it.
The default context remains **20,000 tokens**.

### Choose your model

The tested file is **Llama-4-Scout-17B-16E-Instruct.i1-IQ3_XS.gguf** from
[mradermacher's Scout GGUF collection](https://huggingface.co/mradermacher/Llama-4-Scout-17B-16E-Instruct-i1-GGUF).
It is about **44.3 GB** and was tested on an **M1 Max with 64 GB RAM**.
The game, context cache and operating system need additional memory beyond
the file size. This is a large model even though only some experts are active
for each token.

1. Download the complete single-file GGUF and keep it outside the repository.
2. Open **AI & Models → Choose model from file** and select the GGUF.
3. On the tested 64 GB Mac, choose **Auto** and **20,000** context tokens.
4. Load the model, then return to the chat. Close other large loaded models
   before loading Scout.

The RPG accepts single-file GGUFs and complete sets of split GGUFs kept in one folder.
Its source setup uses **llama-cpp-python 0.3.34**; the native library must support
the `llama4` architecture. An older library may need updating through the
[platform setup instructions](../SETUP.md). The memory check remains active;
other computers may need a smaller model or context.

### Chat, memories and language

The adapter uses the GGUF's embedded template and Llama 4's own turn endings.
System instructions, conversation history and memories are preserved, while
the existing Llama policy keeps additional game/battle-state context out of
the model prompt. Super Memory supplies up to **three** recalled memories;
Offline Wikipedia uses the smaller Llama excerpt budget.

The game language controls the default reply language, and explicit requests
to switch languages remain possible. The integration is for **text chat**;
image input and tool execution are not included.

### Tested in MAAT RPG

On **28 November 2026**, the real RPG worker loaded this IQ3_XS file with Metal
at both 8,192 and 20,000 context tokens. German and explicitly requested
English replies arrived incrementally, the second turn recalled a test word
from the first, and both test processes unloaded normally. Subsequent playtesting
by the project owner also confirmed working streaming on this M1 Max.

These were short conversations, not a fully occupied 20,000-token history or
a long-session benchmark. Real Scout inference on Intel/AMD or Linux has not
been verified here. Automated adapter tests cover both GGUF routes without
downloading model weights.

## Deutsch

MAAT RPG unterstützt **Llama 4 Scout Instruct als GGUF** für lokalen Textchat,
einschließlich gestreamter Antworten und des eigenen Chatformats des Modells.
Auf Apple Silicon wählt **Auto** die Metal-Beschleunigung, sofern die installierte
Laufzeit sie unterstützt. Der Standardkontext bleibt **20.000 Tokens**.

### Modell auswählen

Getestet wurde **Llama-4-Scout-17B-16E-Instruct.i1-IQ3_XS.gguf** aus der oben
verlinkten GGUF-Sammlung. Die Datei ist etwa **44,3 GB** groß und lief auf einem
**M1 Max mit 64 GB RAM**. Spiel, Kontextspeicher und Betriebssystem brauchen
zusätzlichen Arbeitsspeicher. Auch wenn pro Token nur einige Experten aktiv sind,
bleibt Scout ein großes Modell.

1. Die vollständige GGUF-Einzeldatei herunterladen und außerhalb des Repositorys
   speichern.
2. **KI & Modelle → Modell aus Pfad wählen** öffnen und die Datei auswählen.
3. Auf dem getesteten 64-GB-Mac **Auto** und **20.000 Tokens** einstellen.
4. Das Modell laden und zum Chat zurückkehren. Andere große geladene Modelle
   vorher schließen.

Das RPG unterstützt Einzeldateien und vollständige GGUF-Teile im selben Ordner. Die Quellcode-Einrichtung verwendet **llama-cpp-python 0.3.34**;
die native Bibliothek muss die Architektur `llama4` verstehen. Bei einer älteren
Bibliothek helfen die [Einrichtungsanleitungen](../SETUP.md). Die Speicherprüfung
bleibt aktiv; auf anderen Rechnern kann ein kleineres Modell oder weniger
Kontext nötig sein.

### Chat, Erinnerungen und Sprache

Die eingebettete Chatvorlage und die Llama-4-Antwortenden werden verwendet.
Systemprompt, Gesprächsverlauf und Erinnerungen bleiben erhalten; zusätzliche
Spiel- und Kampfzustände werden nach der bisherigen Llama-Regel ausgeblendet.
Super Memory liefert höchstens **drei** passende Erinnerungen, Offline-Wikipedia
verwendet das kleinere Llama-Textbudget.

Die Spielsprache bestimmt die Standardsprache der Antworten. Ein ausdrücklicher
Sprachwunsch wird weiterhin berücksichtigt. Die Unterstützung umfasst **Textchat**,
keine Bildeingaben oder Werkzeugausführung.

### Im RPG getestet

Am **28. November 2026** lud der echte RPG-Spielprozess diese IQ3_XS-Datei mit
Metal bei 8.192 und 20.000 Tokens Kontext. Deutsche und ausdrücklich gewünschte
englische Antworten wurden schrittweise ausgegeben; das Testwort aus der ersten
Nachricht blieb im zweiten Dialogzug erhalten. Beide Testprozesse entluden das
Modell regulär. Anschließendes Spielen durch den Projektinhaber bestätigte das
funktionierende Streaming auf diesem M1 Max.

Das waren kurze Gespräche, kein vollständig gefüllter 20.000-Token-Verlauf und
kein Langzeitbenchmark. Echte Scout-Inferenz auf Intel/AMD oder Linux wurde hier
nicht geprüft. Automatische Adaptertests decken beide GGUF-Wege ab, ohne
Modellgewichte herunterzuladen.

## Model files / Modelldateien

Model weights are supplied separately and retain their own license. This
repository includes neither weights nor a copied upstream chat-template file.

Modellgewichte werden separat bereitgestellt und behalten ihre eigene Lizenz.
Dieses Repository enthält weder Gewichte noch eine kopierte fremde Chatvorlage.

- [Scout GGUF files / Modelldateien](https://huggingface.co/mradermacher/Llama-4-Scout-17B-16E-Instruct-i1-GGUF/tree/main)
- [Meta: Llama 4 prompt format / Chatformat](https://github.com/meta-llama/llama-models/blob/main/models/llama4/prompt_format.md)
