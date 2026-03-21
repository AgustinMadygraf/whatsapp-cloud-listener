# Runbook: Outbound WhatsApp Cloud API

## Objetivo

Diagnosticar y resolver fallas en envios salientes (`POST /openclaw/reply`) con foco en expiracion de token.

## Señales operativas

- `GET /health/outbound`:
  - `status=ok`: capacidad outbound disponible.
  - `status=disabled`: outbound desactivado (`OPENCLAW_REPLY_ENABLED=0`).
  - `status=fail`: configuracion/token no usable.
- Error de API:
  - `error_code=WHATSAPP_TOKEN_EXPIRED`: token vencido (Meta `code=190`, `error_subcode=463`).
  - `error_code=WHATSAPP_PROVIDER_ERROR`: error general del proveedor.

## Métricas disponibles

- `whatsapp_outbound_total`
- `whatsapp_outbound_failures_total:reason=token_expired`
- `whatsapp_outbound_failures_total:reason=provider_4xx`
- `whatsapp_outbound_failures_total:reason=provider_5xx`
- `whatsapp_outbound_failures_total:reason=network`

Las metricas se exponen en `GET /health/outbound` dentro de `metrics`.

## Procedimiento de recuperación (token expirado)

1. Generar nuevo `CLOUD_API_ACCESS_TOKEN` en Meta (preferir token de larga duracion/system user).
2. Actualizar `CLOUD_API_ACCESS_TOKEN` en entorno seguro.
3. Reiniciar proceso del listener.
4. Verificar `GET /health/outbound` con `status=ok`.
5. Reintentar un envio controlado en `POST /openclaw/reply`.

## Observabilidad en logs

Los errores de envio incluyen campos estructurados:

- `request_id`
- `provider`
- `reason`
- `http_status`
- `meta_code`
- `meta_subcode`
