# Variables de Entorno

Este proyecto usa variables de entorno para configurar seguridad, credenciales de Meta y ejecucion local.

## Niveles de criticidad

- Requeridas para iniciar el listener: la app no deberia arrancar sin estas variables.
- Requeridas para integraciones opcionales: solo hacen falta si vas a usar esa capacidad.
- Opcionales con default: tienen valor por defecto seguro o comportamiento deshabilitado.

## Requeridas para iniciar el listener

## `VERIFY_TOKEN`
- Uso: validar el `GET /webhook` de verificacion inicial.
- Origen: lo define el desarrollador.
- Nota clave: Meta no entrega este valor. Debe coincidir exactamente con el token configurado en el webhook.

## `APP_SECRET`
- Uso: validar la firma `X-Hub-Signature-256` del `POST /webhook`.
- Origen: Meta App Settings > Basic > App Secret.

## Requeridas para integraciones opcionales

## `CLOUD_API_ACCESS_TOKEN`
- Uso: autenticacion para llamadas salientes a WhatsApp Cloud API.
- Origen: WhatsApp > Getting Started.
- Requerida si vas a enviar mensajes salientes con la Cloud API.

## `WA_PHONE_NUMBER_ID`
- Uso: identificar el numero de telefono de WhatsApp Business en llamadas API.
- Origen: WhatsApp > Getting Started.
- Requerida si vas a enviar mensajes salientes con la Cloud API.

## `ADMIN_API_TOKEN`
- Uso: autenticacion del endpoint administrativo `GET /admin/messages`.
- Origen: secreto interno definido por el equipo.
- Recomendacion: enviar en header `Authorization: Bearer <token>` (o `X-Admin-Token`).
- Si esta vacia o en placeholder (por ejemplo `replace_me`), la app genera un valor aleatorio seguro y lo persiste en `.env` al cargar configuracion.

## Opcionales con default

## `ADMIN_MESSAGES_ALLOW_SENSITIVE`
- Uso: habilitar salida de datos sin enmascarar cuando se solicita `include_sensitive=1`.
- Valores: `1/true/yes/on` para habilitar; cualquier otro valor lo deja deshabilitado.
- Recomendacion: mantener en `0` por defecto y habilitar solo en entorno local/controlado.

## `ADMIN_MESSAGES_LOCAL_ONLY`
- Uso: restringir `GET /admin/messages` solo a clientes loopback (`127.0.0.1` y `::1`).
- Valores: `1/true/yes/on` para habilitar (default recomendado); `0/false/no/off` para deshabilitar.
- Recomendacion: mantener en `1` para evitar acceso desde enlaces publicos/tuneles.

## `ADMIN_MESSAGES_REQUIRE_AUTH`
- Uso: exigir token en `Authorization: Bearer <ADMIN_API_TOKEN>` (o `X-Admin-Token`) para `GET /admin/messages`.
- Valores: `1/true/yes/on` para exigir auth (default recomendado); `0/false/no/off` para deshabilitar solo en desarrollo local.

## `OPENCLAW_AGENT_HOOK_ENABLED`
- Uso: activa el modo hibrido para reenviar mensajes entrantes de WhatsApp Cloud a OpenClaw `POST /hooks/agent`.
- Valores: `1/true/yes/on` para habilitar; default `0` (deshabilitado).
- Alcance actual: solo reenvia eventos entrantes a OpenClaw; no reinyecta automaticamente una respuesta de OpenClaw hacia WhatsApp Cloud API.

## `OPENCLAW_AGENT_HOOK_URL`
- Uso: URL del endpoint webhook de OpenClaw.
- Default: `http://127.0.0.1:18789/hooks/agent`.

## `OPENCLAW_AGENT_HOOK_TOKEN`
- Uso: token compartido de hooks de OpenClaw (header `Authorization: Bearer <token>`).
- Requerida cuando `OPENCLAW_AGENT_HOOK_ENABLED=1`.
- Origen sugerido: `~/.openclaw/openclaw.json` en la seccion `hooks.token` del gateway local.

## `OPENCLAW_AGENT_HOOK_AGENT_ID`
- Uso: `agentId` opcional de OpenClaw para enrutar la ejecucion del hook.
- Ejemplo: `hooks`.

## `OPENCLAW_AGENT_HOOK_TIMEOUT_SECONDS`
- Uso: timeout de la llamada saliente al hook de OpenClaw.
- Rango efectivo: `1..60` segundos (default `10`).

## `OPENCLAW_REPLY_ENABLED`
- Uso: habilita `POST /openclaw/reply` para que un emisor autorizado ordene un envio saliente via WhatsApp Cloud API.
- Valores: `1/true/yes/on` para habilitar; default `0` (deshabilitado).
- Requiere: `OPENCLAW_REPLY_TOKEN`, `CLOUD_API_ACCESS_TOKEN` y `WA_PHONE_NUMBER_ID`.

## `OPENCLAW_REPLY_TOKEN`
- Uso: token compartido para autenticar `POST /openclaw/reply`.
- Recomendacion: enviarlo en `Authorization: Bearer <token>` o `X-OpenClaw-Reply-Token`.
- Nota: este endpoint no valida firma Meta; depende de este token.

## `NGROK_ENABLED`
- Uso: habilita exponer el listener via ngrok durante desarrollo.
- Valores: `1/true/yes/on` para habilitar; default `0` (deshabilitado).
- Recomendacion: mantener en `0` salvo que realmente necesites exponer el webhook.

## `NGROK_SUBDOMAIN`
- Uso: subdominio reservado (o dominio completo reservado) para exponer una URL publica estable del webhook durante desarrollo.
- Requerida solo cuando `NGROK_ENABLED=1`.
- Ejemplos validos:
  - `mi-whatsapp-webhook` (solo subdominio)
  - `mi-whatsapp-webhook.ngrok-free.app` (dominio completo)

## `NGROK_AUTHTOKEN`
- Uso: token de autenticacion de ngrok para poder usar subdominio reservado.
- Origen: panel de ngrok.
- Requerida en la practica cuando tu configuracion de ngrok necesita autenticacion para usar dominio o subdominio reservado.

## Ejemplo de `.env`

```env
VERIFY_TOKEN=replace_me
APP_SECRET=replace_me
CLOUD_API_ACCESS_TOKEN=replace_me
WA_PHONE_NUMBER_ID=replace_me
ADMIN_API_TOKEN=replace_me
ADMIN_MESSAGES_ALLOW_SENSITIVE=0
ADMIN_MESSAGES_LOCAL_ONLY=1
ADMIN_MESSAGES_REQUIRE_AUTH=1
OPENCLAW_AGENT_HOOK_ENABLED=0
OPENCLAW_AGENT_HOOK_URL=http://127.0.0.1:18789/hooks/agent
OPENCLAW_AGENT_HOOK_TOKEN=replace_me
OPENCLAW_AGENT_HOOK_AGENT_ID=hooks
OPENCLAW_AGENT_HOOK_TIMEOUT_SECONDS=10
OPENCLAW_REPLY_ENABLED=0
OPENCLAW_REPLY_TOKEN=replace_me
NGROK_ENABLED=0
NGROK_SUBDOMAIN=replace_me
NGROK_AUTHTOKEN=replace_me
```

## Buenas practicas

- No commitear nunca el archivo `.env`.
- Mantener un `.env.example` sin secretos reales como plantilla.
- Rotar secretos inmediatamente si se exponen (repositorio, logs, capturas o mensajes).
- Mantener `ADMIN_MESSAGES_REQUIRE_AUTH=1` y `ADMIN_MESSAGES_ALLOW_SENSITIVE=0` salvo debugging local muy controlado.
- Si activas ngrok, revisar tambien la superficie expuesta del endpoint administrativo.
- Si activas la integracion con OpenClaw, verificar que `OPENCLAW_AGENT_HOOK_AGENT_ID` coincida con un `agentId` permitido por el gateway.
- Si activas `OPENCLAW_REPLY_ENABLED`, no expongas `POST /openclaw/reply` sin un `OPENCLAW_REPLY_TOKEN` fuerte y sin revisar quien puede invocarlo.
- Usar `GET /health/outbound` para validar capacidad de salida antes de pruebas end-to-end.
- Ante `error_code=WHATSAPP_TOKEN_EXPIRED`, rotar `CLOUD_API_ACCESS_TOKEN` y reiniciar proceso.
