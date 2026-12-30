---
name: verification-loop
description: "Sistema de verificación integral para sesiones de Antigravity IDE. Úsalo para comprobar compilación, tipado, linting, pruebas, escaneo básico de seguridad y revisión de diffs antes de dar una tarea por completada."
license: MIT
metadata:
  origin: ECC
---

# Verification Loop Skill

Sistema integral de verificación de calidad previo a la entrega o integración de cambios.

## Cuándo usarlo

Aplica este skill:
- Al completar una funcionalidad o un cambio significativo de código
- Antes de crear un PR o cerrar una fase de validación
- Cuando necesites confirmar que todas las puertas de calidad pasan
- Después de una refactorización

## Fases de verificación

### Fase 1: Build Verification
```bash
# JavaScript/TypeScript
npm run build 2>&1 | tail -20
# O
pnpm build 2>&1 | tail -20
```

Si la compilación falla, **detente y corrige** antes de continuar. (En stacks sin paso de compilación, como Python o PHP puro, verifica sintaxis o arranque equivalente).

### Fase 2: Type Check
```bash
set -o pipefail
# Proyectos TypeScript
npx --no-install tsc --noEmit 2>&1 | head -30

# Proyectos Python
pyright . 2>&1 | head -30
```

Reporta todos los errores de tipado con `[archivo:línea]`. Corrige los críticos antes de continuar.

### Fase 3: Lint Check
```bash
# JavaScript/TypeScript
npm run lint 2>&1 | head -30

# Python
ruff check . 2>&1 | head -30
```

### Fase 4: Test Suite
```bash
# Ejecutar pruebas con cobertura (ajusta al framework del proyecto)
npm run test -- --coverage 2>&1 | tail -50
```

Reporta:
- Total tests: X
- Passed: X
- Failed: X
- Coverage: X% (objetivo recomendado: 80% mínimo)

### Fase 5: Security Scan
```bash
# Búsqueda rápida de secretos expuestos
grep -rn "sk-" --include="*.ts" --include="*.js" . 2>/dev/null | head -10
grep -rn "api_key" --include="*.ts" --include="*.js" . 2>/dev/null | head -10

# Búsqueda de console.log residuales
grep -rn "console.log" --include="*.ts" --include="*.tsx" src/ 2>/dev/null | head -10
```

### Fase 6: Diff Review
```bash
# Revisar qué cambió
git diff --stat
git diff HEAD~1 --name-only
```

Revisa cada archivo modificado para detectar:
- Cambios no intencionados fuera de alcance
- Manejo de errores faltante
- Casos borde (*edge cases*) no cubiertos

## Formato de salida

Tras ejecutar las fases aplicables, genera este reporte:

```text
VERIFICATION REPORT
==================

Build:     [PASS/FAIL/N/A]
Types:     [PASS/FAIL/N/A] (X errors)
Lint:      [PASS/FAIL] (X warnings)
Tests:     [PASS/FAIL] (X/Y passed, Z% coverage)
Security:  [PASS/FAIL] (X issues)
Diff:      [X files changed]

Overall:   [READY/NOT READY] for PR

Issues to Fix:
1. [archivo:línea] ...
2. [archivo:línea] ...
```

## Modo continuo

En sesiones largas, realiza una verificación breve cada 15 minutos o tras cambios importantes:

```markdown
Puntos de control recomendados:
- Al completar cada función
- Al terminar un componente o módulo
- Antes de pasar a la siguiente tarea
```