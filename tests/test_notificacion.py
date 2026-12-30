"""Pruebas unitarias y de integración para la herramienta determinista de notificación a familiares.

Todas las pruebas usan exclusivamente números telefónicos ficticios (0990000000, 022000000,
+593990000000) y dobles de prueba (mocks) sin invocar APIs LLM reales.
"""
from __future__ import annotations

from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app, obtener_llm
from app.schemas import AccionExternaPendiente, RespuestaAsistente
from app.services.llm import Resultado
from app.tools.notificacion import (
    construir_propuesta_notificacion,
    detectar_intencion_notificacion,
    enmascarar_telefonos_en_texto,
    normalizar_telefono_ecuador,
)


# ==============================================================================
# 1. NORMALIZACIÓN ESTRICTA E.164 DE TELÉFONOS DE ECUADOR
# ==============================================================================
@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("0990000000", ("+593990000000", "593990000000")),
        ("099 000 0000", ("+593990000000", "593990000000")),
        ("099-000-0000", ("+593990000000", "593990000000")),
        ("+593990000000", ("+593990000000", "593990000000")),
        ("593990000000", ("+593990000000", "593990000000")),
        ("+593 99-000-0000", ("+593990000000", "593990000000")),
        ("022000000", ("+59322000000", "59322000000")),
        ("(02) 200-0000", ("+59322000000", "59322000000")),
        ("042000000", ("+59342000000", "59342000000")),
        ("072000000", ("+59372000000", "59372000000")),
        ("+59322000000", ("+59322000000", "59322000000")),
        ("59322000000", ("+59322000000", "59322000000")),
    ],
)
def test_normalizar_telefono_ecuador_validos(entrada: str, esperado: tuple[str, str]):
    assert normalizar_telefono_ecuador(entrada) == esperado


@pytest.mark.parametrize(
    "entrada_invalida",
    [
        "",
        "   ",
        "911",
        "171",
        "099000",
        "0990000000123",
        "012000000",
        "082000000",
        "+15550000000",
        "++593990000000",
        "593+990000000",
        "0990000000; DROP TABLE",
        "javascript:alert(1)",
        "<script>0990000000</script>",
        "0990000000\n+593990000000",
        None,
        990000000,
    ],
)
def test_normalizar_telefono_ecuador_rechaza_invalidos_y_maliciosos(entrada_invalida):
    assert normalizar_telefono_ecuador(entrada_invalida) is None


# ==============================================================================
# 2. ENMASCARAMIENTO LOPDP EN TEXTO SIN AFECTAR DATOS CLÍNICOS NI EMERGENCIAS
# ==============================================================================
def test_enmascarar_telefonos_protege_pii_y_preserva_datos_clinicos_y_emergencias():
    texto = (
        "Mi mamá tiene teléfono 0990000000, fijo 022000000 y WhatsApp +593990000000. "
        "Tiene fiebre de 39.5 grados y plaquetas 85000. "
        "¿Debo llamar al 911 o al 171?"
    )
    enmascarado = enmascarar_telefonos_en_texto(texto)

    assert "0990000000" not in enmascarado
    assert "022000000" not in enmascarado
    assert "+593990000000" not in enmascarado
    assert enmascarado.count("[TELEFONO_PRIVADO]") == 3

    # Datos clínicos y códigos oficiales de emergencia intactos
    assert "39.5" in enmascarado
    assert "plaquetas 85000" in enmascarado
    assert "911" in enmascarado
    assert "171" in enmascarado


def test_enmascarar_telefonos_texto_vacio():
    assert enmascarar_telefonos_en_texto("") == ""


@pytest.mark.parametrize(
    "telefono_formateado",
    [
        "(099) 000-0000",
        "(04) 200-0000",
        "+593 (99) 000-0000",
        "099  000  0000",
    ],
)
def test_enmascarar_telefonos_con_parentesis_y_espacios_multiples(telefono_formateado: str):
    texto = f"Contacta a mi familiar al {telefono_formateado} si la fiebre sube de 39.5 o llama al 911."
    enmascarado = enmascarar_telefonos_en_texto(texto)

    assert telefono_formateado not in enmascarado
    assert "[TELEFONO_PRIVADO]" in enmascarado
    assert "39.5" in enmascarado
    assert "911" in enmascarado


# ==============================================================================
# 3. DETECCIÓN DE INTENCIÓN Y CONSTRUCCIÓN DE PROPUESTA DETERMINISTA
# ==============================================================================
def test_propuesta_whatsapp_con_numero_valido():
    consulta = "Envíale un WhatsApp a mi mamá al 0990000000 avisando que tengo fiebre por dengue"
    intencion = detectar_intencion_notificacion(consulta)
    assert intencion is not None
    assert intencion["tipo_accion"] == "whatsapp"
    assert intencion["numero_crudo"] == "0990000000"

    propuesta = construir_propuesta_notificacion(consulta)
    assert propuesta is not None
    assert propuesta.tipo_accion == "whatsapp"
    assert propuesta.requiere_confirmacion is True
    assert propuesta.numero_destino == "+593990000000"
    assert propuesta.borrador_mensaje is not None
    assert propuesta.url_accion is not None
    assert propuesta.url_accion.startswith("https://wa.me/593990000000?text=")
    assert " " not in propuesta.url_accion

    texto_codificado = propuesta.url_accion.split("?text=", maxsplit=1)[1]
    assert unquote(texto_codificado) == propuesta.borrador_mensaje
    borrador_lower = propuesta.borrador_mensaje.lower()
    for termino_prohibido in ("dengue", "diagnóstico", "diagnostico", "arbovirosis"):
        assert termino_prohibido not in borrador_lower


def test_propuesta_whatsapp_con_alerta_alarma_incluye_derivacion():
    consulta = "Manda un wsp a mi hermano al +593990000000 porque tengo sangrado"
    propuesta = construir_propuesta_notificacion(
        consulta,
        alerta_alarma=True,
        derivar_a="Hospital Luis Vernaza",
    )
    assert propuesta is not None
    assert propuesta.tipo_accion == "whatsapp"
    assert propuesta.requiere_confirmacion is True
    assert propuesta.url_accion is not None
    assert propuesta.url_accion.startswith("https://wa.me/593990000000?text=")
    assert propuesta.borrador_mensaje is not None
    assert "urgente" in propuesta.borrador_mensaje.lower()
    assert "Hospital Luis Vernaza" in propuesta.borrador_mensaje
    borrador_lower = propuesta.borrador_mensaje.lower()
    for termino_prohibido in ("dengue", "diagnóstico", "diagnostico", "arbovirosis"):
        assert termino_prohibido not in borrador_lower


@pytest.mark.parametrize(
    ("alerta_alarma", "derivar_a"),
    [
        (False, None),
        (True, None),
        (True, "Hospital Luis Vernaza"),
    ],
)
def test_borrador_mensaje_es_neutral_sin_dengue_ni_diagnostico(
    alerta_alarma: bool,
    derivar_a: str | None,
):
    consulta = "Envía un WhatsApp a mi mamá al 0990000000 avisando que creo tener dengue"
    propuesta = construir_propuesta_notificacion(
        consulta,
        alerta_alarma=alerta_alarma,
        derivar_a=derivar_a,
    )
    assert propuesta is not None
    assert propuesta.borrador_mensaje is not None
    borrador_lower = propuesta.borrador_mensaje.lower()
    for termino_prohibido in (
        "dengue",
        "diagnóstico",
        "diagnostico",
        "diagnosticado",
        "arbovirosis",
        "zika",
        "chikungunya",
        "signos de alarma",
    ):
        assert termino_prohibido not in borrador_lower


def test_propuesta_llamada_familiar_con_numero_valido():
    consulta = "Por favor quiero llamar a mi papá al 0990000000 para que me acompañe"
    intencion = detectar_intencion_notificacion(consulta)
    assert intencion is not None
    assert intencion["tipo_accion"] == "whatsapp"

    propuesta = construir_propuesta_notificacion(consulta)
    assert propuesta is not None
    assert propuesta.tipo_accion == "whatsapp"
    assert propuesta.requiere_confirmacion is True
    assert propuesta.numero_destino == "+593990000000"
    assert propuesta.url_accion is not None
    assert propuesta.url_accion.startswith("https://wa.me/593990000000?text=")


def test_propuesta_llamada_familiar_con_telefono_fijo_valido():
    consulta = "Llama a mi abuela al 022000000 para avisarle"
    propuesta = construir_propuesta_notificacion(consulta)
    assert propuesta is not None
    assert propuesta.tipo_accion == "whatsapp"
    assert propuesta.requiere_confirmacion is True
    assert propuesta.numero_destino == "+59322000000"
    assert propuesta.url_accion is not None
    assert propuesta.url_accion.startswith("https://wa.me/59322000000?text=")


@pytest.mark.parametrize(
    "consulta",
    [
        "Envía un WhatsApp a mi mamá avisando que tengo fiebre",
        "Manda un mensaje por whatsapp a mi papá al número 12345",
        "Quiero llamar a mi hermano pero no recuerdo su número",
        "Llama a mi hermana al celular 089000",
    ],
)
def test_propuesta_sin_numero_o_con_numero_invalido_solicita_numero_valido(consulta: str):
    propuesta = construir_propuesta_notificacion(consulta)
    assert propuesta is not None
    assert propuesta.requiere_confirmacion is True
    assert propuesta.numero_destino is None
    assert propuesta.url_accion is None
    assert propuesta.borrador_mensaje is None
    assert "número telefónico ecuatoriano válido" in propuesta.aviso_confirmacion.lower()


@pytest.mark.parametrize(
    "consulta_medica",
    [
        "Tengo fiebre de 39.5 y dolor de cabeza, ¿qué puedo tomar para el dengue?",
        "¿Cuáles son los signos de alarma del dengue según el MSP?",
        "Mis plaquetas están en 85000, ¿debo acudir al hospital?",
        "¿Debo llamar al 911 si tengo vómitos persistentes?",
        "¿Cómo prevenir criaderos del mosquito Aedes aegypti en casa?",
    ],
)
def test_consulta_medica_normal_retorna_none(consulta_medica: str):
    assert detectar_intencion_notificacion(consulta_medica) is None
    assert construir_propuesta_notificacion(consulta_medica) is None


# ==============================================================================
# 4. VALIDADOR PYDANTIC DE SEGURIDAD EN AccionExternaPendiente
# ==============================================================================
@pytest.mark.parametrize(
    "url_insegura",
    [
        "javascript:alert(1)",
        "http://evil.com/phishing",
        "https://evil.com/wa.me/593990000000",
        "https://wa.me/@evil.com/phishing",
        "https://wa.me/593990000000?text=hola&extra=1",
        "tel:+javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "tel:911",
        "https://wa.me/593990000000\nLocation: http://evil.com",
        "tel:+593990000000\r\nX-Injected: 1",
    ],
)
def test_accion_externa_pendiente_rechaza_urls_inseguras(url_insegura: str):
    with pytest.raises(ValidationError):
        AccionExternaPendiente(
            tipo_accion="whatsapp",
            requiere_confirmacion=True,
            numero_destino="+593990000000",
            borrador_mensaje="Hola",
            url_accion=url_insegura,
            aviso_confirmacion="Confirma antes de abrir.",
        )


def test_accion_externa_pendiente_rechaza_requiere_confirmacion_false():
    with pytest.raises(ValidationError):
        AccionExternaPendiente(
            tipo_accion="whatsapp",
            requiere_confirmacion=False,
            numero_destino="+593990000000",
            borrador_mensaje="Hola",
            url_accion="https://wa.me/593990000000?text=Hola",
            aviso_confirmacion="Sin confirmación",
        )


def test_accion_externa_pendiente_acepta_esquemas_seguros_y_prohibe_campos_extra():
    wa = AccionExternaPendiente(
        tipo_accion="whatsapp",
        requiere_confirmacion=True,
        numero_destino="+593990000000",
        borrador_mensaje="Hola",
        url_accion="https://wa.me/593990000000?text=Hola",
        aviso_confirmacion="Confirma antes de abrir.",
    )
    assert wa.url_accion == "https://wa.me/593990000000?text=Hola"

    tel = AccionExternaPendiente(
        tipo_accion="llamada",
        requiere_confirmacion=True,
        numero_destino="+593990000000",
        borrador_mensaje="Hola",
        url_accion="tel:+593990000000",
        aviso_confirmacion="Confirma antes de llamar.",
    )
    assert tel.url_accion == "tel:+593990000000"

    with pytest.raises(ValidationError):
        AccionExternaPendiente(
            tipo_accion="whatsapp",
            aviso_confirmacion="Confirma",
            campo_no_autorizado="inyeccion",
        )


# ==============================================================================
# 5. INTEGRACIÓN EN /api/chat CON MOCK DE LLM (CERO FUGA PII)
# ==============================================================================
class _LLMEspia:
    """Doble de prueba del ClienteLLM que registra el prompt exacto recibido."""

    def __init__(self, respuesta_texto: str = "Mantén hidratación oral y vigila signos de alarma."):
        self.respuesta_texto = respuesta_texto
        self.usuarios_recibidos: list[str] = []

    def generar_json(self, system, usuario, esquema):
        self.usuarios_recibidos.append(usuario)
        datos = RespuestaAsistente(
            respuesta=self.respuesta_texto,
            se_abstiene=False,
            derivar_a=None,
        )
        return Resultado(datos, "mock", "mock-model", 10, 10, 50, 1)


def test_api_chat_whatsapp_devuelve_accion_pendiente_y_enmascara_telefono_al_llm():
    llm_espia = _LLMEspia()
    overrides_previos = dict(app.dependency_overrides)
    app.dependency_overrides[obtener_llm] = lambda: llm_espia
    try:
        cliente = TestClient(app)
        resp = cliente.post(
            "/api/chat",
            json={
                "mensaje": (
                    "Tengo fiebre de 39.5 y plaquetas 85000. "
                    "Envía un WhatsApp a mi mamá al 0990000000 para avisarle."
                )
            },
        )
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(overrides_previos)

    assert resp.status_code == 200
    cuerpo = resp.json()

    accion = cuerpo["accion_pendiente"]
    assert accion is not None
    assert accion["tipo_accion"] == "whatsapp"
    assert accion["requiere_confirmacion"] is True
    assert accion["numero_destino"] == "+593990000000"
    assert accion["url_accion"].startswith("https://wa.me/593990000000?text=")

    # Verificación estricta LOPDP: cero fuga del teléfono real hacia el LLM
    assert len(llm_espia.usuarios_recibidos) == 1
    texto_enviado_llm = llm_espia.usuarios_recibidos[0]
    assert "[TELEFONO_PRIVADO]" in texto_enviado_llm
    assert "0990000000" not in texto_enviado_llm
    assert "39.5" in texto_enviado_llm
    assert "85000" in texto_enviado_llm


def test_api_chat_llamada_devuelve_whatsapp_y_enmascara_telefono_al_llm():
    llm_espia = _LLMEspia()
    overrides_previos = dict(app.dependency_overrides)
    app.dependency_overrides[obtener_llm] = lambda: llm_espia
    try:
        cliente = TestClient(app)
        resp = cliente.post(
            "/api/chat",
            json={
                "mensaje": "Por favor llama a mi papá al +593990000000 porque tengo síntomas de dengue."
            },
        )
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(overrides_previos)

    assert resp.status_code == 200
    cuerpo = resp.json()

    accion = cuerpo["accion_pendiente"]
    assert accion is not None
    assert accion["tipo_accion"] == "whatsapp"
    assert accion["requiere_confirmacion"] is True
    assert accion["numero_destino"] == "+593990000000"
    assert accion["url_accion"].startswith("https://wa.me/593990000000?text=")

    assert len(llm_espia.usuarios_recibidos) == 1
    texto_enviado_llm = llm_espia.usuarios_recibidos[0]
    assert "[TELEFONO_PRIVADO]" in texto_enviado_llm
    assert "+593990000000" not in texto_enviado_llm
    assert "593990000000" not in texto_enviado_llm
