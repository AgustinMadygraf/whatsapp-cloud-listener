# Agenda de Tareas Backend (`docs/todo.md`)

Backlog activo. Las tareas cerradas se registran en `docs/todo.done.md`.

## Tareas Pendientes

### [critica] Exposicion de endpoint administrativo sin autenticacion
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/flask/webhook_routes.py:80`
- Riesgo: Cualquier cliente que alcance la URL publica puede consultar mensajes recibidos (`/admin/messages`), incluyendo PII cuando `include_sensitive=1`.
- Impacto: Fuga de datos de usuarios (telefonos y texto), riesgo legal/compliance y exposicion de informacion sensible.
- Evidencia: Ruta `@webhook_bp.get("/admin/messages")` sin authn/authz y soporte explicito de `include_sensitive`.
- Recomendacion: Proteger el endpoint con autenticacion fuerte (token interno o mTLS) y deshabilitar `include_sensitive` fuera de entorno local.
- Criterio de aceptacion: `GET /admin/messages` responde `401/403` sin credencial valida; `include_sensitive=1` solo funciona en entorno autorizado.

### [alta] Túnel publico habilitado por defecto en configuracion
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/settings/config.py:10`
- Riesgo: `NGROK_ENABLED = True` publica el servicio automaticamente al iniciar.
- Impacto: Aumenta superficie de ataque, expone endpoints internos accidentalmente y puede facilitar scraping/exploracion externa.
- Evidencia: Constante global `NGROK_ENABLED = True` consumida por `is_ngrok_enabled()`.
- Recomendacion: Cambiar default a `False` y habilitar explicitamente solo para desarrollo controlado.
- Criterio de aceptacion: El arranque por defecto no abre tunel publico; solo se habilita mediante configuracion consciente.

### [alta] Cliente HTTP saliente sin timeout ni manejo de errores de red
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/interface_adapters/gateways/whatsapp_cloud_api_gateway.py:45`
- Riesgo: `urlopen` sin timeout puede bloquear hilos ante latencia/red colgada; excepciones de red no controladas pueden romper flujo.
- Impacto: Degradacion de disponibilidad, latencias extremas y fallos no controlados en envio saliente.
- Evidencia: Llamada `urlopen(request)` sin parametro `timeout` y sin `try/except` de `URLError/HTTPError`.
- Recomendacion: Establecer timeout explicito y mapear errores de red a excepciones de dominio/controladas con logging acotado.
- Criterio de aceptacion: El envio saliente falla en tiempo acotado (p.ej. <=10s) y retorna error controlado sin bloquear indefinidamente.

### [media] Acceso directo a variables de entorno dentro de handlers HTTP
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/flask/webhook_routes.py:64`
- Riesgo: Si falta una variable en runtime (`VERIFY_TOKEN` o `APP_SECRET`), el handler puede disparar error no controlado.
- Impacto: Respuestas `500` inesperadas y menor resiliencia operativa bajo misconfiguracion.
- Evidencia: Uso de `os.environ["VERIFY_TOKEN"]` y `os.environ["APP_SECRET"]` dentro de las rutas.
- Recomendacion: Resolver configuracion al iniciar app y fallar temprano en bootstrap, evitando lecturas directas en cada request.
- Criterio de aceptacion: Sin variables requeridas, la app no inicia; rutas no acceden directamente a `os.environ[...]`.

### [media] Sin rate limiting en endpoints publicos de webhook
- Skill origen: `skill-backend-code-audit`
- Ubicacion: `src/infrastructure/flask/webhook_routes.py`
- Riesgo: Endpoint expuesto a abuso de trafico (flooding), especialmente con tunel publico.
- Impacto: Consumo excesivo de CPU/memoria, degradacion de respuesta y posibles caidas.
- Evidencia: No existe control de frecuencia por IP/token en `GET/POST /webhook` ni en `/admin/messages`.
- Recomendacion: Incorporar rate limiting por ruta (al menos `POST /webhook` y `/admin/messages`) con umbrales conservadores.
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
