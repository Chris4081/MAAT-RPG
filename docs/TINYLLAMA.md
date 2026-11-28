# TinyLlama · Legacy compatibility / Bisherige Kompatibilität

## English

**TinyLlama is not listed as a supported MAAT RPG model.** TinyLlama 1.1B Chat
v1.0 was designed for 2,048 context tokens, including input and output. It does
not fit the RPG's standard 20,000-token configuration. Setting a larger context
in the loader does not establish reliable support for it.

The existing family detection, template fallback and regression tests remain
for older setups. They are not a recommendation to use TinyLlama with the
standard RPG configuration.

The retained template's attribution and license remain applicable:
[source notice](../packaging/licenses/TINYLLAMA-NOTICE.md),
[Apache-2.0 license](../packaging/licenses/Apache-2.0.txt).
Model weights are not bundled.

## Deutsch

**TinyLlama wird nicht als unterstütztes MAAT-RPG-Modell aufgeführt.** TinyLlama
1.1B Chat v1.0 ist für 2.048 Kontext-Tokens einschließlich Ein- und Ausgabe
ausgelegt. Das passt nicht zur Standardkonfiguration des RPG mit 20.000 Tokens.
Ein höher eingestellter Wert im Loader belegt keine zuverlässige Unterstützung.

Die vorhandene Erkennung, Ersatzvorlage und Regressionstests bleiben für ältere
Einrichtungen erhalten. Sie sind keine Empfehlung, TinyLlama mit der
Standardkonfiguration des RPG zu verwenden.

Quellenhinweis und Lizenz der enthaltenen Vorlage bleiben bestehen:
[Quellenhinweis](../packaging/licenses/TINYLLAMA-NOTICE.md),
[Apache-2.0-Lizenz](../packaging/licenses/Apache-2.0.txt).
Modellgewichte werden nicht mitgeliefert.

## Source / Quelle

- [TinyLlama Chat v1.0 model configuration](https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0/blob/main/config.json)
