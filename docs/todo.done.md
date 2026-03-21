# Tareas Ejecutadas (docs/todo.done.md)

## 2026-03-21 - todo-workflow (skill-backend-orchestrator)

### [alta] Cambiar default de tunel publico a deshabilitado
- Skill origen: `todo-workflow`
- Ubicacion: `src/infrastructure/settings/config.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: `_NGROK_ENABLED` pasa de `True` a `False`.
- Validacion: pruebas de configuracion y suite completa en verde.

### [alta] Agregar timeout explicito a envio saliente WhatsApp Cloud API
- Skill origen: `todo-workflow`
- Ubicacion: `src/interface_adapters/gateways/whatsapp_cloud_api_gateway.py`, `src/infrastructure/flask/app.py`, `src/infrastructure/settings/config.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion:
  - `WhatsAppCloudApiGateway` ahora recibe `timeout_seconds`.
  - `urlopen(request, timeout=...)` evita bloqueo indefinido.
  - `create_app` inyecta timeout hardcodeado desde config.
- Validacion: tests de gateway/reply y suite completa en verde.

### [media] Remover lectura directa de secrets en handlers HTTP
- Skill origen: `todo-workflow`
- Ubicacion: `src/infrastructure/flask/webhook_routes.py`, `src/infrastructure/flask/app.py`, `src/infrastructure/settings/config.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion:
  - `verify_webhook` y `receive_webhook` dejan de usar `os.environ[...]`.
  - Secrets `VERIFY_TOKEN` y `APP_SECRET` se cargan en bootstrap y se exponen via `app.config`.
  - `create_app` falla temprano si faltan secrets requeridos.
- Validacion: pruebas webhook en verde.

### [media] Incorporar rate limiting en endpoints expuestos
- Skill origen: `todo-workflow`
- Ubicacion: `src/infrastructure/memory/rate_limiter_memory.py`, `src/infrastructure/flask/webhook_routes.py`, `src/infrastructure/flask/app.py`, `src/infrastructure/settings/config.py`, `tests/test_webhook.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion:
  - Nuevo `InMemoryRateLimiter` con ventana deslizante de 60s.
  - Aplicado en `GET /webhook`, `POST /webhook` y `GET /admin/messages`.
  - Nuevos tests validan respuesta `429` al superar umbral.
- Validacion: suite completa en verde.

### [baja] Optimizar limpieza de idempotencia para evitar O(n) por request
- Skill origen: `todo-workflow`
- Ubicacion: `src/infrastructure/memory/idempotency_store_memory.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion:
  - Reemplazo de barrido completo por heap de expiracion (`heapq`).
  - Cleanup incremental `O(k log n)` solo sobre vencidos.
- Validacion: tests funcionales de webhook/idempotencia en verde.

### Resultado del workflow
- `docs/todo.md` vaciado completamente.
- No se escalaron dudas de alto nivel a `docs/decisions/preguntas-arquitectura.md`.
- Validacion final: `pytest` -> `50 passed`.
## 2026-03-21 - docs-maintainer

### [alta] Sincronizar documentacion con configuracion hardcodeada y secrets
- Skill origen: `docs-maintainer`
- Ubicacion: `docs/env-vars.md`, `.env`, `.env.example`, `src/infrastructure/settings/config.py`
- Decision: Ejecutada con confirmacion explicita del usuario.
- Implementacion:
  - `.env` y `.env.example` quedan solo con secrets.
  - Variables no sensibles pasan a constantes hardcodeadas en `config.py`.
  - `docs/env-vars.md` se actualiza para reflejar este esquema.
- Validacion: suite `pytest` completa en verde.

### [media] Generar indice de ADRs faltante
- Skill origen: `docs-maintainer`
- Ubicacion: `docs/decisions/README.md`
- Decision: Ejecutada con confirmacion explicita del usuario.
- Implementacion: indice con ADR-001 y ADR-002, y enlace a `preguntas-arquitectura.md`.
- Validacion: enlaces locales verificados.

### [media] Limpiar backlog documental desactualizado
- Skill origen: `docs-maintainer`
- Ubicacion: `docs/todo.md`, `docs/README.md`
- Decision: Ejecutada con confirmacion explicita del usuario.
- Implementacion:
  - Se removieron hallazgos ya mitigados.
  - Se corrigio texto con encoding roto.
  - Se agrego referencia al runbook outbound y al indice de ADRs.
- Validacion: revision de consistencia entre docs y codigo actual.

## 2026-03-19 - skill-backend-orchestrator

### [alta] No ejecutar Flask en modo debug por defecto
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `run.py:55`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: `debug` ahora se controla via `FLASK_DEBUG` (false por defecto).
- Validacion: `pytest` en verde (`5 passed`).

### [media] Falta manejo de errores y observabilidad en parseo de webhook
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `run.py:37`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Rechazo explicito de JSON invalido con `400` y warning de observabilidad.
- Validacion: Test `test_post_webhook_rejects_invalid_json`.

### [media] Logging de mensajes con posible PII a stdout
- Skill origen: `code-audit`
- Ubicacion: `run.py:43`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Reemplazo de `print` por logger y omision de contenido de texto/remitente.
- Validacion: Revisado en `run.py` y regresion cubierta por suite webhook.

### [media] Brecha critica de testing backend (sin pytest ni suites)
- Skill origen: `skill-backend-testing`
- Ubicacion: `tests/`
- Decision: Ejecutada automaticamente (duda de bajo nivel resuelta por el agente).
- Opciones evaluadas:
  - Opcion A: Crear solo smoke manual ad-hoc.
  - Opcion B: Instalar `pytest` y crear suite automatizada minima.
- Opcion elegida: B (mejor mantenibilidad y deteccion de regresiones en CI).
- Implementacion:
  - Nuevo `requirements-dev.txt` con `pytest`.
  - Nuevo `tests/test_webhook.py` con casos de token/firma/json invalido.
- Validacion: `python -m pytest -q` => `5 passed`.

## 2026-03-19 - todo-workflow (ADR-001)

### [alta] Definir puerto de idempotencia desacoplado
- Skill origen: `todo-workflow`
- Ubicacion: `src/use_cases/ports/idempotency_store.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Interface `IdempotencyStore` con metodos `exists` y `mark_processed`.
- Validacion: Integracion usada por implementacion en memoria y tests en verde.

### [alta] Crear implementacion en memoria con TTL
- Skill origen: `todo-workflow`
- Ubicacion: `src/infrastructure/memory/idempotency_store_memory.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Store en memoria con expiracion por timestamp y limpieza de entradas vencidas.
- Validacion: Cobertura indirecta mediante prueba de no reprocesamiento por `msg.id`.

### [alta] Integrar verificacion de idempotencia en flujo webhook
- Skill origen: `todo-workflow`
- Ubicacion: `run.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Verificacion previa por `msg.id`; duplicados se omiten y se registran en log.
- Validacion: `test_post_webhook_skips_duplicate_message_id`.

### [alta] Configurar variable de entorno de TTL
- Skill origen: `todo-workflow`
- Ubicacion: `.env.example` (historico)
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Se agrego `WEBHOOK_IDEMPOTENCY_TTL_SECONDS=300`.
- Nota: mas adelante se migro a configuracion hardcodeada en `config.py`.
- Validacion: `run.py` lee la configuracion vigente por `config.py`.

### [alta] Agregar pruebas automatizadas de no reprocesamiento
- Skill origen: `todo-workflow`
- Ubicacion: `tests/test_webhook.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Nuevo test enviando dos veces el mismo payload con igual `msg.id`.
- Validacion: Suite completa `pytest` en verde (`6 passed`).

## 2026-03-19 - todo-workflow (ADR-002)

### [media] Extraer verificacion de webhook a caso de uso
- Skill origen: `todo-workflow`
- Ubicacion: `src/use_cases/verify_webhook.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Se creo `verify_webhook_subscription` como funcion pura.
- Validacion: Cobertura en `tests/test_use_cases.py`.

### [media] Extraer validacion de firma a caso de uso
- Skill origen: `todo-workflow`
- Ubicacion: `src/use_cases/validate_signature.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Se creo `has_valid_signature` reutilizable y desacoplada de Flask.
- Validacion: Cobertura en `tests/test_use_cases.py`.

### [media] Crear controlador de entrada para POST webhook
- Skill origen: `todo-workflow`
- Ubicacion: `src/interface_adapters/controllers/webhook_controller.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Se centralizo parseo/iteracion de eventos y deduplicacion por `msg.id`.
- Validacion: Reutilizado por `run.py` y cubierto por tests HTTP existentes.

### [media] Reducir `run.py` a bootstrap/wiring
- Skill origen: `todo-workflow`
- Ubicacion: `run.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Las rutas delegan en casos de uso y controller; se retiro logica de negocio embebida.
- Validacion: Tests de contrato HTTP en `tests/test_webhook.py` en verde.

### [media] Ajustar y ampliar pruebas
- Skill origen: `todo-workflow`
- Ubicacion: `tests/test_use_cases.py`, `tests/test_webhook.py`
- Decision: Ejecutada automaticamente (certeza de bajo riesgo).
- Implementacion: Nuevas pruebas unitarias para casos de uso extraidos, manteniendo pruebas de endpoint.
- Validacion: `python -m pytest -q` => `10 passed`.

