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

## `PORT`
- Uso: puerto HTTP local donde corre la app.
- Valor recomendado local: `8000`.

## Ejemplo de `.env`

```env
VERIFY_TOKEN=replace_me
APP_SECRET=replace_me
CLOUD_API_ACCESS_TOKEN=replace_me
WA_PHONE_NUMBER_ID=replace_me
PORT=8000
```

## Buenas practicas

- No commitear nunca el archivo `.env`.
- Mantener un `.env.example` sin secretos reales como plantilla.
- Rotar secretos inmediatamente si se exponen (repositorio, logs, capturas o mensajes).
