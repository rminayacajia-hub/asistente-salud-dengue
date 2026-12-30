# 00 — Auditoría de Entorno y Diagnóstico Técnico (Brownfield)

- **Proyecto:** Asistente de Orientación en Salud Pública sobre Dengue y Arbovirosis (*GuíaVital* — UNIANDES 2026, Caso 05, Grupo 5)
- **Clasificación del Repositorio:** **Brownfield (Sistema Existente / En Producción)**
- **Versión Actual Detectada:** `1.3.0` (`APP_VERSION` en `app/main.py:56` · Tag Git `v1.3.0`)
- **Rama Activa en Auditoría:** `chore/integrar-subagentes`
- **Responsable:** Subagente `@analista`

---

## 1. Inventario Tecnológico Real Detectado

| Capa / Dimensión | Tecnología / Evidencia Real | Ubicación / Comando |
| :--- | :--- | :--- |
| **Lenguaje Objetivo** | Python 3.12 (regla `AGENTS.md`, `Dockerfile`, CI). *En host local: Python `3.11.9` en PATH, sin `.venv` activo.* | `AGENTS.md`, `Dockerfile:14`, `.github/workflows/semver.yml:29` |
| **Backend API** | FastAPI `>=0.115.0`, Uvicorn `[standard]>=0.30.0`, Pydantic `>=2.9.0`, `python-dotenv`, `httpx` | `app/main.py` · `uvicorn app.main:app --reload --port 8000` |
| **Frontend UI** | Streamlit `>=1.38.0` (desacoplado, consume API vía HTTP con `requests` y `BACKEND_URL`) | `frontend/app.py` · `streamlit run frontend/app.py` (`:8501`) |
| **Proveedores LLM** | SDK `openai>=1.50.0` (Chat Completions): Google Gemini (principal), Groq (respaldo) y servidor local simulado (`:8099`) | `app/config.py`, `app/services/llm.py`, `scripts/servidor_simulado.py` |
| **RAG y Base Vectorial** | ChromaDB `>=1.5.0` con embeddings locales ONNX (`all-MiniLM-L6-v2`), colección `dengue_ops_msp`, persistido en `data/index/` | `scripts/ingest.py`, `app/services/retriever.py`, `config/umbrales.json` |
| **Agente y Herramientas Deterministas** | Orquestador (`MAX_ITERACIONES_AGENTE = 3`) + triaje booleano de signos de alarma + directorio GeoSalud tabular | `app/services/agent.py`, `app/tools/evaluacion.py`, `app/tools/geosalud.py`, `data/geosalud_ecuador.json` |
| **Prompts Versionados** | Plantillas Markdown (`system_v1.md`, `system_v2.md`, `system_v3.md`; activa: `system_v3`) | `app/prompts/` |
| **Evaluación RAG / Seguridad** | Suite de evaluación reproducible y casos de prueba clínicos/seguros | `eval/run_eval.py`, `eval/preguntas.csv`, `eval/casos_calculo.csv`, `eval/pruebas_comportamiento_seguro.json` |
| **Pruebas Automatizadas** | `pytest>=8.0.0` (9 módulos en `tests/` + fixture `autouse` en `tests/conftest.py` que genera el índice RAG si falta) | `pytest -q` / `pytest -v` |
| **CI/CD y Versionado** | GitHub Actions: `.github/workflows/semver.yml` (en PRs sobre `app/**`: ingesta RAG, `pytest -q`, `scripts/semver_bumper.py`, bump de `APP_VERSION` en `app/main.py` y tag) | `.github/workflows/semver.yml`, `scripts/semver_bumper.py` |
| **Contenerización** | Docker (`python:3.12-slim`), pre-construcción de índice RAG en build, `HEALTHCHECK` en `/health` | `Dockerfile` |
| **Linters y Escáneres** | **Ausentes** en `requirements.txt` y en host local (`ruff`, `flake8`, `mypy`, `pip-audit`, `bandit` no instalados) | `requirements.txt` |
| **Firebase** | **NO APLICA.** Confirmada ausencia total de `firebase.json`, `.firebaserc`, `firestore.rules`, `storage.rules`, `apphosting.yaml` y SDKs de Firebase | Raíz del repositorio y `requirements.txt` |

---

## 2. Auditoría de Seguridad del Entorno y Preparación para Producción (`production-audit`)

> **Production audit:** `74/100` — *Launchable With Caveats*. El núcleo funcional, el triaje determinista, el `Dockerfile` y la higiene básica de secretos están operativos, pero existen brechas de configuración por defecto, cobertura de CI y ausencia de linters/escáneres automáticos.

### 2.1 Verificación de Archivos de Seguridad
- **`.vscode/settings.json`:** Presente y endurecido (`antigravity.agent.terminal.autoApprove: false`, `denyList` bloqueando comandos destructivos y lectura de `.env`, `allowList` acotada a lectura de Git).
- **`.gitignore`:** Presente; protege `.env`, `.env.local`, `.env.*.local`, `*.pem`, `*.key`, `data/chroma/`, `data/index/`, `logs/`, `__pycache__/`. *Mejora preventiva:* no incluye explícitamente `serviceAccount*.json`.
- **`.env.example`:** Presente y sin secretos reales.
- **Políticas preexistentes detectadas:** `AGENTS.md` (reglas del curso/equipo: Python 3.12, nada fuera de `requirements.txt`, no modificar pruebas sin pedirlo, nunca datos personales reales, estructura fija de carpetas) y `.github/copilot-instructions.md` (Conventional Commits en español + pie obligatorio UNIANDES: `Hecho con asistencia de IA; revisado por: [Nombre del integrante]`).

### 2.2 Hallazgos de Riesgo Operativo y Seguridad (Evidencia Local)
1. **[Alta] CORS permisivo en valor por defecto (`config/settings.py:55` + `app/main.py:76`):** `ALLOWED_ORIGINS` por defecto incluye el comodín `*` junto con `allow_credentials=True` en `CORSMiddleware`. Si se despliega sin definir `ALLOWED_ORIGINS` en el entorno, expone una configuración CORS insegura.
2. **[Media] Dependencia implícita no declarada (`frontend/app.py:10` vs `requirements.txt`):** `frontend/app.py` importa `requests`, pero `requests` no está declarado en `requirements.txt` (depende de resolución transitiva).
3. **[Media] Cobertura parcial de CI/CD (`.github/workflows/semver.yml:8-9`):** El único workflow existente se dispara solo ante cambios en `app/**` durante PRs y no ejecuta linters ni auditoría de dependencias (`pip-audit`), ni valida cambios en `frontend/`, `scripts/` o `config/`.
4. **[Media] Desalineación de variables RAG (`.env.example:34-36` y `config/settings.py:34-36` vs `scripts/ingest.py:29-32` y `config/umbrales.json:3-8`):** `.env.example` y `config/settings.py` declaran `CHROMA_PERSIST_DIR=data/chroma` y `CHROMA_COLLECTION_NAME=dengue_msp_ops_knowledge`, mientras que la ingesta y el retriever reales operan sobre `data/index` y la colección `dengue_ops_msp` (con embeddings ONNX locales, no `models/text-embedding-004`).
5. **[Baja] Desfase de versión en documentación (`README.md:27` vs `app/main.py:56`):** `README.md` reporta versión `1.1.0` mientras el código y los tags están en `1.3.0`.
6. **[Baja] Rate limiting en memoria (`app/main.py:82-109`):** `_REGISTRO_SOLICITUDES_IP` funciona en proceso único y no limpia claves de IPs inactivas a largo plazo.

---

## 3. Propuesta de Calibración de Subagentes (`.agents/plugins/equipo-agentes/agents/*.md`)

> **Nota:** Esta propuesta requiere aprobación humana en la **Compuerta Humana 1** antes de que el Coordinador aplique cualquier cambio sobre los manifiestos de subagentes.

| Subagente | Archivo | Ajustes Propuestos al Stack Real | Prioridad |
| :--- | :--- | :--- | :---: |
| **`@tester`** | `.agents/plugins/equipo-agentes/agents/tester.md` | 1) Alinear con la regla obligatoria de `AGENTS.md`: **PROHIBIDO modificar o añadir archivos en `tests/` sin autorización explícita del usuario** (sobrescribiendo la cláusula genérica de ampliar suites). 2) Fijar comandos reales: `pytest -q` (rápido) / `pytest -v` (detallado) y prerrequisito `python scripts/ingest.py` (o fixture `tests/conftest.py`). 3) Documentar que no existen linters instalados (`ruff`/`mypy` fuera de `requirements.txt`) y que Firebase Emulator Suite es `N/A`. 4) Reforzar comandos compatibles con Windows PowerShell 5.1. | **Crítica** |
| **`@implementador`** | `.agents/plugins/equipo-agentes/agents/implementador.md` | 1) Marcar Laravel, Angular, PHP, TypeScript y todo el bloque Firebase/`firestore-rules-author` como `N/A`. 2) Fijar stack y convenciones reales: Python 3.12, FastAPI, Pydantic v2, Streamlit (`frontend/app.py`), ChromaDB ONNX (`data/index/`, `scripts/ingest.py`), `config/umbrales.json` y el principio rector *«El modelo propone, el código dispone»*. 3) Incorporar restricciones de `AGENTS.md`: **nada fuera de `requirements.txt`**, nunca datos personales reales y respetar la estructura fija de carpetas (`app/`, `frontend/`, `scripts/`, `config/`, `data/`, `eval/`, `tests/`, `docs/`). | **Alta** |
| **`@orquestador`** | `.agents/plugins/equipo-agentes/agents/orquestador.md` | 1) Marcar Firebase y MCP como `N/A` salvo solicitud explícita. 2) Fijar arquitectura base real (FastAPI + Streamlit + OpenAI SDK Gemini/Groq + ChromaDB ONNX + herramientas deterministas en `app/tools/`). 3) Incorporar en planes Brownfield las restricciones de `AGENTS.md` (no añadir dependencias fuera de `requirements.txt` ni modificar `tests/` sin aprobación) y compatibilidad Windows PowerShell 5.1. | **Alta** |
| **`@seguridad`** | `.agents/plugins/equipo-agentes/agents/seguridad.md` | 1) Marcar la auditoría de Firebase (`firestore.rules`, `storage.rules`, `firebase-security-rules-auditor`) como `N/A`. 2) Enfocar en OWASP Top 10 + OWASP LLM Top 10: Prompt Injection en `app/prompts/system_v3.md` y RAG (`app/services/retriever.py`), CORS/Rate Limiting (`app/main.py`, `config/settings.py`), validación Pydantic (`app/schemas.py`) y cumplimiento LOPDP (cero PII real). 3) Aclarar que `pip-audit` no está instalado localmente; auditar `requirements.txt` manualmente o pedir autorización antes de ejecutar escáneres externos. | **Alta** |
| **`@github`** | `.agents/plugins/equipo-agentes/agents/github.md` | 1) Respetar `.github/workflows/semver.yml` existente (solo ajustes aditivos con aprobación; evitar duplicar bumps/tags que ya automatiza el workflow en PRs sobre `app/**`). 2) Fijar archivo de versionado real: `app/main.py` (`APP_VERSION`) gestionado por `scripts/semver_bumper.py` (en lugar de `package.json`/`pyproject.toml`). 3) Integrar `.github/copilot-instructions.md`: Conventional Commits en español + pie obligatorio UNIANDES (`Hecho con asistencia de IA; revisado por: [Nombre del integrante]`). 4) Marcar despliegue Firebase como `N/A` y reforzar PowerShell 5.1. | **Alta** |
| **`@qa-frontend`** | `.agents/plugins/equipo-agentes/agents/qa-frontend.md` | 1) Calibrar para la UI real en **Streamlit**: archivo único `frontend/app.py`. 2) Definir arranque dual en local: Terminal 1 `uvicorn app.main:app --reload --port 8000` y Terminal 2 `streamlit run frontend/app.py` (`http://localhost:8501`). 3) Definir flujos críticos E2E a verificar: indicador `/health` en sidebar, consulta al chat (`/api/chat`), renderizado de alerta roja determinista de signos de alarma y consulta GeoSalud (`/api/geosalud/centros`). 4) Corregir referencia de requerimientos de `docs/01-requerimientos-e-historias.md` a `docs/02-requisitos.md`. | **Media** |
| **`@revisor`** | `.agents/plugins/equipo-agentes/agents/revisor.md` | 1) Incorporar en su checklist el cumplimiento estricto de `AGENTS.md`: estructura obligatoria de carpetas, «nada fuera de `requirements.txt`», «no modificar `tests/` sin permiso» y principio *«El modelo propone, el código dispone»* (SRP entre `app/main.py`, `app/services/` y `app/tools/`). 2) Mantener regla de citas literales `[archivo:línea]` y verificación de `git status` en PowerShell 5.1. | **Media** |
| **`@analista`** | `.agents/plugins/equipo-agentes/agents/analista.md` | 1) Marcar auditoría Firebase como `N/A` en este repositorio. 2) Alinear convención de documentación con los archivos ya existentes en `docs/` (`01-propuesta.md` a `09-decisiones.md`) para evitar colisiones de nombres con `01-requerimientos-e-historias.md` y `02-arquitectura-y-flujos.md`. | **Baja** |

---

## 4. Handoff al `@orquestador`

- **Modo detectado:** `Brownfield` (Sistema Existente / En Producción, v`1.3.0`).
- **Documento generado:** `docs/00-auditoria-entorno.md` (sin modificar documentos previos en `docs/`).
- **Requiere calibración de agentes:** **Sí** (8 subagentes en `.agents/plugins/equipo-agentes/agents/*.md`, priorizando `@tester`, `@implementador`, `@orquestador`, `@seguridad` y `@github`).
- **Siguiente paso sugerido:** `@orquestador` debe revisar esta auditoría, inicializar `docs/ESTADO-FLUJO.md` y presentar la propuesta de calibración al usuario humano en la **Compuerta Humana 1** antes de aplicar modificaciones.
