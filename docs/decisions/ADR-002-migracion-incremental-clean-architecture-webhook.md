# ADR-002: Migracion Incremental a Clean Architecture para Webhook

## Estado
- Fecha: 2026-03-19
- Estado: Aceptada
- Decisores: Usuario + Agente (decision-helper)

## Contexto
El proyecto ya define carpetas por capas (`entities`, `use_cases`, `interface_adapters`, `infrastructure`), pero la logica principal del webhook todavia reside en `run.py`.
Esto incrementa acoplamiento al framework HTTP y dificulta evolucionar pruebas unitarias sobre reglas de negocio.

## Decision
Opcion seleccionada: Enfoque incremental.

Justificacion:
- Reduce riesgo frente a una migracion completa en una sola iteracion.
- Permite mantener el servicio funcionando mientras se extraen responsabilidades por etapas.
- Aprovecha la estructura existente de carpetas sin sobre-ingenieria temprana.

## Consecuencias

### Positivas
- Mejor testabilidad por separacion progresiva de responsabilidades.
- Menor acoplamiento de reglas de negocio a Flask.
- Plan ejecutable por iteraciones pequenas y validables.

### Negativas / Trade-offs
- Durante un periodo coexistira codigo en `run.py` y codigo por capas.
- Requiere disciplina para completar iteraciones y evitar quedar a mitad del refactor.

## Alternativas Rechazadas

### Opcion A: Migracion inmediata por capas completas
Por que se rechazo:
- Mayor riesgo operativo y tecnico para el estado actual del proyecto.
- Elevado esfuerzo inicial sin necesidad inmediata.

### Opcion C: Mantener monolito actual
Por que se rechazo:
- Mantiene deuda tecnica y limita escalabilidad de mantenibilidad/pruebas.

## Implementacion
- Plan de accion: Ver `docs/todo.md`.
- Fecha estimada: 2026-03-20
- Responsable: Equipo backend

## Notas
- Priorizar extraccion de casos de uso del webhook y adaptadores de entrada/salida.
- Mantener `run.py` como bootstrap y wiring de dependencias.
