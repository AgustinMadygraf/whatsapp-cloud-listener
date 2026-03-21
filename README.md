# WhatsApp Cloud Listener (Python)

Proyecto base en Python para recibir mensajes entrantes de WhatsApp Cloud API mediante webhook.

## Integracion con OpenClaw

Este listener ya puede reenviar mensajes entrantes de WhatsApp Cloud a OpenClaw usando `POST /hooks/agent`.

Requisitos minimos:

1. OpenClaw corriendo localmente, por ejemplo en `http://127.0.0.1:18789`.
2. Hooks habilitados en OpenClaw.
3. Un token de hooks valido en la config de OpenClaw.
4. Estas variables en `.env`:

```env
OPENCLAW_AGENT_HOOK_ENABLED=1
OPENCLAW_AGENT_HOOK_URL=http://127.0.0.1:18789/hooks/agent
OPENCLAW_AGENT_HOOK_TOKEN=replace_me
OPENCLAW_AGENT_HOOK_AGENT_ID=hooks
OPENCLAW_AGENT_HOOK_TIMEOUT_SECONDS=10
```

Comportamiento actual:

- Los mensajes entrantes de WhatsApp se reenvian a OpenClaw.
- El payload incluye `agentId` opcional y usa `deliver: false`.
- El payload hacia OpenClaw ahora incluye `channel=whatsapp` y `to=<remitente>` para que OpenClaw conozca el destino de respuesta.
- Este proyecto ya puede aceptar una orden autenticada en `POST /openclaw/reply` y enviarla a WhatsApp Cloud API.
- Si OpenClaw se configura con `OPENCLAW_WHATSAPP_REPLY_WEBHOOK_URL` y `OPENCLAW_WHATSAPP_REPLY_WEBHOOK_TOKEN`, puede reenviar el texto final a ese endpoint cuando procese un `/hooks/agent` con `channel=whatsapp`.

En otras palabras: el listener ya tiene lista la salida hacia WhatsApp y OpenClaw ya puede llamar ese endpoint de forma opcional para respuestas de hooks WhatsApp.

Chequeo de salud outbound:

- `GET /health/outbound` valida si la salida a WhatsApp esta habilitada/configurada y muestra metricas de envio/falla.
- Si responde `status=fail`, revisar el runbook en [docs/whatsapp-outbound-runbook.md](docs/whatsapp-outbound-runbook.md).
- `GET /admin/metrics` (protegido por token admin) expone snapshot interno de metricas outbound y cantidad de mensajes recibidos en memoria.

Ejemplo minimo del endpoint saliente:

```http
POST /openclaw/reply
Authorization: Bearer <OPENCLAW_REPLY_TOKEN>
Content-Type: application/json

{"to":"5491112345678","text":"Hola, ¿en qué puedo ayudarte?"}
```

Variables nuevas del lado OpenClaw:

```env
OPENCLAW_WHATSAPP_REPLY_WEBHOOK_URL=http://127.0.0.1:8000/openclaw/reply
OPENCLAW_WHATSAPP_REPLY_WEBHOOK_TOKEN=replace_me
OPENCLAW_WHATSAPP_REPLY_TIMEOUT_MS=15000
```

## Configuracion inicial

1. Revisar variables de entorno requeridas en [docs/env-vars.md](docs/env-vars.md).
2. Configurar la app y webhook en Meta siguiendo [docs/meta-panel-steps.md](docs/meta-panel-steps.md).
3. Ver un ejemplo minimo de implementacion Flask en [docs/python-example.md](docs/python-example.md).

Documentacion general en [docs/README.md](docs/README.md).
