# Variables de Entorno

Este proyecto maneja dos grupos de configuracion:

1. Secrets en `.env` y `.env.example`.
2. Parametros no sensibles hardcodeados en `src/infrastructure/settings/config.py`.

## Secrets en `.env`

Estas variables SI deben existir en `.env`:

- `VERIFY_TOKEN`: verificacion del `GET /webhook`.
- `APP_SECRET`: validacion de firma `X-Hub-Signature-256`.
- `CLOUD_API_ACCESS_TOKEN`: token de WhatsApp Cloud API para envio saliente.
- `ADMIN_API_TOKEN`: token de autenticacion para endpoints admin.
- `OPENCLAW_AGENT_HOOK_TOKEN`: token de autenticacion para `POST /hooks/agent`.
- `OPENCLAW_REPLY_TOKEN`: token de autenticacion para `POST /openclaw/reply`.
- `NGROK_AUTHTOKEN`: token de autenticacion para ngrok.

Ejemplo minimo:

```env
VERIFY_TOKEN=replace_me
APP_SECRET=replace_me
ADMIN_API_TOKEN=replace_me
OPENCLAW_AGENT_HOOK_TOKEN=replace_me
OPENCLAW_REPLY_TOKEN=replace_me
NGROK_AUTHTOKEN=replace_me
CLOUD_API_ACCESS_TOKEN=replace_me
```

## Configuracion hardcodeada (no secret)

Los siguientes valores se definen en `config.py` y no se leen de `.env`:

- `_FLASK_DEBUG = False`
- `_WEBHOOK_IDEMPOTENCY_TTL_SECONDS = 300`
- `_PORT = 8000`
- `_WA_PHONE_NUMBER_ID = "969526552905452"`
- `_ADMIN_MESSAGES_ALLOW_SENSITIVE = False`
- `_ADMIN_MESSAGES_LOCAL_ONLY = True`
- `_ADMIN_MESSAGES_REQUIRE_AUTH = True`
- `_OPENCLAW_AGENT_HOOK_ENABLED = True`
- `_OPENCLAW_AGENT_HOOK_URL = "http://127.0.0.1:18789/hooks/agent"`
- `_OPENCLAW_AGENT_HOOK_AGENT_ID = "hooks"`
- `_OPENCLAW_AGENT_HOOK_TIMEOUT_SECONDS = 10`
- `_OPENCLAW_REPLY_ENABLED = True`
- `_NGROK_ENABLED = True`
- `_NGROK_SUBDOMAIN = "unhued-tashia-beforehand.ngrok-free.app"`

## Buenas practicas

- No commitear nunca secretos reales en `.env`.
- Rotar secretos inmediatamente si se exponen.
- Usar `GET /health/outbound` antes de pruebas end-to-end.
- Si aparece `error_code=WHATSAPP_TOKEN_EXPIRED`, rotar `CLOUD_API_ACCESS_TOKEN` y reiniciar el proceso.
