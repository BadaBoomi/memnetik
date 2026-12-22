# memnetik

## Chat konfigurieren

Kopiere `.env.example` nach `.env`, trage `LLM_API_KEY` ein und erzeuge einen
eigenen API-Key, zum Beispiel mit `openssl rand -hex 32`. Trage ihn als
`API_KEY` ein; derselbe Wert muss von API-Clients im Header `X-API-Key`
gesendet werden. Der mehrzeilige `ADA_SYSTEM_PROMPT` kann dort ebenfalls
angepasst werden.
Der Prompt steuert Adas Stimme, den Verzicht auf Quellenangaben und die zeitliche
Grenze am 27. November 1852. Zugangsdaten können wie gewohnt lokal, etwa mit
KeePass, verwaltet und in `.env` eingetragen werden. Die `.env` wird nicht ins
Docker-Image kopiert.

Mit `DEBUG_CONVERSATIONS=true` werden alle Aufrufe des Sprachmodells samt
Sitzungs-ID, UTC-Zeitstempel, Request-Payload und vollständiger Modellantwort
als CSV protokolliert. Lokal entsteht `conversations_log.csv`; in Docker liegt
die Datei dauerhaft unter `logs/conversations_log.csv`. Die Einträge enthalten
Gesprächsinhalte und sollten entsprechend geschützt werden.

## API mit Nginx Proxy Manager und HTTPS starten

Voraussetzungen sind Docker Compose, Nginx Proxy Manager (NPM) sowie die Chunks unter
`data/ada_chunks.jsonl` und die zuvor mit `ingest.py` erstellte Datenbank unter
`ada_db/`. Die API veröffentlicht keinen Host-Port, sondern ist über das externe
Docker-Netzwerk `mynextcloud_frontend` mit NPM verbunden. Wenn dein NPM ein anderes
Netzwerk nutzt, setze `PROXY_NETWORK` in `.env` auf dessen Namen.

Bereite anschließend die Memnetik-Konfiguration vor und starte den Dienst:

```sh
cp .env.example .env
# LLM_API_KEY und einen zufälligen API_KEY in .env eintragen
docker compose up --build
```

Für die bestehende NPM-Konfiguration leitet
`nginx/server_proxy.conf` (im NPM-Datenvolume unter
`/data/nginx/custom/server_proxy.conf`) Anfragen an
`x5dju8khx6djzad0.myfritz.net/memetik/` an `api:8000` weiter. Das Präfix
`/memetik/` wird entfernt, sodass beispielsweise `/memetik/chat` die API-Route
`/chat` erreicht. Als Client-Basis-URL verwende
`https://x5dju8khx6djzad0.myfritz.net/memetik` (ohne abschließenden Slash).
Die Weiterleitung von NPM zum API-Container erfolgt unverschlüsselt, aber nur
innerhalb des Docker-Netzwerks. Der erste Start lädt das Embedding-Modell
herunter und kann deshalb länger dauern. Docker Compose behält das Modell im
Volume `model_cache` und bindet `ada_db/` schreibbar sowie `data/`
schreibgeschützt ein.

Alle API-Routen einschließlich `GET /health` verlangen den API-Key im Header
`X-API-Key`. Eine Unterhaltung wird über `POST /chat` angefragt; der Client
sendet den Verlauf mit, wobei die API nur Benutzer- und Assistentenbeiträge
akzeptiert:

```sh
curl https://chat.example.de/chat \
  -H "X-API-Key: $API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"message":"Was wissen wir über Ada Lovelaces Arbeit?","history":[],"session_id":"123e4567-e89b-12d3-a456-426614174000"}'
```

Für die Zuordnung mehrerer Anfragen zu einer Konversation dieselbe UUID als
`session_id` mitsenden; ohne Angabe erzeugt der Service eine ID pro Anfrage.
Die Antwort hat die Form `{"answer":"..."}`. Die interaktive Variante kann
weiterhin direkt mit `python chat.py` gestartet werden.

## WordPress-Plugin

Das Plugin liegt unter [wordpress/memetik-chat](./wordpress/memetik-chat).
Kopiere den Ordner nach `wp-content/plugins/` und aktiviere **Memetik Chat**.
Unter **Einstellungen → Memetik Chat** trägst du die HTTPS-Basis-URL (zum
Beispiel `https://chat.example.de/memetik`) und denselben `API_KEY` wie beim
Service ein. Der Button **Prüfen** ruft den geschützten `/health`-Endpunkt auf.

Mit dem Shortcode `[memetik]` wird das Chat-Frontend auf einer WordPress-Seite
angezeigt. WordPress leitet Nachrichten serverseitig an den Service weiter;
der API-Key wird nicht an den Browser ausgegeben. Details zur Installation
stehen in [wordpress/memetik-chat/README.md](./wordpress/memetik-chat/README.md).

Das Plugin-ZIP baust du mit `bash wordpress/build-plugin.sh patch`, `minor`
oder `major`; das versionierte Archiv landet in `dist/`.
