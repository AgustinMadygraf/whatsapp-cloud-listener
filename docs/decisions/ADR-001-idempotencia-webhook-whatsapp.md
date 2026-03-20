# ADR-001: Estrategia de Idempotencia para Eventos de WhatsApp

## Estado
- Fecha: 2026-03-19
- Estado: Aceptada
- Decisores: Usuario + Agente (decision-helper)

## Contexto
El endpoint `POST /webhook` valida firma pero no evita reprocesar el mismo `msg.id`.
WhatsApp puede reenviar eventos por reintentos de entrega o latencias de red. Sin control
de idempotencia, un mismo evento puede generar efectos duplicados cuando exista logica
de negocio real (persistencia, notificaciones, integraciones externas).

El proyecto actualmente no tiene base de datos ni mecanismo distribuido compartido.

## Decision
Opcion seleccionada: Cache en memoria con TTL por `msg.id`.

Justificacion:
- Menor complejidad tecnica y operativa para el estado actual del proyecto.
- Implementacion rapida con bajo costo de mantenimiento inmediato.
- Suficiente para una primera etapa con una unica instancia de aplicacion.
- Evita introducir infraestructura adicional antes de validar volumen y necesidades reales.

## Consecuencias

### Positivas
- Implementacion simple y rapida de deduplicacion temporal.
- Sin dependencia externa adicional.
- Facil de iterar y reemplazar por una opcion distribuida en el futuro.

### Negativas / Trade-offs
- Solo cubre una instancia de proceso.
- Se pierde estado al reiniciar la aplicacion.
- Puede reprocesar eventos duplicados en despliegues con multiples replicas.

## Alternativas Rechazadas

### Opcion B: Redis con TTL por `msg.id`
Por que se rechazo:
- Considerada sobre-ingenieria para la etapa actual del proyecto.
- Introduce costo operativo (infraestructura y observabilidad de Redis) antes de necesitarlo.

### Opcion C: Persistencia en DB con constraint unico por `msg.id`
Por que se rechazo:
- Mayor costo de implementacion y operacion para un caso de deduplicacion temporal.
- Sobredimensiona la necesidad actual frente a un store TTL especializado.

## Implementacion
- Plan de accion: Ver `docs/todo.md`.
- Fecha estimada: 2026-03-20
- Responsable: Equipo backend

## Notas
- Definir una estructura de cache TTL en memoria y encapsularla en un componente para facilitar migracion futura.
- Establecer criterio de migracion a Redis: multiples instancias, reinicios frecuentes o evidencia de duplicados en produccion.
