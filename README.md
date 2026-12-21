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

## API mit Nginx Proxy Manager und HTTPS starten

Voraussetzungen sind Docker Compose, Nginx Proxy Manager (NPM) sowie die Chunks unter
`data/ada_chunks.jsonl` und die zuvor mit `ingest.py` erstellte Datenbank unter
`ada_db/`. Die API veröffentlicht keinen Host-Port, sondern ist nur über ein
gemeinsames Docker-Netzwerk mit NPM erreichbar. Erzeuge das Netzwerk einmal:

```sh
docker network create proxy
```

Verbinde danach den NPM-Container dauerhaft mit diesem Netzwerk: Ergänze in der
NPM-Compose-Datei das externe Netzwerk `proxy` beim NPM-Dienst und in deren
`networks`-Abschnitt. Ersetze `app` durch den Dienstnamen aus deiner NPM-Datei:

```yaml
services:
  app:
    networks:
      - default
      - proxy

networks:
  proxy:
    external: true
    name: proxy
```

Falls dein Netzwerk anders heißt, setze `PROXY_NETWORK` in `.env` und den
`name`-Wert in der NPM-Compose-Datei auf den tatsächlichen Namen.

Bereite anschließend die Memnetik-Konfiguration vor und starte den Dienst:

```sh
cp .env.example .env
# LLM_API_KEY und einen zufälligen API_KEY in .env eintragen
docker compose up --build
```

Lege in NPM einen Proxy Host für deinen gewünschten Hostnamen an. Als Forward
Hostname verwendest du `api`, Port `8000` und als Scheme `http`. Wähle im
SSL-Tab ein gültiges Zertifikat und aktiviere **Force SSL**. So ist die
Verbindung von Clients bis NPM per HTTPS verschlüsselt; die Weiterleitung von
NPM zum API-Container erfolgt unverschlüsselt, aber nur innerhalb des
Docker-Netzwerks. Der erste Start lädt das Embedding-Modell herunter und kann
deshalb länger dauern. Docker Compose behält das Modell im Volume `model_cache`
und bindet `ada_db/` schreibbar sowie `data/` schreibgeschützt ein.

Alle API-Routen einschließlich `GET /health` verlangen den API-Key im Header
`X-API-Key`. Eine Unterhaltung wird über `POST /chat` angefragt; der Client
sendet den Verlauf mit, wobei die API nur Benutzer- und Assistentenbeiträge
akzeptiert:

```sh
curl https://chat.example.de/chat \
  -H "X-API-Key: $API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"message":"Was wissen wir über Ada Lovelaces Arbeit?","history":[]}'
```

Die Antwort hat die Form `{"answer":"..."}`. Die interaktive Variante kann
weiterhin direkt mit `python chat.py` gestartet werden.
