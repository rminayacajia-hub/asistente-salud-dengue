"""
Herramienta Determinista de Compuerta Humana para Notificación a un Familiar (Caso 05).

Principio SOLID - Responsabilidad Única (SRP):
Este módulo encapsula exclusivamente:
1. La detección determinista de intención de notificar a un familiar (WhatsApp o llamada).
2. La validación estricta y normalización a formato E.164 de Ecuador (+593...).
3. El enmascaramiento LOPDP de números telefónicos antes de enviar texto al RAG o al LLM.
4. La construcción de una propuesta `AccionExternaPendiente` (Click-to-Chat `https://wa.me/`
   o enlace `tel:+`) con `requiere_confirmacion=True`, sin ejecutar ningún envío automático.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from app.schemas import AccionExternaPendiente

# ==============================================================================
# PATRONES DETERMINISTAS DE DETECCIÓN, NORMALIZACIÓN Y ENMASCARAMIENTO (LOPDP)
# ==============================================================================

# Caracteres permitidos en una entrada cruda de número telefónico
_REGEX_CARACTERES_PERMITIDOS = re.compile(r"^\+?[\d\s\-\(\)]+$")

# Formatos válidos de Ecuador (móvil 09XXXXXXXX y fijo 0[2-7]XXXXXXX, locales o E.164)
_REGEX_ECUADOR_MOVIL_LOCAL = re.compile(r"^0(9\d{8})$")
_REGEX_ECUADOR_FIJO_LOCAL = re.compile(r"^0([2-7]\d{7})$")
_REGEX_ECUADOR_MOVIL_INTL = re.compile(r"^\+?593(9\d{8})$")
_REGEX_ECUADOR_FIJO_INTL = re.compile(r"^\+?593([2-7]\d{7})$")

# Enmascaramiento LOPDP: captura teléfonos ecuatorianos (móvil 10 dígitos / fijo 9 dígitos,
# con o sin paréntesis, espacios o guiones múltiples) e internacionales, sin afectar
# números clínicos (plaquetas 85000/150000, temperatura 38.5) ni códigos cortos (911, 171).
_REGEX_TELEFONO_EN_TEXTO = re.compile(
    r"(?<!\w)("
    r"\+?593[\s\-]*(?:\(0\)[\s\-]*)?(?:\(?9\d\)?(?:[\s\-]*\d){7}|\(?[2-7]\)?(?:[\s\-]*\d){7})"
    r"|\(?09\d\)?(?:[\s\-]*\d){7}"
    r"|\(09\)[\s\-]*\d(?:[\s\-]*\d){7}"
    r"|\(?0[2-7]\)?(?:[\s\-]*\d){7}"
    r"|\+\d{1,3}[\s\-]*(?:\(\d{1,4}\)|\d)(?:[\s\-]*\d){6,12}"
    r")(?!\w)"
)

# Extracción de posible número telefónico (incluye paréntesis y separadores múltiples)
_REGEX_CANDIDATO_TELEFONO = re.compile(
    r"(?<!\w)("
    r"\+?593[\s\-]*(?:\(0\)[\s\-]*)?(?:\(?9\d\)?(?:[\s\-]*\d){7}|\(?[2-7]\)?(?:[\s\-]*\d){7})"
    r"|\(?09\d\)?(?:[\s\-]*\d){7}"
    r"|\(09\)[\s\-]*\d(?:[\s\-]*\d){7}"
    r"|\(?0[2-7]\)?(?:[\s\-]*\d){7}"
    r"|\+\d[\d\s\-\(\)]{6,18}"
    r")(?!\w)"
)

# Palabras clave deterministas de canal y destinatario
_CLAVES_WHATSAPP = (
    "whatsapp",
    "wsp",
    "wasap",
    "wpp",
    "whats app",
)

_CLAVES_MENSAJE = (
    "mensaje",
    "escribir",
    "escribirle",
    "escríbele",
    "escribele",
    "mandar",
    "mándale",
    "mandale",
    "enviar",
    "envíale",
    "enviale",
    "chatear",
    "texto",
)

_CLAVES_LLAMADA = (
    "llamar",
    "llama",
    "llámale",
    "llamale",
    "llamada",
    "marcar",
    "márcale",
    "marcale",
    "telefonear",
)

_CLAVES_NOTIFICAR = (
    "avisar",
    "avísale",
    "avisale",
    "notificar",
    "notifícale",
    "notificale",
    "contactar",
    "comunicar",
    "alertar",
)

_CLAVES_DESTINATARIO_FAMILIAR = (
    "familiar",
    "familia",
    "mamá",
    "mama",
    "madre",
    "papá",
    "papa",
    "padre",
    "esposo",
    "esposa",
    "pareja",
    "hijo",
    "hija",
    "hermano",
    "hermana",
    "tío",
    "tio",
    "tía",
    "tia",
    "abuelo",
    "abuela",
    "primo",
    "prima",
    "amigo",
    "amiga",
    "vecino",
    "vecina",
    "contacto",
    "cuidador",
    "alguien de confianza",
)


def normalizar_telefono_ecuador(numero_crudo: str) -> tuple[str, str] | None:
    """
    Valida con regex estricto y normaliza un número telefónico de Ecuador a formato E.164.

    Formatos aceptados:
    - Móvil local: `09XXXXXXXX` -> `("+5939XXXXXXXX", "5939XXXXXXXX")`
    - Fijo local: `0[2-7]XXXXXXX` -> `("+593[2-7]XXXXXXX", "593[2-7]XXXXXXX")`
    - Internacional: `+5939XXXXXXXX`, `5939XXXXXXXX`, `+593[2-7]XXXXXXX`, `593[2-7]XXXXXXX`

    Rechaza cualquier carácter no permitido, longitud inválida o prefijo fuera de rango.
    """
    if not isinstance(numero_crudo, str):
        return None

    texto = numero_crudo.strip()
    if not texto or not _REGEX_CARACTERES_PERMITIDOS.fullmatch(texto):
        return None

    # Rechazar múltiples signos '+' o '+' fuera de la primera posición
    if "+" in texto[1:]:
        return None

    limpio = re.sub(r"[\s\-\(\)]", "", texto)

    for patron in (
        _REGEX_ECUADOR_MOVIL_LOCAL,
        _REGEX_ECUADOR_FIJO_LOCAL,
        _REGEX_ECUADOR_MOVIL_INTL,
        _REGEX_ECUADOR_FIJO_INTL,
    ):
        coincidencia = patron.fullmatch(limpio)
        if coincidencia:
            digitos_e164 = f"593{coincidencia.group(1)}"
            return (f"+{digitos_e164}", digitos_e164)

    return None


def enmascarar_telefonos_en_texto(texto: str) -> str:
    """
    Reemplaza números telefónicos detectados en el texto por `[TELEFONO_PRIVADO]`.
    Garantiza cumplimiento LOPDP Ecuador: ningún teléfono real se envía al RAG,
    al proveedor LLM externo ni se persiste en `logs/llm.jsonl`.
    """
    if not texto:
        return texto
    return _REGEX_TELEFONO_EN_TEXTO.sub("[TELEFONO_PRIVADO]", texto)


def _extraer_numero_candidato(texto: str) -> str | None:
    """Extrae el primer número telefónico candidato presente en el texto."""
    match = _REGEX_CANDIDATO_TELEFONO.search(texto)
    if match:
        return match.group(1).strip()

    # Si el usuario escribió explícitamente "al número X" o "al cel X" con formato inválido
    match_etiqueta = re.search(
        r"(?:n[uú]mero|cel(?:ular)?|tel[eé]fono|whatsapp|wsp)\s*(?:es|:)?\s*([^\s,;]+)",
        texto,
        flags=re.IGNORECASE,
    )
    if match_etiqueta:
        candidato = match_etiqueta.group(1).strip(".,;:")
        if any(c.isdigit() for c in candidato):
            return candidato
    return None


def detectar_intencion_notificacion(texto: str) -> dict[str, str | None] | None:
    """
    Detecta de forma 100% determinista si el usuario solicita enviar un mensaje
    por WhatsApp o llamar/notificar a un familiar o contacto personal.

    Retorna:
    - `{"tipo_accion": "whatsapp" | "llamada", "numero_crudo": str | None}` si hay intención.
    - `None` si no existe intención de notificar a un familiar/contacto.
    """
    if not texto or not texto.strip():
        return None

    texto_lower = texto.lower()
    menciona_whatsapp = any(k in texto_lower for k in _CLAVES_WHATSAPP)
    menciona_mensaje = any(k in texto_lower for k in _CLAVES_MENSAJE)
    menciona_llamada = any(k in texto_lower for k in _CLAVES_LLAMADA)
    menciona_notificar = any(k in texto_lower for k in _CLAVES_NOTIFICAR)
    menciona_familiar = any(k in texto_lower for k in _CLAVES_DESTINATARIO_FAMILIAR)

    numero_crudo = _extraer_numero_candidato(texto)
    tiene_numero_personal = numero_crudo is not None

    # Caso 1: Mención directa de WhatsApp con intención comunicativa, familiar o número
    if menciona_whatsapp and (menciona_mensaje or menciona_notificar or menciona_familiar or tiene_numero_personal or "por whatsapp" in texto_lower or "por wsp" in texto_lower):
        return {"tipo_accion": "whatsapp", "numero_crudo": numero_crudo}

    # Caso 2: Intención explícita de enviar mensaje a un familiar o a un número personal
    if menciona_mensaje and (menciona_familiar or tiene_numero_personal):
        return {"tipo_accion": "whatsapp", "numero_crudo": numero_crudo}

    # Caso 3: Intención explícita de llamar o notificar a un familiar o a un número personal
    # (Excluye frases como "debo llamar al 911" o "llamar al hospital" sin familiar ni número personal)
    # Tanto mensaje como llamada a un familiar se canalizan por WhatsApp previa autorización humana.
    if (menciona_llamada or menciona_notificar) and (menciona_familiar or tiene_numero_personal):
        return {"tipo_accion": "whatsapp", "numero_crudo": numero_crudo}

    return None


def construir_propuesta_notificacion(
    texto: str,
    alerta_alarma: bool = False,
    derivar_a: str | None = None,
) -> AccionExternaPendiente | None:
    """
    Construye de forma determinista la propuesta `AccionExternaPendiente` para la
    Compuerta Humana (Regla de Oro #6).

    - Si no hay intención de contactar a un familiar: retorna `None`.
    - Si hay intención y número ecuatoriano válido: retorna `AccionExternaPendiente` con
      `url_accion` (`https://wa.me/...` o `tel:+...`), `borrador_mensaje` y `requiere_confirmacion=True`.
    - Si hay intención sin número válido: retorna `AccionExternaPendiente` con `url_accion=None`,
      `numero_destino=None` y `aviso_confirmacion` solicitando un número ecuatoriano válido.
    """
    intencion = detectar_intencion_notificacion(texto)
    if not intencion:
        return None

    tipo_accion = intencion["tipo_accion"]
    assert tipo_accion in ("whatsapp", "llamada")
    numero_crudo = intencion.get("numero_crudo")

    normalizado = normalizar_telefono_ecuador(numero_crudo) if numero_crudo else None

    if not normalizado:
        return AccionExternaPendiente(
            tipo_accion="whatsapp",
            requiere_confirmacion=True,
            numero_destino=None,
            borrador_mensaje=None,
            url_accion=None,
            aviso_confirmacion=(
                "Para abrir WhatsApp y contactar a tu familiar (mensaje o llamada), indica un número telefónico "
                "ecuatoriano válido (por ejemplo: 0990000000 o +593990000000). "
                "Tu número se usa solo en memoria para generar el enlace y no se almacena ni se envía automáticamente."
            ),
        )

    e164_con_mas, e164_digitos = normalizado

    if alerta_alarma:
        destino = f" ({derivar_a})" if derivar_a else ""
        borrador_mensaje = (
            f"Hola, necesito apoyo urgente: tengo malestar con señales que requieren valoración médica "
            f"inmediata y voy a acudir a un establecimiento de salud{destino}. Por favor, comunícate conmigo."
        )
    else:
        borrador_mensaje = (
            "Hola, te escribo para avisarte que no me siento bien de salud y voy a buscar "
            "orientación médica preventiva. Te mantengo al tanto por si necesito apoyo."
        )

    url_accion = f"https://wa.me/{e164_digitos}?text={quote(borrador_mensaje, safe='')}"
    aviso_confirmacion = (
        f"Se preparó el enlace de WhatsApp (mensaje o llamada) para el número {e164_con_mas}. "
        "Ningún mensaje ni llamada se ejecuta automáticamente: revisa el contenido y autoriza para abrir WhatsApp."
    )

    return AccionExternaPendiente(
        tipo_accion="whatsapp",
        requiere_confirmacion=True,
        numero_destino=e164_con_mas,
        borrador_mensaje=borrador_mensaje,
        url_accion=url_accion,
        aviso_confirmacion=aviso_confirmacion,
    )
