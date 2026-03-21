# Configuracion en Panel de Meta

Guia orientada a primera configuracion para recibir mensajes entrantes por webhook.

## 1) Crear app en developers.facebook.com

1. Ingresar a `https://developers.facebook.com/`.
2. Ir a `My Apps` > `Create App`.
3. Elegir un tipo de app compatible con WhatsApp Cloud API (por ejemplo, tipo Business).
4. Completar nombre de app y datos base.

## 2) Agregar producto WhatsApp

1. Dentro de la app creada, abrir `Add Products`.
2. Buscar `WhatsApp` y seleccionar `Set up`.
3. Confirmar que aparezca la seccion de WhatsApp en el menu lateral.

## 3) Obtener Access Token y Phone Number ID en Getting Started

1. Entrar en `WhatsApp` > `Getting Started`.
2. Copiar el `Temporary access token` o el token que corresponda a tu entorno.
3. Copiar el `Phone number ID`.
4. Guardar el token en variable de entorno:
   - `CLOUD_API_ACCESS_TOKEN`
5. Configurar `Phone number ID` en `src/infrastructure/settings/config.py` (constante `_WA_PHONE_NUMBER_ID`).

## 4) Configurar Callback URL

1. Ir a `WhatsApp` > `Configuration` (o la seccion de Webhook).
2. En `Callback URL`, cargar la URL publica de tu endpoint de webhook, por ejemplo:
   - `https://<tu-dominio-o-ngrok>/webhook`
3. Asegurarte de que esa ruta responda por `GET` y `POST`.

## 5) Configurar Verify Token

1. Definir un secreto propio en tu aplicacion para `VERIFY_TOKEN`.
2. Cargar ese mismo valor en el campo `Verify token` del webhook de Meta.
3. Recordatorio importante:
   - `VERIFY_TOKEN` lo define el desarrollador.
   - Meta solo compara el valor enviado durante la verificacion.

## 6) Donde encontrar App Secret

1. En el panel de la app, ir a `Settings` > `Basic`.
2. Ubicar el campo `App Secret`.
3. Usar ese valor en la variable `APP_SECRET`.
4. No exponerlo en repositorios, logs o capturas.
