# Variables de Entorno

Este proyecto usa variables de entorno para configurar seguridad, credenciales de Meta y ejecucion local.

## Variables requeridas

## `VERIFY_TOKEN`
- Uso: validar el `GET /webhook` de verificacion inicial.
- Origen: lo define el desarrollador.
- Nota clave: Meta no entrega este valor. Debe coincidir exactamente con el token configurado en el webhook.

## `APP_SECRET`
- Uso: validar la firma `X-Hub-Signature-256` del `POST /webhook`.
- Origen: Meta App Settings > Basic > App Secret.

## `CLOUD_API_ACCESS_TOKEN`
- Uso: autenticacion para llamadas salientes a WhatsApp Cloud API.
- Origen: WhatsApp > Getting Started.

## `WA_PHONE_NUMBER_ID`
- Uso: identificar el numero de telefono de WhatsApp Business en llamadas API.
- Origen: WhatsApp > Getting Started.

## `ADMIN_API_TOKEN`
- Uso: autenticacion del endpoint administrativo `GET /admin/messages`.
- Origen: secreto interno definido por el equipo.
- Recomendacion: enviar en header `Authorization: Bearer <token>` (o `X-Admin-Token`).
- Si esta vacia o en placeholder (por ejemplo `replace_me`), la app genera un valor aleatorio seguro y lo persiste en `.env`.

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

## `NGROK_SUBDOMAIN`
- Uso: subdominio reservado (o dominio completo reservado) para exponer una URL publica estable del webhook durante desarrollo.
- Ejemplos validos:
  - `mi-whatsapp-webhook` (solo subdominio)
  - `mi-whatsapp-webhook.ngrok-free.app` (dominio completo)

## `NGROK_AUTHTOKEN`
- Uso: token de autenticacion de ngrok para poder usar subdominio reservado.
- Origen: panel de ngrok.

Nota: la activacion de ngrok (`enabled/disabled`) se define en `src/infrastructure/settings/config.py`.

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
NGROK_SUBDOMAIN=replace_me
NGROK_AUTHTOKEN=replace_me
```

## Buenas practicas

- No commitear nunca el archivo `.env`.
- Mantener un `.env.example` sin secretos reales como plantilla.
- Rotar secretos inmediatamente si se exponen (repositorio, logs, capturas o mensajes).
