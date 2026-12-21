# memnetik

## Chat konfigurieren

Kopiere `.env.example` nach `.env` und trage dort mindestens `LLM_API_KEY` ein.
Der mehrzeilige `ADA_SYSTEM_PROMPT` kann dort ebenfalls angepasst werden.
`chat.py` lädt die Datei beim Start. Der Prompt steuert Adas Stimme, den Verzicht
auf Quellenangaben und die zeitliche Grenze am 27. November 1852.
