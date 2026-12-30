---
name: systematic-debugging
description: Protocolo de 4 fases (reproducir, aislar, diagnosticar, verificar) para depurar fallos sin aplicar parches a ciegas. Úsalo ante cualquier error de código, linter o prueba.
---

# Depuración Sistemática

Antes de editar cualquier línea de código para corregir un fallo, ejecuta estrictamente estas 4 fases:

1. **Reproducir:** Ejecuta el comando mínimo que dispara el fallo y captura el mensaje literal con su ubicación `[archivo:línea]`.
2. **Aislar:** Rastrea el flujo de datos desde el punto de entrada hasta la línea donde ocurre el error. Identifica si es un problema de entrada, lógica, estado o entorno.
3. **Diagnosticar (Causa Raíz):** Formula una sola hipótesis concreta respaldada por evidencia. Prohibido probar cambios aleatorios hasta que "pase".
4. **Corregir y Verificar:** Aplica el cambio mínimo necesario y vuelve a ejecutar la prueba exacta que falló más las pruebas de regresión relacionadas.

**Límite:** Si tras 3 hipótesis no se resuelve, detente y escala el diagnóstico con evidencia al `@orquestador` o al usuario.
