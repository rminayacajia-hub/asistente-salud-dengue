AGENTS.md
# Proyecto
Asistente de Orientación en Salud Pública sobre Dengue y Arbovirosis (Grupo 5)
## Comandos
- Instalar Backend: `pip install -r requirements.txt`
- Levantar Backend en Local: `uvicorn app.main:app --reload --port 8000`
- Probar Backend: `pytest -q` (o `pytest -v` para modo detallado)
## Reglas
- Python 3.12; nada fuera de requirements.
- No modifiques las pruebas sin pedirlo.
- Claves solo en variables de entorno.
- Nunca datos personales reales.
- Usa principios SOLID enfocate en el de responsabilidad única.
- Respetar esta estructura para el proyecto 
```text
proyecto/
├── app/
│   ├── main.py               # FastAPI, rutas
│   ├── schemas.py            # modelos Pydantic
│   ├── services/
│   │   ├── llm.py            # cliente del modelo
│   │   ├── retriever.py      # consulta a la base vectorial
│   │   └── agent.py          # bucle del agente
│   ├── tools/                # una herramienta por archivo
│   └── prompts/              # system_v1.md, system_v2.md ...
├── frontend/                 # Streamlit o web
├── scripts/
│   └── ingest.py             # ingesta reproducible
├── config/                   # tarifas, umbrales, calendarios
├── data/
│   ├── raw/                  # fuentes originales (o enlaces)
│   └── processed/            # fragmentos, si se exportan
├── eval/
│   ├── preguntas.csv         # conjunto de referencia
│   ├── casos_calculo.csv     # si aplica
│   └── run_eval.py
├── tests/                    # pytest
├── docs/
│   ├── 01-propuesta.md ... 09-decisiones.md
│   └── evidencias/semana-1 ... semana-4
├── .env.example
├── .gitignore
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## FRONTERAS DE SEGURIDAD (3 NIVELES)
- **SIEMPRE:** Diagnosticar primero si el proyecto es **Nuevo** o **Existente**, aplicar SOLID (SRP), delegar en los subagentes del plugin local `.agents/plugins/equipo-agentes/agents/`, ejecutar linters/pruebas antes de auditar, usar la escala unificada de severidad (**Crítica / Alta / Media / Baja**) y mantener reportes compactos con coordenadas exactas `[archivo:línea]`.
- **COMPATIBILIDAD POWERSHELL 5.1 (GLOBAL):** Todo agente con `run_command` en Windows debe escribir comandos compatibles con **Windows PowerShell 5.1**: prohibido encadenar con `&&` o `||` (usar `;` y verificar `$LASTEXITCODE` / `$?`) y prohibido asumir utilidades POSIX inexistentes (`head`, `tail`, `rm -rf`, `grep`); usar cmdlets nativos de PowerShell o comandos portables.
- **PREGUNTAR PRIMERO:** Antes de crear/fusionar configuraciones (`AGENTS.md`, subagentes, `settings.json`, `.gitignore`), antes de escribir código (**Compuerta Humana 1**), antes de instalar dependencias, antes de activar servicios con facturación y **antes de cada fase de Git/GitHub ejecutada por `@github` (Compuerta Humana 2)**.
- **NUNCA:**
  - Permitir que `@analista`, `@orquestador`, `@implementador`, `@tester`, `@qa-frontend`, `@seguridad` o `@revisor` ejecuten `git commit`, `git push`, `git merge`, `git tag`, `git branch -d` o despliegues en producción.
  - Ejecutar `@github` automáticamente sin orden explícita del usuario.
  - Ejecutar `git push --force`, `git reset --hard`, comandos destructivos (`rm -rf`, `Remove-Item -Recurse -Force`, `DROP TABLE`) ni leer/imprimir secretos de `.env` o llaves privadas (`serviceAccount*.json`).
  - Superar un **máximo de 3 iteraciones de corrección** en ningún ciclo de validación (`@tester`, `@qa-frontend`, `@seguridad` o `@revisor`). Si al tercer intento persiste un fallo **Crítico**, **Alto** o **Medio**, el flujo debe detenerse obligatoriamente y escalar el diagnóstico al usuario humano.

---

## TOPOLOGÍA DE SUBAGENTES (`.agents/plugins/equipo-agentes/agents/`)

| Subagente | Archivo | Responsabilidad Única (SRP) | Permisos de Escritura |
| :--- | :--- | :--- | :--- |
| **`@analista`** | `.agents/plugins/equipo-agentes/agents/analista.md` | Detecta modo (*Greenfield* vs *Brownfield*), audita entorno, propone calibración de agentes y genera RF/RNF/Mermaid en `docs/`. | **Solo en `docs/`** |
| **`@orquestador`** | `.agents/plugins/equipo-agentes/agents/orquestador.md` | Diseña arquitectura (o plan de migración/mejora) respaldada por fuentes oficiales, gestiona `docs/ESTADO-FLUJO.md` y **detiene el flujo hasta aprobación humana**. | **Solo escribe en `docs/ESTADO-FLUJO.md`** |
| **`@implementador`** | `.agents/plugins/equipo-agentes/agents/implementador.md` | Ejecuta el plan aprobado bajo SOLID y convenciones nativas del proyecto. | **Código de producción y configs aprobadas** |
| **`@tester`** | `.agents/plugins/equipo-agentes/agents/tester.md` | Ejecuta pruebas base (*Baseline*) o amplía `tests/` (solo previa autorización según regla del proyecto) usando mocks aislados. | **Exclusivamente dentro de `tests/`** |
| **`@qa-frontend`** | `.agents/plugins/equipo-agentes/agents/qa-frontend.md` | Audita UI/CSS, consola JS y flujos E2E en navegador real (vía subagente nativo `browser`) o emite `QA-FRONTEND: N/A` si no hay UI. | **Solo lectura / QA Visual** |
| **`@seguridad`** | `.agents/plugins/equipo-agentes/agents/seguridad.md` | Audita vulnerabilidades OWASP, seguridad LLM/RAG/MCP y dependencias. | **Solo lectura / Veredicto AppSec** |
| **`@revisor`** | `.agents/plugins/equipo-agentes/agents/revisor.md` | Audita SOLID, valida todos los veredictos previos y `docs/ESTADO-FLUJO.md` con evidencia literal `[archivo:línea]` y confirma `git status`. | **Solo lectura / Veredicto final** |
| **`@github`** | `.agents/plugins/equipo-agentes/agents/github.md` | **Solo bajo orden explícita del usuario:** gestiona CI/CD (ajuste aditivo en producción), commit/push, merge a rama base, SemVer (`tags`/`releases`), borrado de rama y nueva rama. | **Solo `.github/workflows/`, versión y Git autorizado** |

---

## CONTRATO DE ESTADO Y VEREDICTOS ESTANDARIZADOS

Todo estado persistente se registra en `docs/ESTADO-FLUJO.md` con la siguiente estructura fija:

```markdown
# Estado del Flujo Multi-Agente
- **Rama activa:** `<rama-o-pendiente-git-init>`
- **Modo:** `Greenfield` | `Brownfield`
- **Fase actual:** `<fase>`
- **Iteración:** `Intento X/3`
- **Última actualización:** `<YYYY-MM-DD>`
- **Compuerta Humana 1:** `PENDIENTE` | `APROBADA`
- **Veredictos:**
  - `@tester`: `PENDIENTE` | `TESTS: APROBADOS` | `TESTS: BLOQUEADOS`
  - `@qa-frontend`: `PENDIENTE` | `QA-FRONTEND: APROBADO` | `QA-FRONTEND: BLOQUEADO` | `QA-FRONTEND: N/A`
  - `@seguridad`: `PENDIENTE` | `SEGURIDAD: APROBADA` | `SEGURIDAD: BLOQUEADA`
  - `@revisor`: `PENDIENTE` | `VEREDICTO: APROBADO` | `VEREDICTO: REQUIERE CAMBIOS`
  - `@github`: `PENDIENTE` | `PUBLICADO: vX.Y.Z`
- **Bloqueos activos:** Ninguno | `[archivo:línea]` (Severidad: Crítica/Alta/Media/Baja)
```

---

## FLUJO DE EJECUCIÓN CON COMPUERTAS HUMANAS

1. **Detección de Modo y Auditoría (`@analista`):** Clasifica el proyecto (*Nuevo* vs. *Producción*), propone calibración de agentes si ya existe código, documenta en `docs/` y entrega el handoff a `@orquestador`.
2. **Arquitectura y Recomendación Técnica (`@orquestador`):** Define stack/migración con respaldo de fuentes oficiales y plan por fases. Actualiza `docs/ESTADO-FLUJO.md` y **DETIENE LA EJECUCIÓN.**
3. **Compuerta de Revisión Humana 1 (`STOP`):** Espera aprobación explícita del usuario sobre la calibración de agentes y el plan técnico. Si hubo calibración aprobada, el **Coordinador** la aplica antes de continuar.
4. **Construcción / Refactorización (`@implementador`):** Implementa el plan aprobado cumpliendo SOLID (SRP).
5. **Verificación Funcional (`@tester`):** Valida regresión (*Baseline*), corre linters y pruebas en entorno aislado. Emite `TESTS: APROBADOS` o `TESTS: BLOQUEADOS` (si bloquea, regresa a `@orquestador`, tope 3 iteraciones).
6. **QA Visual y E2E en Navegador (`@qa-frontend`):** Cuando la fase incluya UI, verifica layout, consola JS y flujos reales vía `browser` y emite `QA-FRONTEND: APROBADO` o `QA-FRONTEND: BLOQUEADO` (tope 3 iteraciones); si no aplica UI, emite `QA-FRONTEND: N/A`.
7. **Auditoría de Ciberseguridad (`@seguridad`):** Evalúa OWASP, seguridad LLM/RAG/MCP y dependencias. Emite `SEGURIDAD: APROBADA` o `SEGURIDAD: BLOQUEADA` (tope 3 iteraciones).
   - *Ejecución paralela permitida:* Al ser de **solo lectura**, `@seguridad` puede despacharse **en paralelo / segundo plano** junto con `@tester` o `@qa-frontend` siempre que no compartan archivos ni puertos.
8. **Auditoría Final (`@revisor`):** Verifica SOLID, consistencia de todos los veredictos previos (`TESTS: APROBADOS`, `QA-FRONTEND: APROBADO|N/A`, `SEGURIDAD: APROBADA`), `docs/ESTADO-FLUJO.md` y `git status` limpio de commits/push. Si emite `VEREDICTO: REQUIERE CAMBIOS`, regresa a `@orquestador` (tope 3 iteraciones); si emite **`VEREDICTO: APROBADO`**, **detiene el flujo**.
9. **Publicación, CI/CD, Versionado y Ciclo de Ramas (`@github` — Compuerta Humana 2, SOLO BAJO ORDEN EXPLÍCITA):**
   - Gestión aditiva de `.github/workflows/` + commit y push en rama aislada -> Detección SemVer, merge/pull a rama base (`main`/`develop`), tag y release -> Solicitud de borrado de rama aislada -> Solicitud y creación de nueva rama.

---

## MANTENIMIENTO DE CUSTOMIZACIONES
- Usa `/agy-customizations` para validar manifiestos (`plugin.json`, `SKILL.md`, reglas y rutas de descubrimiento) tras actualizar el entorno.
- Usa `/learn` para convertir soluciones recurrentes, correcciones o convenciones del equipo en reglas o skills locales reutilizables.
