"""
Frontend Streamlit - GuíaVital (Orientación Preventiva en Salud Pública).
Arquitectura desacoplada: interfaz ciudadana minimalista conectada a la API de orientación.
"""
import json
import os
import re
import requests
import streamlit as st
import streamlit.components.v1 as components

# ==============================================================================
# 1. CONFIGURACIÓN DE PÁGINA, ESTILOS ESTÁTICOS Y VALIDACIÓN SEGURA
# ==============================================================================
st.set_page_config(
    page_title="GuíaVital | Orientación en Salud",
    page_icon="🩺",
    layout="centered",
    initial_sidebar_state="expanded",
)

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

_REGEX_URL_WA_CLIENTE = re.compile(
    r"^https://wa\.me/593(?:9\d{8}|[2-7]\d{7})\?text=[A-Za-z0-9%._~-]+$"
)
_REGEX_URL_TEL_CLIENTE = re.compile(r"^tel:\+593(?:9\d{8}|[2-7]\d{7})$")

# Variables CSS 100% estáticas por tema (sin interpolar jamás entradas de usuario).
_CSS_VARS_CLARO = """
<style>
:root {
    --gv-bg: #F8FAFC;
    --gv-surface: #FFFFFF;
    --gv-surface-alt: #F1F5F9;
    --gv-text: #0F172A;
    --gv-muted: #475569;
    --gv-border: #CBD5E1;
    --gv-input-border: #94A3B8;
    --gv-accent: #0F766E;
    --gv-accent-soft: #CCFBF1;
    --gv-accent-ring: rgba(15, 118, 110, 0.20);
    --gv-shadow: rgba(15, 23, 42, 0.08);
}
</style>
"""

_CSS_VARS_OSCURO = """
<style>
:root {
    --gv-bg: #0B1120;
    --gv-surface: #111827;
    --gv-surface-alt: #1E293B;
    --gv-text: #F1F5F9;
    --gv-muted: #94A3B8;
    --gv-border: #334155;
    --gv-input-border: #475569;
    --gv-accent: #14B8A6;
    --gv-accent-soft: rgba(20, 184, 166, 0.16);
    --gv-accent-ring: rgba(20, 184, 166, 0.25);
    --gv-shadow: rgba(0, 0, 0, 0.35);
}
</style>
"""

_CSS_VARS_SISTEMA = """
<style>
:root {
    --gv-bg: #F8FAFC;
    --gv-surface: #FFFFFF;
    --gv-surface-alt: #F1F5F9;
    --gv-text: #0F172A;
    --gv-muted: #475569;
    --gv-border: #CBD5E1;
    --gv-input-border: #94A3B8;
    --gv-accent: #0F766E;
    --gv-accent-soft: #CCFBF1;
    --gv-accent-ring: rgba(15, 118, 110, 0.20);
    --gv-shadow: rgba(15, 23, 42, 0.08);
}
@media (prefers-color-scheme: dark) {
    :root {
        --gv-bg: #0B1120;
        --gv-surface: #111827;
        --gv-surface-alt: #1E293B;
        --gv-text: #F1F5F9;
        --gv-muted: #94A3B8;
        --gv-border: #334155;
        --gv-input-border: #475569;
        --gv-accent: #14B8A6;
        --gv-accent-soft: rgba(20, 184, 166, 0.16);
        --gv-accent-ring: rgba(20, 184, 166, 0.25);
        --gv-shadow: rgba(0, 0, 0, 0.35);
    }
}
</style>
"""

_TEMAS_CSS = {
    "Claro": _CSS_VARS_CLARO,
    "Oscuro": _CSS_VARS_OSCURO,
    "Sistema": _CSS_VARS_SISTEMA,
}

# Hoja de estilos base 100% estática que consume las variables del tema activo.
_CSS_BASE_ESTATICO = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

/* Ocultar chrome de desarrollador manteniendo visible el control del sidebar */
[data-testid="stDeployButton"],
[data-testid="stToolbar"],
#MainMenu,
footer {
    display: none !important;
    visibility: hidden !important;
}

[data-testid="collapsedControl"] {
    display: flex !important;
    visibility: visible !important;
    color: var(--gv-text) !important;
}

/* Fondos principales y barra inferior */
.stApp,
[data-testid="stApp"],
[data-testid="stAppViewContainer"],
[data-testid="stHeader"],
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background: var(--gv-bg) !important;
    background-color: var(--gv-bg) !important;
    color: var(--gv-text) !important;
}

/* Contenedor principal limpio y centrado */
.block-container {
    max-width: 860px !important;
    padding-top: 2rem !important;
    padding-bottom: 2.5rem !important;
}

/* Barra lateral limpia con borde sutil */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    background-color: var(--gv-surface) !important;
    border-right: 1px solid var(--gv-border) !important;
    color: var(--gv-text) !important;
}

/* Tipografía coherente con contraste WCAG AA */
[data-testid="stAppViewContainer"] h1,
[data-testid="stAppViewContainer"] h2,
[data-testid="stAppViewContainer"] h3,
[data-testid="stAppViewContainer"] p,
[data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] label,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
[role="dialog"] h1,
[role="dialog"] h2,
[role="dialog"] h3,
[role="dialog"] p,
[role="dialog"] li,
[role="dialog"] label {
    color: var(--gv-text);
}

[data-testid="stCaptionContainer"] p {
    color: var(--gv-muted) !important;
}

/* Modales nativos */
[role="dialog"] {
    background-color: var(--gv-surface) !important;
    border: 1px solid var(--gv-border) !important;
    color: var(--gv-text) !important;
}

/* Hero Header minimalista */
.gv-hero {
    background: var(--gv-surface);
    border: 1px solid var(--gv-border);
    border-radius: 16px;
    padding: 1.35rem 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 1px 3px var(--gv-shadow);
}

.gv-badge {
    display: inline-block;
    background: var(--gv-accent-soft);
    color: var(--gv-accent);
    font-size: 0.78rem;
    font-weight: 600;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    margin-bottom: 0.5rem;
}

.gv-title {
    margin: 0 0 0.35rem 0;
    font-size: 1.65rem;
    font-weight: 700;
    color: var(--gv-text) !important;
    line-height: 1.2;
}

.gv-subtitle {
    margin: 0;
    font-size: 0.95rem;
    color: var(--gv-muted) !important;
    line-height: 1.5;
}

/* Burbujas de chat con bordes suaves y sombra sutil */
[data-testid="stChatMessage"] {
    background-color: var(--gv-surface) !important;
    border: 1px solid var(--gv-border) !important;
    border-radius: 14px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 1px 3px var(--gv-shadow);
}

/* Caja de texto del chat (borde bien visible y foco destacado) */
[data-testid="stChatInput"],
[data-testid="stBottom"] [data-testid="stChatInput"] {
    background: transparent !important;
}

[data-testid="stChatInput"] > div,
[data-testid="stBottom"] [data-testid="stChatInput"] > div,
[data-testid="stChatInput"] [data-baseweb="textarea"] {
    background-color: var(--gv-surface) !important;
    border: 1.5px solid var(--gv-input-border) !important;
    border-radius: 14px !important;
    box-shadow: 0 2px 8px var(--gv-shadow) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
}

[data-testid="stChatInput"] > div:focus-within,
[data-testid="stBottom"] [data-testid="stChatInput"] > div:focus-within,
[data-testid="stChatInput"] [data-baseweb="textarea"]:focus-within {
    border-color: var(--gv-accent) !important;
    box-shadow: 0 0 0 3px var(--gv-accent-ring) !important;
}

[data-testid="stChatInput"] textarea {
    color: var(--gv-text) !important;
    caret-color: var(--gv-accent) !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: var(--gv-muted) !important;
    opacity: 1 !important;
}

/* Inputs de texto, selectbox y expanders */
[data-testid="stExpander"] {
    background-color: var(--gv-surface-alt) !important;
    border: 1px solid var(--gv-border) !important;
    border-radius: 12px !important;
}

[data-testid="stTextInput"] input,
[data-baseweb="select"] > div {
    background-color: var(--gv-surface-alt) !important;
    color: var(--gv-text) !important;
    border-color: var(--gv-input-border) !important;
}

/* Botones modernos y accesibles */
.stButton > button,
.stLinkButton > a {
    border-radius: 10px !important;
    transition: all 0.18s ease !important;
    font-weight: 500 !important;
    background-color: var(--gv-surface) !important;
    color: var(--gv-text) !important;
    border: 1px solid var(--gv-border) !important;
}

.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
.stLinkButton > a[kind="primary"] {
    background-color: var(--gv-accent) !important;
    color: #FFFFFF !important;
    border-color: var(--gv-accent) !important;
}

.stButton > button[kind="primary"] p,
.stButton > button[data-testid="stBaseButton-primary"] p {
    color: #FFFFFF !important;
}

.stButton > button:hover,
.stLinkButton > a:hover {
    transform: translateY(-1px);
    border-color: var(--gv-accent) !important;
    box-shadow: 0 2px 6px var(--gv-shadow);
}

/* Pie de copyright en barra lateral */
.gv-copyright {
    font-size: 0.78rem;
    color: var(--gv-muted) !important;
    text-align: center;
    margin-top: 0.75rem;
}
</style>
"""

if "tema_apariencia" not in st.session_state:
    st.session_state.tema_apariencia = "Claro"

st.markdown(
    _TEMAS_CSS.get(st.session_state.tema_apariencia, _CSS_VARS_CLARO),
    unsafe_allow_html=True,
)
st.markdown(_CSS_BASE_ESTATICO, unsafe_allow_html=True)

_NOMBRES_PROVEEDOR = {
    "gemini": "Gemini",
    "groq": "Groq",
    "simulado": "Simulado",
}

_MENSAJE_BIENVENIDA = {
    "role": "assistant",
    "content": (
        "¡Hola! Soy **GuíaVital**, tu asistente virtual de orientación preventiva en salud. "
        "Puedes consultarme sobre prevención, cuidados en el hogar, signos de alarma o centros de salud cercanos. "
        "¿En qué te puedo ayudar hoy?"
    ),
    "alerta": False,
    "derivar_a": None,
    "fuentes": [],
    "proveedor": None,
    "accion_pendiente": None,
}

_CHIPS_CONSULTA_RAPIDA = (
    ("🩺 Signos de alarma", "¿Cuáles son los signos de alarma del dengue?"),
    ("💊 Medicamentos a evitar", "¿Qué medicamentos debo evitar si tengo síntomas?"),
    ("🏥 Hospitales en Guayaquil", "¿Dónde puedo acudir en Guayaquil por emergencia?"),
    ("📲 Avisar a un familiar", "Por favor envía un mensaje por WhatsApp a mi familiar"),
)


def _es_url_notificacion_segura(url: object) -> bool:
    """Valida con regex estricto que la URL pertenezca únicamente a wa.me o tel:+ Ecuador."""
    if not isinstance(url, str):
        return False
    return bool(_REGEX_URL_WA_CLIENTE.fullmatch(url) or _REGEX_URL_TEL_CLIENTE.fullmatch(url))


# ==============================================================================
# 2. FUNCIONES AUXILIARES DE COMUNICACIÓN CON EL SERVICIO DE ORIENTACIÓN
# ==============================================================================
def consultar_asistente(mensaje: str, historial: list[dict]) -> dict:
    """Envía la consulta del ciudadano al servicio de orientación y devuelve la respuesta."""
    payload = {
        "mensaje": mensaje,
        "historial": [
            {"rol": m["role"], "contenido": m["content"]}
            for m in historial[-6:]
        ],
    }
    try:
        respuesta = requests.post(
            f"{BACKEND_URL}/api/chat",
            json=payload,
            timeout=60,
        )
        if respuesta.status_code == 200:
            return {"exito": True, "datos": respuesta.json()}
        if respuesta.status_code == 503:
            detalle = respuesta.json().get(
                "detail",
                "El servicio de orientación está temporalmente saturado. Por favor, intenta nuevamente en unos instantes.",
            )
            return {"exito": False, "error": detalle}
        return {
            "exito": False,
            "error": "No fue posible procesar tu consulta en este momento. Por favor, intenta nuevamente más tarde.",
        }
    except requests.exceptions.ConnectionError:
        return {
            "exito": False,
            "error": "El servicio de orientación no está disponible en este momento. Por favor, intenta nuevamente en unos instantes.",
        }
    except requests.exceptions.Timeout:
        return {
            "exito": False,
            "error": "La respuesta está tardando más de lo habitual. Por favor, intenta nuevamente.",
        }
    except Exception:
        return {
            "exito": False,
            "error": "Ocurrió un inconveniente inesperado al consultar. Por favor, intenta nuevamente.",
        }


def obtener_centros_salud(termino: str = "") -> list[dict]:
    """Consulta el directorio de establecimientos de salud disponibles por ciudad o provincia."""
    try:
        url = f"{BACKEND_URL}/api/geosalud/centros"
        params = {"termino": termino} if termino else {}
        resp = requests.get(url, params=params, timeout=5)
        if resp.status_code == 200:
            return resp.json().get("establecimientos", [])
        return []
    except Exception:
        return []


# ==============================================================================
# 3. ESTADO INICIAL DE SESIÓN Y MODALES DE SEGURIDAD
# ==============================================================================
if "aviso_legal_aceptado" not in st.session_state:
    st.session_state.aviso_legal_aceptado = False

if "mostrar_modal_legal" not in st.session_state:
    st.session_state.mostrar_modal_legal = True

if "confirmaciones_notificacion" not in st.session_state:
    st.session_state.confirmaciones_notificacion = {}

if "modal_notificacion_idx" not in st.session_state:
    st.session_state.modal_notificacion_idx = None

if "url_abrir_automaticamente" not in st.session_state:
    st.session_state.url_abrir_automaticamente = None

if "consulta_chip_pendiente" not in st.session_state:
    st.session_state.consulta_chip_pendiente = None

if "mensajes" not in st.session_state:
    st.session_state.mensajes = [dict(_MENSAJE_BIENVENIDA)]


@st.dialog("⚖️ Aviso Legal, Uso de IA y Términos de Uso")
def mostrar_modal_aviso_legal() -> None:
    """
    Modal de transparencia sobre Inteligencia Artificial, deslinde médico,
    protección de datos (LOPDP Ecuador) y propiedad intelectual.
    """
    st.markdown(
        """
        ### 1. Transparencia sobre Inteligencia Artificial
        **GuíaVital** utiliza modelos de Inteligencia Artificial generativa. Usted interactúa con un
        **asistente virtual automatizado**, no con un médico ni con personal de salud humano.
        Las respuestas pueden contener imprecisiones y deben verificarse siempre con un profesional de la salud.

        ### 2. Deslinde de Responsabilidad Médica
        Esta herramienta tiene **fines exclusivamente educativos e informativos**. No constituye un dispositivo
        médico, **no emite ni confirma diagnósticos** y **no prescribe ni dosifica medicamentos**.
        Ante signos de alarma o cualquier emergencia médica, acuda de inmediato al establecimiento de salud
        más cercano o comuníquese con el **ECU-911**.

        ### 3. Privacidad y Protección de Datos (LOPDP Ecuador)
        Esta aplicación no almacena historias clínicas ni datos personales identificables en bases de datos
        permanentes y aplica enmascaramiento técnico de números telefónicos antes de enviar consultas a
        proveedores externos de IA. **Por favor, no ingrese nombres completos, número de cédula, direcciones
        exactas ni historias clínicas reales.**

        ### 4. Propiedad Intelectual, Copyright y No Afiliación Oficial
        El diseño, código fuente e interfaz de **GuíaVital** son propiedad intelectual de **© 2026 Rafael Minaya.
        Todos los derechos reservados.** La orientación sanitaria se fundamenta en documentos públicos de referencia
        de la **Organización Panamericana de la Salud (OPS/OMS)** bajo licencia Creative Commons
        **CC BY-NC-SA 3.0 IGO** (uso educativo y no comercial con atribución de fuente) y lineamientos públicos del
        **Ministerio de Salud Pública del Ecuador (MSP)**. Esta aplicación es una iniciativa independiente y no
        cuenta con aval, patrocinio ni respaldo oficial de la OPS, la OMS ni el MSP.

        ### 5. Aceptación Expresa
        Al continuar, declara ser mayor de edad (o contar con supervisión de su representante legal),
        comprender las limitaciones de la Inteligencia Artificial y aceptar estos Términos y Condiciones de Uso.
        """
    )

    if not st.session_state.aviso_legal_aceptado:
        acepto = st.checkbox(
            "Confirmo que he leído el Aviso Legal, comprendo que interactúo con Inteligencia Artificial con fines informativos (no médicos) y acepto los Términos y Condiciones.",
            value=False,
            key="chk_aceptar_aviso_legal",
        )
        if st.button(
            "✅ Aceptar y continuar",
            key="btn_aceptar_aviso_legal",
            type="primary",
            use_container_width=True,
            disabled=not acepto,
        ):
            st.session_state.aviso_legal_aceptado = True
            st.session_state.mostrar_modal_legal = False
            st.rerun()
    else:
        st.success("✅ Ya aceptaste el Aviso Legal y los Términos de Uso en esta sesión.")
        if st.button("Cerrar", key="btn_cerrar_aviso_legal", use_container_width=True):
            st.session_state.mostrar_modal_legal = False
            st.rerun()


@st.dialog("🔒 Autorización Humana Requerida")
def mostrar_modal_autorizacion(idx: int, accion_pendiente: dict) -> None:
    """
    Modal nativo de confirmación humana antes de abrir WhatsApp o una llamada.
    Tanto Autorizar como Cancelar cierran el modal automáticamente.
    """
    tipo_accion = accion_pendiente.get("tipo_accion", "whatsapp")
    numero_destino = accion_pendiente.get("numero_destino")
    borrador_mensaje = accion_pendiente.get("borrador_mensaje")
    url_accion = accion_pendiente.get("url_accion")

    etiqueta_accion = (
        "Abrir WhatsApp (mensaje o llamada)"
        if tipo_accion == "whatsapp"
        else "Realizar llamada telefónica"
    )
    st.markdown(f"**Acción propuesta:** {etiqueta_accion}")
    st.markdown(f"**Número destino:** `{numero_destino}`")
    if tipo_accion == "whatsapp" and borrador_mensaje:
        st.markdown("**Borrador del mensaje:**")
        st.info(borrador_mensaje)

    st.caption(
        "Por seguridad, el asistente no envía mensajes ni realiza llamadas "
        "automáticamente sin tu autorización explícita."
    )

    col_ok, col_cancel = st.columns(2)
    with col_ok:
        if _es_url_notificacion_segura(url_accion):
            texto_btn = (
                "✅ Autorizar y abrir WhatsApp"
                if tipo_accion == "whatsapp"
                else "📞 Autorizar y llamar"
            )
            if st.button(texto_btn, key=f"modal_autorizar_{idx}", type="primary", use_container_width=True):
                st.session_state.confirmaciones_notificacion[idx] = "aceptada"
                st.session_state.modal_notificacion_idx = None
                st.session_state.url_abrir_automaticamente = url_accion
                st.rerun()
        else:
            st.error("⚠️ Enlace bloqueado por política de seguridad.")
    with col_cancel:
        if st.button("❌ Cancelar", key=f"modal_cancelar_{idx}", use_container_width=True):
            st.session_state.confirmaciones_notificacion[idx] = "cancelada"
            st.session_state.modal_notificacion_idx = None
            st.rerun()


# ==============================================================================
# 4. BARRA LATERAL MINIMALISTA PARA EL CIUDADANO
# ==============================================================================
with st.sidebar:
    st.markdown("## 🩺 GuíaVital")
    st.caption("Asistente informativo con IA")

    st.divider()

    st.radio(
        "🎨 Apariencia",
        ["Claro", "Oscuro", "Sistema"],
        horizontal=True,
        key="tema_apariencia",
    )

    st.divider()

    with st.expander("🏥 Buscar centros de salud"):
        ciudad_sel = st.selectbox(
            "Ciudad o provincia:",
            [
                "Todas",
                "Guayaquil",
                "Portoviejo",
                "Manta",
                "Chone",
                "Esmeraldas",
                "Babahoyo",
                "Machala",
                "Santo Domingo",
                "Orellana",
                "Sucumbíos",
                "Pastaza",
            ],
            key="filtro_ciudad",
        )
        termino_filtro = "" if ciudad_sel == "Todas" else ciudad_sel
        centros = obtener_centros_salud(termino_filtro)
        if centros:
            for c in centros[:3]:
                badge_24h = " · `24h`" if c.get("emergencia_24h") else ""
                st.markdown(f"**{c.get('nombre')}**{badge_24h}")
                st.caption(f"📍 {c.get('direccion')}\n📞 {c.get('telefono')}")
        else:
            st.caption("No se encontraron centros disponibles en este momento.")

    st.divider()

    if st.button("🔄 Nueva conversación", key="btn_nueva_conversacion", use_container_width=True):
        st.session_state.mensajes = [dict(_MENSAJE_BIENVENIDA)]
        st.session_state.confirmaciones_notificacion = {}
        st.session_state.modal_notificacion_idx = None
        st.session_state.url_abrir_automaticamente = None
        st.session_state.consulta_chip_pendiente = None
        st.rerun()

    if st.button("⚖️ Aviso Legal y Términos", key="btn_sidebar_aviso_legal", use_container_width=True):
        st.session_state.mostrar_modal_legal = True
        st.rerun()

    st.divider()
    st.markdown(
        '<p class="gv-copyright">© 2026 Rafael Minaya. Todos los derechos reservados.</p>',
        unsafe_allow_html=True,
    )


# ==============================================================================
# 5. CABECERA LIMPIA ("HERO HEADER") Y HILO CONVERSACIONAL
# ==============================================================================
st.markdown(
    """
    <div class="gv-hero">
        <span class="gv-badge">Asistente Virtual con IA · Orientación preventiva</span>
        <h1 class="gv-title">GuíaVital</h1>
        <p class="gv-subtitle">
            Orientación ciudadana clara sobre prevención, cuidados en el hogar y signos de alarma.
            No sustituye la consulta médica presencial ni prescribe medicamentos.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

for idx, mensaje in enumerate(st.session_state.mensajes):
    with st.chat_message(mensaje["role"]):
        st.markdown(mensaje["content"])

        derivacion_texto = mensaje.get("derivar_a", "")
        if mensaje.get("alerta"):
            st.error(
                f"🚨 **ATENCIÓN MÉDICA URGENTE:**\n\n"
                f"{derivacion_texto or 'Acude de inmediato al centro de salud u hospital más cercano o llama al ECU-911.'}"
            )
            st.warning(
                "👤 **Confirmación requerida:** El asistente no realiza llamadas automáticas sin tu autorización. "
                "Elige una opción si deseas comunicarte ahora:"
            )
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                st.link_button("📞 Confirmar y Llamar al ECU-911", "tel:911", use_container_width=True)
            with col_c2:
                st.link_button("🏥 Agendar / Consultar Línea 171 MSP", "tel:171", use_container_width=True)
        elif derivacion_texto:
            es_centro = any(
                ind in derivacion_texto
                for ind in ("Tel:", "Dirección", "Hospital General", "Infectología", "Bastión", "Tipo C", "Delfina", "Zambrano")
            )
            titulo_tarjeta = "🏥 **Centro de salud sugerido:**" if es_centro else "🏥 **Orientación de atención médica:**"
            st.info(f"{titulo_tarjeta}\n\n{derivacion_texto}")

        accion_pendiente = mensaje.get("accion_pendiente")
        if isinstance(accion_pendiente, dict):
            url_accion = accion_pendiente.get("url_accion")
            aviso_confirmacion = accion_pendiente.get("aviso_confirmacion", "")

            if url_accion:
                estado_confirmacion = st.session_state.confirmaciones_notificacion.get(idx, "pendiente")
                if estado_confirmacion == "aceptada":
                    st.success("✅ Autorización confirmada. Se abrió WhatsApp para contactar al familiar.")
                elif estado_confirmacion == "cancelada":
                    st.info("Acción cancelada. No se realizó ninguna llamada ni envío de mensaje.")
                else:
                    if st.button("🔒 Revisar autorización pendiente", key=f"reabrir_modal_{idx}"):
                        st.session_state.modal_notificacion_idx = idx
                        st.rerun()
            elif aviso_confirmacion:
                st.info(f"ℹ️ {aviso_confirmacion}")

        if mensaje.get("fuentes"):
            with st.expander("📚 Fuentes oficiales consultadas"):
                for f in mensaje["fuentes"]:
                    anio = f" ({f.get('anio')})" if f.get("anio") else ""
                    doc = f.get("documento", "Fuente oficial de salud pública")
                    sec = f.get("seccion", "Sección de referencia")
                    st.markdown(f"- **{doc}{anio}**: {sec}")

        proveedor = mensaje.get("proveedor")
        if proveedor:
            etiqueta_proveedor = _NOMBRES_PROVEEDOR.get(
                str(proveedor).strip().lower(),
                str(proveedor).strip().capitalize(),
            )
            st.caption(f"🤖 Respondido por: **{etiqueta_proveedor}**")


# ==============================================================================
# 6. CHIPS DE CONSULTA RÁPIDA Y CONTROL DE ENTRADA
# ==============================================================================
if st.session_state.aviso_legal_aceptado and len(st.session_state.mensajes) == 1:
    st.caption("Consultas frecuentes:")
    col_q1, col_q2 = st.columns(2)
    for i, (etiqueta, texto_chip) in enumerate(_CHIPS_CONSULTA_RAPIDA):
        columna = col_q1 if i % 2 == 0 else col_q2
        with columna:
            if st.button(etiqueta, key=f"chip_rapido_{i}", use_container_width=True):
                st.session_state.consulta_chip_pendiente = texto_chip
                st.rerun()

if not st.session_state.aviso_legal_aceptado:
    st.warning(
        "⚖️ Debes leer y aceptar el Aviso Legal sobre uso de Inteligencia Artificial "
        "y Términos de Uso para iniciar la conversación."
    )
    if st.button("⚖️ Leer y aceptar Aviso Legal y Términos", key="btn_reabrir_aviso_legal", type="primary"):
        st.session_state.mostrar_modal_legal = True
        st.rerun()

pregunta_chat = st.chat_input(
    "Escribe tu consulta aquí...",
    disabled=not st.session_state.aviso_legal_aceptado,
)

pregunta_usuario = pregunta_chat
if not pregunta_usuario and st.session_state.aviso_legal_aceptado and st.session_state.consulta_chip_pendiente:
    pregunta_usuario = st.session_state.consulta_chip_pendiente
    st.session_state.consulta_chip_pendiente = None

if pregunta_usuario and st.session_state.aviso_legal_aceptado:
    st.session_state.modal_notificacion_idx = None
    st.session_state.url_abrir_automaticamente = None

    st.session_state.mensajes.append({"role": "user", "content": pregunta_usuario})
    with st.chat_message("user"):
        st.markdown(pregunta_usuario)

    with st.chat_message("assistant"):
        with st.spinner("Consultando orientación oficial..."):
            resultado = consultar_asistente(pregunta_usuario, st.session_state.mensajes)

        if resultado["exito"]:
            datos = resultado["datos"]
            texto_respuesta = datos.get("respuesta", "")
            es_alarma = datos.get("alerta_signo_alarma", False)
            derivacion = datos.get("derivar_a")
            fuentes = datos.get("fuentes", [])
            proveedor = datos.get("proveedor")
            accion_pendiente = datos.get("accion_pendiente")

            st.markdown(texto_respuesta)

            if es_alarma:
                st.error(
                    f"🚨 **ATENCIÓN MÉDICA URGENTE:**\n\n"
                    f"{derivacion or 'Acude de inmediato al centro de salud u hospital más cercano o llama al ECU-911.'}"
                )
            elif derivacion:
                es_centro = any(
                    ind in derivacion
                    for ind in ("Tel:", "Dirección", "Hospital General", "Infectología", "Bastión", "Tipo C", "Delfina", "Zambrano")
                )
                titulo_tarjeta = "🏥 **Centro de salud sugerido:**" if es_centro else "🏥 **Orientación de atención médica:**"
                st.info(f"{titulo_tarjeta}\n\n{derivacion}")

            nuevo_idx = len(st.session_state.mensajes)
            st.session_state.mensajes.append(
                {
                    "role": "assistant",
                    "content": texto_respuesta,
                    "alerta": es_alarma,
                    "derivar_a": derivacion,
                    "fuentes": fuentes,
                    "proveedor": proveedor,
                    "accion_pendiente": accion_pendiente,
                }
            )
            if isinstance(accion_pendiente, dict) and accion_pendiente.get("url_accion"):
                st.session_state.modal_notificacion_idx = nuevo_idx
            st.rerun()
        else:
            st.error(f"⚠️ {resultado['error']}")


# ==============================================================================
# 7. EJECUCIÓN DE ENLACE AUTORIZADO Y GESTIÓN EXCLUSIVA DE MODALES
# ==============================================================================
if st.session_state.url_abrir_automaticamente is not None:
    url_objetivo = st.session_state.url_abrir_automaticamente
    st.session_state.url_abrir_automaticamente = None
    if _es_url_notificacion_segura(url_objetivo):
        components.html(
            f"<script>window.open({json.dumps(url_objetivo)}, '_blank', 'noopener,noreferrer');</script>",
            height=0,
            width=0,
        )

modal_legal_abierto = False
if st.session_state.mostrar_modal_legal:
    st.session_state.mostrar_modal_legal = False
    modal_legal_abierto = True
    mostrar_modal_aviso_legal()

idx_modal = st.session_state.modal_notificacion_idx
if (
    not modal_legal_abierto
    and st.session_state.aviso_legal_aceptado
    and not pregunta_usuario
    and idx_modal is not None
):
    st.session_state.modal_notificacion_idx = None
    if 0 <= idx_modal < len(st.session_state.mensajes):
        accion_modal = st.session_state.mensajes[idx_modal].get("accion_pendiente")
        estado_modal = st.session_state.confirmaciones_notificacion.get(idx_modal, "pendiente")
        if isinstance(accion_modal, dict) and accion_modal.get("url_accion") and estado_modal == "pendiente":
            mostrar_modal_autorizacion(idx_modal, accion_modal)
