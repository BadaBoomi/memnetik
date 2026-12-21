# Memetik Chat WordPress Plugin

## Installation

Copy the `memetik-chat` directory into `wp-content/plugins/` and activate
**Memetik Chat** in the WordPress admin. Alternatively, zip this directory and
upload it through **Plugins → Add New Plugin → Upload Plugin**.

Open **Settings → Memetik Chat** and configure:

- **Endpunkt:** the HTTPS service base URL, such as
  `https://chat.example.de/memetik` (without `/health` or `/chat`)
- **API-Key:** the same key configured by the chat service

Save the settings and use **Prüfen** to test the authenticated `/health`
endpoint. The plugin requires a valid HTTPS certificate.

Add `[memetik]` to a page or post to display the chat. The browser sends
requests to WordPress; WordPress forwards them to the service with the API key.
The key is never included in the page or browser requests.

Conversation history lives in the page until it is reloaded and is limited to
the latest 20 messages sent to the service.

## Build a versioned plugin ZIP

From the repository root, run the build script with the version component to
increment:

```sh
bash wordpress/build-plugin.sh patch
bash wordpress/build-plugin.sh minor
bash wordpress/build-plugin.sh major
```

Each run increments the current version in the plugin header and creates an
installable archive such as `dist/memetik-chat-1.0.2.zip`. A minor release resets
the patch number; a major release resets both minor and patch numbers. The
`dist/` directory is ignored by Git. The script uses `zip`, or falls back to
Java's `jar` command when `zip` is unavailable.
