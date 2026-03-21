# Agenda de Tareas Backend (`docs/todo.md`)

Backlog activo. Las tareas cerradas se registran en `docs/todo.done.md`.

## Tareas Pendientes

### [alta] Tunel publico habilitado por defecto en configuracion
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/settings/config.py`
- Riesgo: `_NGROK_ENABLED = True` publica el servicio automaticamente al iniciar.
- Impacto: Aumenta superficie de ataque, expone endpoints internos accidentalmente y puede facilitar scraping/exploracion externa.
- Evidencia: Constante `_NGROK_ENABLED = True` consumida por `is_ngrok_enabled()`.
- Recomendacion: Cambiar default a `False` y habilitar explicitamente solo para desarrollo controlado.
- Criterio de aceptacion: El arranque por defecto no abre tunel publico; solo se habilita mediante configuracion consciente.

### [alta] Cliente HTTP saliente sin timeout
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/interface_adapters/gateways/whatsapp_cloud_api_gateway.py`
- Riesgo: `urlopen` sin timeout puede bloquear hilos ante latencia/red colgada.
- Impacto: Degradacion de disponibilidad y latencias extremas en envio saliente.
- Evidencia: Llamada `urlopen(request)` sin parametro `timeout`.
- Recomendacion: Establecer timeout explicito configurable.
- Criterio de aceptacion: El envio saliente falla en tiempo acotado (p.ej. <=10s) y retorna error controlado.

### [media] Acceso directo a variables de entorno dentro de handlers HTTP
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/flask/webhook_routes.py`
- Riesgo: Si falta una variable en runtime (`VERIFY_TOKEN` o `APP_SECRET`), el handler puede disparar error no controlado.
- Impacto: Respuestas `500` inesperadas y menor resiliencia operativa bajo misconfiguracion.
- Evidencia: Uso de `os.environ["VERIFY_TOKEN"]` y `os.environ["APP_SECRET"]` dentro de rutas.
- Recomendacion: Resolver configuracion al iniciar app y fallar temprano en bootstrap, evitando lecturas directas por request.
- Criterio de aceptacion: Sin variables requeridas, la app no inicia; rutas no acceden directamente a `os.environ[...]`.

### [media] Sin rate limiting en endpoints publicos de webhook
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/flask/webhook_routes.py`
- Riesgo: Endpoint expuesto a abuso de trafico (flooding), especialmente con tunel publico.
- Impacto: Consumo excesivo de CPU/memoria, degradacion de respuesta y posibles caidas.
- Evidencia: No existe control de frecuencia por IP/token en `GET/POST /webhook` ni en `/admin/messages`.
- Recomendacion: Incorporar rate limiting por ruta con umbrales conservadores.
- Criterio de aceptacion: Requests por encima de umbral reciben `429` y queda trazabilidad de eventos limitados.

### [baja] Limpieza de idempotencia O(n) por request
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/memory/idempotency_store_memory.py:13`
- Riesgo: La limpieza recorre todo el diccionario en cada `exists/mark_processed`.
- Impacto: Degradacion progresiva bajo carga y aumento de latencia en webhook.
- Evidencia: `_cleanup_expired` itera todas las keys en cada llamada.
- Recomendacion: Usar estructura mas eficiente para expiracion (heap/rueda de tiempo) o store externo con TTL nativo.
- Criterio de aceptacion: La complejidad de limpieza no escala linealmente con volumen historico de `message_id`.

## Dudas de Alto Nivel (Registradas en docs/decisions/)

Ver `docs/decisions/preguntas-arquitectura.md` para decisiones arquitectonicas pendientes.
