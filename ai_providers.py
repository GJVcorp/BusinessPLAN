"""Capa de proveedores de IA: catálogo declarativo, adaptadores y cadenas de respaldo.

Regla del proyecto: **solo modelos libres, remotos y sin tarjeta de crédito**. La carga del
catálogo falla si algún proveedor declara ``free`` distinto de verdadero, exige tarjeta o es local.
Añadir, retirar o cambiar de modelo es edición de ``ai_catalog.json``: no requiere tocar código.

El último elemento de cada cadena es el centinela ``"local"``, que no es un modelo: indica que la
aplicación debe usar su **respaldo determinista** (reglas del sistema) cuando ningún proveedor
responda. Es lo que garantiza que la aplicación nunca se quede sin respuesta.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List

import requests

from ai_quota import QUOTA_DB_PATH, QuotaBudget, QuotaStore

CATALOG_PATH = Path(__file__).resolve().parent / "ai_catalog.json"
LOCAL_SENTINEL = "local"
MAX_REQUESTS_PER_MINUTE = 5
WINDOW_SECONDS = 60.0

# Archivo .env local. Se relee cuando cambia, de modo que pegar una clave nueva surte efecto sin
# reiniciar la aplicación. Las pruebas lo desactivan con ENV_AUTOLOAD = False.
ENV_AUTOLOAD = True
_ENV_FILE = Path(__file__).resolve().parent / ".env"
_ENV_MTIME = -1.0
_ENV_CHECKED_AT = 0.0


def load_env_file(force: bool = False) -> None:
    """Lee .env y vuelca sus valores en el entorno. Solo relee si el archivo cambió."""
    global _ENV_MTIME, _ENV_CHECKED_AT
    if not ENV_AUTOLOAD:
        return
    ahora = time.time()
    if not force and ahora - _ENV_CHECKED_AT < 1.0:
        return
    _ENV_CHECKED_AT = ahora
    try:
        mtime = _ENV_FILE.stat().st_mtime
    except OSError:
        return
    if not force and mtime == _ENV_MTIME:
        return
    _ENV_MTIME = mtime
    try:
        lineas = _ENV_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for linea in lineas:
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave = clave.strip()
        valor = valor.strip().strip("'\"")
        if valor:
            os.environ[clave] = valor
        else:
            # Un valor vacío en .env equivale a no tener la clave.
            os.environ.pop(clave, None)


load_env_file(force=True)


class ProviderError(Exception):
    """Fallo de un proveedor. El mensaje nunca incluye claves ni URL con credenciales."""

    def __init__(self, message: str, retry_after: float = 0.0, status: int = 0) -> None:
        super().__init__(message)
        self.retry_after = retry_after
        self.status = status


@dataclass(frozen=True)
class Provider:
    id: str
    label: str
    protocol: str
    base_url: str
    env_key: str | None
    rpm: int
    rpd: int
    free: bool
    card_required: bool
    trains_on_data: bool
    requires_key: bool = True
    account_env: str | None = None
    privacy_note: str = ""
    quota_note: str = ""
    signup: str = ""


@dataclass(frozen=True)
class Model:
    id: str
    provider: str
    model: str
    label: str
    family: str
    tier: str
    json_mode: bool
    context_tokens: int
    enabled: bool = True


@dataclass
class CallResult:
    """Resultado de una llamada con cadena de respaldo."""

    text: str = ""
    model_id: str = ""
    model_label: str = ""
    provider_label: str = ""
    source: str = "fallback_local"
    error: str = ""
    attempts: List[str] = field(default_factory=list)

    @property
    def used_remote(self) -> bool:
        return bool(self.text)


@dataclass
class Catalog:
    providers: Dict[str, Provider]
    models: Dict[str, Model]
    chains: Dict[str, List[str]]
    version: int
    raw: Dict[str, Any]


def _secret(name: str | None) -> str:
    load_env_file()
    if not name:
        return ""
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:  # pragma: no cover - depende de un runtime de Streamlit
        import streamlit as st

        return str(st.secrets.get(name, "")).strip()
    except Exception:
        return ""


def load_catalog(path: Path | None = None) -> Catalog:
    """Carga y valida el catálogo. Falla si se cuela un proveedor no gratuito o local."""
    ruta = path or CATALOG_PATH
    payload = json.loads(ruta.read_text(encoding="utf-8"))

    providers: Dict[str, Provider] = {}
    for pid, raw in payload.get("providers", {}).items():
        if raw.get("free") is not True:
            raise ValueError(f"El proveedor '{pid}' no declara capa gratuita permanente.")
        if raw.get("card_required") is not False:
            raise ValueError(f"El proveedor '{pid}' exige tarjeta de crédito.")
        if raw.get("local"):
            raise ValueError(f"El proveedor '{pid}' es local; el catálogo admite solo remotos.")
        providers[pid] = Provider(
            id=pid,
            label=str(raw.get("label", pid)),
            protocol=str(raw.get("protocol", "openai")),
            base_url=str(raw.get("base_url", "")),
            env_key=raw.get("env_key"),
            rpm=int(raw.get("rpm", 0)),
            rpd=int(raw.get("rpd", 0)),
            free=True,
            card_required=False,
            trains_on_data=bool(raw.get("trains_on_data", False)),
            requires_key=bool(raw.get("requires_key", raw.get("env_key") is not None)),
            account_env=raw.get("account_env"),
            privacy_note=str(raw.get("privacy_note", "")),
            quota_note=str(raw.get("quota_note", "")),
            signup=str(raw.get("signup", "")),
        )

    models: Dict[str, Model] = {}
    for raw in payload.get("models", []):
        mid = str(raw["id"])
        provider_id = str(raw["provider"])
        if provider_id not in providers:
            raise ValueError(f"El modelo '{mid}' apunta a un proveedor inexistente: {provider_id}")
        models[mid] = Model(
            id=mid,
            provider=provider_id,
            model=str(raw["model"]),
            label=str(raw.get("label", mid)),
            family=str(raw.get("family", "otro")),
            tier=str(raw.get("tier", "rapido")),
            json_mode=bool(raw.get("json_mode", False)),
            context_tokens=int(raw.get("context_tokens", 0)),
            enabled=bool(raw.get("enabled", True)),
        )

    chains: Dict[str, List[str]] = {}
    for task, cadena in payload.get("chains", {}).items():
        limpia = [str(item) for item in cadena]
        for mid in limpia:
            if mid != LOCAL_SENTINEL and mid not in models:
                raise ValueError(f"La cadena '{task}' referencia un modelo inexistente: {mid}")
        if not limpia or limpia[-1] != LOCAL_SENTINEL:
            limpia.append(LOCAL_SENTINEL)
        chains[task] = limpia

    return Catalog(
        providers=providers,
        models=models,
        chains=chains,
        version=int(payload.get("catalog_version", 0)),
        raw=payload,
    )


MAX_CLAVES_POR_PROVEEDOR = 5


def provider_credentials(provider: Provider) -> List[tuple[int, str, str]]:
    """Credenciales disponibles como [(índice, clave, cuenta)].

    Se leen `VARIABLE`, `VARIABLE_2`, ... `VARIABLE_5`. Cada clave pertenece a una cuenta distinta y
    por tanto tiene su propia cuota: es lo que permite repartir carga entre cuentas legítimas.
    Para los proveedores sin clave se devuelve una credencial vacía.
    """
    if not provider.requires_key:
        return [(-1, "", "")]
    if not provider.env_key:
        return []
    credenciales: List[tuple[int, str, str]] = []
    sufijos = [""] + [f"_{n}" for n in range(2, MAX_CLAVES_POR_PROVEEDOR + 1)]
    for indice, sufijo in enumerate(sufijos):
        clave = _secret(f"{provider.env_key}{sufijo}")
        if not clave:
            continue
        cuenta = ""
        if provider.account_env:
            cuenta = _secret(f"{provider.account_env}{sufijo}") or _secret(provider.account_env)
            if not cuenta:
                # Sin el identificador de cuenta la credencial no sirve: no se cuenta como válida.
                continue
        credenciales.append((indice, clave, cuenta))
    return credenciales


def provider_is_configured(provider: Provider) -> bool:
    """Disponible si no necesita clave (capa anónima) o si tiene una credencial completa."""
    return bool(provider_credentials(provider))


def model_is_available(model: Model, catalog: Catalog | None = None) -> bool:
    catalog = catalog or load_catalog()
    return model.enabled and provider_is_configured(catalog.providers[model.provider])


def available_models(catalog: Catalog | None = None) -> List[Model]:
    """Modelos utilizables ahora mismo, ordenados por proveedor y etiqueta."""
    catalog = catalog or load_catalog()
    modelos = [m for m in catalog.models.values() if model_is_available(m, catalog)]
    return sorted(modelos, key=lambda m: (catalog.providers[m.provider].label, m.label))


def describe_providers(catalog: Catalog | None = None) -> List[Dict[str, Any]]:
    """Resumen para la interfaz: proveedor, si está configurado y sus advertencias."""
    catalog = catalog or load_catalog()
    filas: List[Dict[str, Any]] = []
    for provider in catalog.providers.values():
        filas.append(
            {
                "proveedor": provider.label,
                "configurado": provider_is_configured(provider),
                "variable": provider.env_key or "",
                "modelos": sum(1 for m in catalog.models.values() if m.provider == provider.id),
                "gratuito": provider.free,
                "entrena_con_datos": provider.trains_on_data,
                "nota": provider.privacy_note or provider.quota_note,
            }
        )
    return sorted(filas, key=lambda fila: fila["proveedor"])


def legacy_model_id(name: str) -> str:
    """Traduce los identificadores antiguos de la interfaz a identificadores del catálogo."""
    equivalencias = {
        "Gemini 2.5 Flash": "google/gemini-2.5-flash",
        # Groq retiró llama-3.3-70b-versatile el 16/08/2026: el reemplazo es GPT-OSS.
        "Llama 3.1": "groq/openai/gpt-oss-120b",
        "Gemma 2": "google/gemma-4-31b-it",
    }
    return equivalencias.get(name, name)


def resolve_chain(task: str, catalog: Catalog | None = None) -> List[str]:
    """Cadena de respaldo de una tarea, siempre terminada en el centinela local."""
    catalog = catalog or load_catalog()
    return list(catalog.chains.get(task, [LOCAL_SENTINEL]))


try:
    # Presupuesto persistente y compartido por todas las sesiones (cientos de usuarios).
    BUDGET = QuotaBudget(store=QuotaStore(QUOTA_DB_PATH))
except Exception:  # pragma: no cover - si el disco no permite escribir se degrada a memoria
    BUDGET = QuotaBudget()

# Si el mejor proveedor está en espera solo unos segundos, conviene aguardar y reintentar antes que
# degradar al análisis determinista. Por encima de este tope se pasa al siguiente proveedor.
ESPERA_MAXIMA = float(os.environ.get("AI_ESPERA_MAXIMA", "12") or 12)

# Tiempos de espera por tarea: generar 300-400 palabras en español con un prompt largo tarda bastante
# más que una respuesta corta. Un tope de 25 s hacía que la auditoría caducara y cayera al respaldo.
TIMEOUT_AUDITORIA = float(os.environ.get("AI_TIMEOUT_AUDITORIA", "150") or 150)
TIMEOUT_INTERPRETACION = float(os.environ.get("AI_TIMEOUT_INTERPRETACION", "90") or 90)

# Techo de reloj para TODA la cadena de proveedores, no para cada intento. La interfaz solo dice que
# «puede tardar varios minutos»: sin un techo global, N candidatos por M claves sumarían varios
# múltiplos del tope por intento y la espera real podría dispararse sin límite.
TIEMPO_TOTAL_MAXIMO = float(os.environ.get("AI_TIEMPO_TOTAL_MAXIMO", "339") or 339)
_SESSION_TIMESTAMPS: List[float] = []


def check_session_rate_limit() -> tuple[bool, str]:
    """Middleware de sesión: máximo 5 análisis por minuto, independiente del proveedor."""
    global _SESSION_TIMESTAMPS
    now = time.time()
    _SESSION_TIMESTAMPS = [ts for ts in _SESSION_TIMESTAMPS if now - ts < WINDOW_SECONDS]
    if len(_SESSION_TIMESTAMPS) >= MAX_REQUESTS_PER_MINUTE:
        espera = int(WINDOW_SECONDS - (now - _SESSION_TIMESTAMPS[0])) + 1
        return False, (
            f"Límite de tasa alcanzado (máximo {MAX_REQUESTS_PER_MINUTE} análisis por minuto). "
            f"Por favor espere {espera} segundos."
        )
    _SESSION_TIMESTAMPS.append(now)
    return True, ""


def _segundos_cabecera(valor: Any) -> float:
    """Convierte '9.022s' o '9' en segundos; 0 si no se puede."""
    if valor is None:
        return 0.0
    try:
        return float(str(valor).strip().rstrip("sS"))
    except (TypeError, ValueError):
        return 0.0


def _retry_after(resp: Any, status: int) -> float:
    """Espera real que pide el proveedor.

    Groq y otros publican el reinicio de su ventana en `x-ratelimit-reset-tokens` (por ejemplo 9 s)
    en lugar de `Retry-After`. Bloquear 60 s cuando la ventana se reinicia en 9 provoca que la
    aplicación se degrade al respaldo sin necesidad.
    """
    cabeceras = getattr(resp, "headers", None) or {}
    candidatos = [
        _segundos_cabecera(cabeceras.get("Retry-After")),
        _segundos_cabecera(cabeceras.get("x-ratelimit-reset-tokens")),
        _segundos_cabecera(cabeceras.get("x-ratelimit-reset-requests")),
        _segundos_cabecera(cabeceras.get("x-ratelimit-reset")),
    ]
    espera = max([valor for valor in candidatos if valor > 0], default=0.0)
    if espera > 0:
        return min(espera, 120.0)
    return 60.0 if status == 429 else 0.0


def _raise_for_status(resp: Any, provider: Provider) -> None:
    status = getattr(resp, "status_code", 0)
    if status and status >= 400:
        detalle = (
            " (el contenido enviado es demasiado grande para este proveedor)"
            if status == 413
            else ""
        )
        raise ProviderError(
            f"Error HTTP {status} del proveedor {provider.label}.{detalle}",
            retry_after=_retry_after(resp, status),
            status=status,
        )
    if status == 0:
        raise ProviderError(f"Sin respuesta válida del proveedor {provider.label}.")


def _openai_chat(
    provider: Provider,
    model: Model,
    messages: List[Dict[str, str]],
    json_mode: bool,
    timeout: float,
    clave: str = "",
    cuenta: str = "",
) -> str:
    cabeceras = {
        "Authorization": f"Bearer {clave or _secret(provider.env_key)}",
        "Content-Type": "application/json",
    }

    def enviar(forzar_json: bool):
        payload: Dict[str, Any] = {
            "model": model.model,
            "messages": messages,
            "temperature": 0.2,
        }
        if forzar_json:
            payload["response_format"] = {"type": "json_object"}
        return requests.post(
            f"{provider.base_url}/chat/completions",
            headers=cabeceras,
            json=payload,
            timeout=timeout,
        )

    resp = enviar(bool(json_mode))
    if json_mode and getattr(resp, "status_code", 0) == 400:
        # Groq y otros proveedores exigen que el prompt mencione "json" al forzar response_format.
        # Se reintenta sin forzarlo: el analizador de respuestas ya tolera texto alrededor del JSON.
        resp = enviar(False)
    _raise_for_status(resp, provider)
    data = resp.json()
    return str(data["choices"][0]["message"]["content"])


def _gemini_chat(
    provider: Provider,
    model: Model,
    messages: List[Dict[str, str]],
    json_mode: bool,
    timeout: float,
    clave: str = "",
    cuenta: str = "",
) -> str:
    sistema = [m["content"] for m in messages if m.get("role") == "system"]
    contenidos = [
        {
            "role": "model" if m.get("role") == "assistant" else "user",
            "parts": [{"text": m.get("content", "")}],
        }
        for m in messages
        if m.get("role") != "system"
    ]
    payload: Dict[str, Any] = {"contents": contenidos}
    if sistema:
        payload["systemInstruction"] = {"parts": [{"text": "\n".join(sistema)}]}
    if json_mode:
        payload["generationConfig"] = {"responseMimeType": "application/json"}

    resp = requests.post(
        f"{provider.base_url}/models/{model.model}:generateContent",
        params={"key": clave or _secret(provider.env_key)},
        json=payload,
        timeout=timeout,
    )
    _raise_for_status(resp, provider)
    data = resp.json()
    partes = data["candidates"][0]["content"]["parts"]
    # Las partes se separan con doble salto para no pegar secciones distintas: el analizador de
    # secciones de la interpretación ejecutiva divide precisamente por ese separador.
    fragmentos = [str(parte.get("text", "")).strip() for parte in partes]
    return "\n\n".join(fragmento for fragmento in fragmentos if fragmento)


def _cloudflare_chat(
    provider: Provider,
    model: Model,
    messages: List[Dict[str, str]],
    json_mode: bool,
    timeout: float,
    clave: str = "",
    cuenta: str = "",
) -> str:
    cuenta = cuenta or _secret(provider.account_env)
    if not cuenta:
        raise ProviderError(
            f"Falta {provider.account_env} para {provider.label}."
        )
    resp = requests.post(
        f"{provider.base_url}/accounts/{cuenta}/ai/run/{model.model}",
        headers={
            "Authorization": f"Bearer {clave or _secret(provider.env_key)}",
            "Content-Type": "application/json",
        },
        json={"messages": messages},
        timeout=timeout,
    )
    _raise_for_status(resp, provider)
    data = resp.json()
    resultado = data.get("result")
    if isinstance(resultado, dict):
        if isinstance(resultado.get("response"), str):
            return resultado["response"]
        choices = resultado.get("choices")
        if choices:
            return str(choices[0]["message"]["content"])
    if isinstance(resultado, str):
        return resultado
    choices = data.get("choices")
    if choices:
        return str(choices[0]["message"]["content"])
    raise ProviderError(f"Respuesta no reconocida del proveedor {provider.label}.")


_ADAPTERS: Dict[str, Callable[..., str]] = {
    "openai": _openai_chat,
    "gemini": _gemini_chat,
    "cloudflare": _cloudflare_chat,
}


def chat(
    model_id: str,
    messages: List[Dict[str, str]],
    *,
    json_mode: bool | None = None,
    timeout: float = 25.0,
    catalog: Catalog | None = None,
    clave: str = "",
    cuenta: str = "",
) -> str:
    """Llama a un modelo concreto del catálogo y devuelve su texto."""
    catalog = catalog or load_catalog()
    model = catalog.models.get(model_id)
    if model is None:
        raise ProviderError(f"El modelo '{model_id}' no está en el catálogo.")
    provider = catalog.providers[model.provider]
    if not provider_is_configured(provider):
        raise ProviderError(f"{provider.label} no tiene credenciales configuradas.")
    adaptador = _ADAPTERS.get(provider.protocol)
    if adaptador is None:
        raise ProviderError(f"Protocolo no soportado: {provider.protocol}.")

    usar_json = model.json_mode if json_mode is None else bool(json_mode and model.json_mode)
    try:
        return adaptador(provider, model, messages, usar_json, timeout, clave, cuenta)
    except ProviderError:
        raise
    except requests.RequestException as exc:
        raise ProviderError(f"No se pudo conectar con {provider.label}: {type(exc).__name__}.") from exc
    except Exception as exc:  # noqa: BLE001 - cualquier fallo degrada al siguiente proveedor
        raise ProviderError(f"Fallo al consultar {provider.label}: {type(exc).__name__}.") from exc


def chat_with_fallback(
    task: str,
    messages: List[Dict[str, str]],
    *,
    model_id: str = "auto",
    json_mode: bool | None = None,
    budget: QuotaBudget | None = None,
    timeout: float = 25.0,
    catalog: Catalog | None = None,
    usuario: str = "",
    limite_segundos: float | None = TIEMPO_TOTAL_MAXIMO,
) -> CallResult:
    """Intenta el modelo elegido y, si falla, recorre la cadena de respaldo de la tarea.

    `limite_segundos` acota el reloj de toda la cadena (todos los candidatos y claves), no el de
    cada intento: así el tiempo máximo que percibe el usuario coincide con el que anuncia la
    interfaz en lugar de multiplicarse por el número de proveedores de respaldo. Por omisión se
    aplica `TIEMPO_TOTAL_MAXIMO` (varios minutos: la interfaz no promete una cifra exacta); pase 0 o
    un valor negativo para desactivar el techo.
    """
    catalog = catalog or load_catalog()
    presupuesto = budget if budget is not None else BUDGET
    resultado = CallResult()

    inicio = time.monotonic()
    limite = float(limite_segundos) if limite_segundos and limite_segundos > 0 else float("inf")

    def _restante() -> float:
        return limite - (time.monotonic() - inicio)

    candidatos: List[str] = []
    elegido = legacy_model_id(model_id) if model_id else "auto"
    if elegido and elegido != "auto":
        if elegido in catalog.models:
            candidatos.append(elegido)
        else:
            resultado.error = f"El modelo '{elegido}' no está en el catálogo; se usa la cadena automática. "
    for candidato in resolve_chain(task, catalog):
        if candidato not in candidatos:
            candidatos.append(candidato)

    motivos: List[str] = []
    ya_espero = False
    agotado = False
    for candidato in candidatos:
        if agotado:
            break
        if candidato == LOCAL_SENTINEL:
            break
        if _restante() <= 1.0:
            agotado = True
            motivos.append("Tiempo máximo de espera agotado; se usa el análisis determinista.")
            break
        model = catalog.models[candidato]
        provider = catalog.providers[model.provider]
        if not model_is_available(model, catalog):
            motivos.append(f"{provider.label}: sin credenciales")
            continue
        credenciales = provider_credentials(provider)
        if not credenciales:
            motivos.append(f"{provider.label}: sin credenciales")
            continue
        # Rotación: ante un 429 se pasa a la siguiente cuenta del mismo proveedor.
        for indice, clave, cuenta in credenciales:
            restante = _restante()
            if restante <= 1.0:
                agotado = True
                motivos.append("Tiempo máximo de espera agotado; se usa el análisis determinista.")
                break
            permitido, motivo = presupuesto.allows(provider, usuario=usuario, clave=indice)
            if not permitido:
                espera = presupuesto.espera_restante(provider, clave=indice)
                if (
                    espera
                    and espera <= ESPERA_MAXIMA
                    and not ya_espero
                    and espera + 0.5 < restante
                ):
                    # Ventana a punto de reiniciarse: se aguarda y se reintenta una sola vez.
                    time.sleep(espera + 0.5)
                    ya_espero = True
                    permitido, motivo = presupuesto.allows(
                        provider, usuario=usuario, clave=indice
                    )
                if not permitido:
                    motivos.append(motivo)
                    continue
            etiqueta = model.label if indice <= 0 else f"{model.label} (clave {indice + 1})"
            try:
                texto = chat(
                    candidato,
                    messages,
                    json_mode=json_mode,
                    timeout=min(timeout, max(restante, 1.0)),
                    catalog=catalog,
                    clave=clave,
                    cuenta=cuenta,
                )
            except ProviderError as exc:
                motivos.append(f"{etiqueta}: {exc}")
                # Una llamada fallida también consume cuota y puede pedir espera.
                presupuesto.consume(provider.id, usuario=usuario, exito=False, clave=indice)
                if exc.retry_after:
                    presupuesto.block_for(provider.id, exc.retry_after, clave=indice)
                continue
            presupuesto.consume(provider.id, usuario=usuario, clave=indice)
            if not str(texto).strip():
                motivos.append(f"{etiqueta}: respuesta vacía")
                continue
            resultado.text = str(texto).strip()
            resultado.model_id = model.id
            resultado.model_label = model.label
            resultado.provider_label = provider.label
            resultado.source = "ai"
            resultado.attempts = motivos
            return resultado

    resultado.source = "fallback_local"
    resultado.attempts = motivos
    if not motivos:
        resultado.error = "No hay proveedores gratuitos configurados."
    else:
        resultado.error = " | ".join(motivos)
    return resultado


LISTABLE_PROTOCOLS = {"openai", "gemini"}


def list_provider_models(provider_id: str, catalog: Catalog | None = None) -> List[str]:
    """Lista los identificadores de modelo que el proveedor publica ahora mismo."""
    catalog = catalog or load_catalog()
    provider = catalog.providers.get(provider_id)
    if provider is None:
        raise ProviderError(f"Proveedor desconocido: {provider_id}.")
    if provider.protocol not in LISTABLE_PROTOCOLS:
        raise ProviderError(f"{provider.label} no publica un listado consultable de modelos.")
    try:
        if provider.protocol == "gemini":
            resp = requests.get(
                f"{provider.base_url}/models",
                params={"key": _secret(provider.env_key)},
                timeout=20,
            )
        else:
            cabeceras = {}
            if provider.env_key and _secret(provider.env_key):
                cabeceras["Authorization"] = f"Bearer {_secret(provider.env_key)}"
            resp = requests.get(f"{provider.base_url}/models", headers=cabeceras, timeout=20)
    except requests.RequestException as exc:
        raise ProviderError(f"No se pudo consultar {provider.label}: {type(exc).__name__}.") from exc
    _raise_for_status(resp, provider)
    data = resp.json()
    if provider.protocol == "gemini":
        return [str(item.get("name", "")).split("/")[-1] for item in data.get("models", [])]
    return [str(item.get("id", "")) for item in data.get("data", [])]


def verify_catalog(catalog: Catalog | None = None) -> Dict[str, Any]:
    """Contrasta el catálogo con la lista real de modelos de cada proveedor disponible."""
    catalog = catalog or load_catalog()
    informe: Dict[str, Any] = {}
    for pid, provider in catalog.providers.items():
        en_catalogo = sorted(m.model for m in catalog.models.values() if m.provider == pid)
        if not provider_is_configured(provider):
            informe[pid] = {"estado": "sin credenciales", "en_catalogo": en_catalogo}
            continue
        if provider.protocol not in LISTABLE_PROTOCOLS:
            informe[pid] = {
                "estado": "sin listado público",
                "en_catalogo": en_catalogo,
                "nota": "Este proveedor no expone un endpoint de modelos; verifique en su panel.",
            }
            continue
        try:
            disponibles = set(list_provider_models(pid, catalog))
        except ProviderError as exc:
            informe[pid] = {"estado": f"error: {exc}", "en_catalogo": en_catalogo}
            continue
        informe[pid] = {
            "estado": "ok",
            "en_catalogo": en_catalogo,
            "en_catalogo_ausentes_en_proveedor": sorted(set(en_catalogo) - disponibles),
            "en_proveedor_no_catalogados": sorted(disponibles - set(en_catalogo))[:20],
            "total_en_proveedor": len(disponibles),
        }
    return informe


def has_any_configured_provider(catalog: Catalog | None = None) -> bool:
    """True si al menos un proveedor gratuito tiene credenciales."""
    catalog = catalog or load_catalog()
    return any(provider_is_configured(provider) for provider in catalog.providers.values())


def reset_session_rate_limit() -> None:
    """Reinicia el limitador de sesión (se usa en las pruebas)."""
    global _SESSION_TIMESTAMPS
    _SESSION_TIMESTAMPS = []


def reset_all_limits() -> None:
    """Reinicia el limitador de sesión y el presupuesto de cuota de todos los proveedores."""
    reset_session_rate_limit()
    BUDGET.reset()


def configuration_help(catalog: Catalog | None = None) -> str:
    """Mensaje accionable cuando no hay ninguna clave gratuita configurada."""
    catalog = catalog or load_catalog()
    detalle = "\n".join(
        f"• {provider.label}: {provider.signup}"
        for provider in catalog.providers.values()
        if provider.signup
    )
    return (
        "El dictamen con IA está inactivo porque no hay ninguna clave de proveedor configurada. "
        "Todas las claves del catálogo son gratuitas y no piden tarjeta: cree la cuenta, copie la clave "
        "y péguela en el archivo .env del proyecto (vea .env.example).\n\n"
        f"{detalle}\n\n"
        "Mientras tanto se muestra el análisis determinista del sistema, que no necesita conexión."
    )


def quota_snapshot(usuario: str = "", catalog: Catalog | None = None) -> Dict[str, Any]:
    """Estado de la cuota compartida, para el panel de la interfaz."""
    catalog = catalog or load_catalog()
    # Dos consultas agregadas: antes se hacían hasta cien y eso penalizaba cada interacción.
    consumo = BUDGET.consumo_por_clave()
    bloqueos = BUDGET.bloqueos()
    ahora = time.time()
    usadas_totales: Dict[str, int] = {}
    for contable, datos in consumo.items():
        base = contable.split("#")[0]
        usadas_totales[base] = usadas_totales.get(base, 0) + datos.get("dia", 0)
    filas: List[Dict[str, Any]] = []
    for provider in catalog.providers.values():
        credenciales = provider_credentials(provider)
        if provider.requires_key:
            etiqueta_claves: Any = str(len(credenciales))
            indices = [indice for indice, _c, _k in credenciales]
            if not credenciales:
                filas.append(
                    {
                        "Proveedor": provider.label,
                        "Claves": "0",
                        "Usadas hoy": 0,
                        "Tope diario": str(provider.rpd) if provider.rpd else "sin tope",
                        "Restantes": 0,
                        "Disponible ahora": "no",
                        "Motivo": "sin clave configurada",
                    }
                )
                continue
        else:
            etiqueta_claves = "anónimo"
            indices = [-1]

        disponible = False
        motivo = ""
        usadas_dia = 0
        restantes = 0
        for indice in indices:
            contable = BUDGET.clave_id(provider.id, indice)
            datos = consumo.get(contable, {})
            usadas_dia += datos.get("dia", 0)
            excedido_dia = bool(provider.rpd) and datos.get("dia", 0) >= provider.rpd
            excedido_minuto = bool(provider.rpm) and datos.get("minuto", 0) >= provider.rpm
            bloqueado = bloqueos.get(contable, 0.0) > ahora
            restantes += max(provider.rpd - datos.get("dia", 0), 0) if provider.rpd else 0
            if bloqueado:
                motivo = motivo or f"{provider.label} en espera por límite del proveedor."
            elif excedido_dia:
                motivo = motivo or f"{provider.label} alcanzó su tope diario ({provider.rpd})."
            elif excedido_minuto:
                motivo = motivo or f"{provider.label} alcanzó su tope por minuto ({provider.rpm})."
            else:
                disponible = True
        if not disponible and not motivo:
            motivo = "sin cuota disponible"

        filas.append(
            {
                "Proveedor": provider.label,
                "Claves": etiqueta_claves,
                "Usadas hoy": usadas_dia,
                "Tope diario": (
                    str(provider.rpd * max(len(indices), 1)) if provider.rpd else "sin tope"
                ),
                "Restantes": restantes if provider.rpd else -1,
                "Disponible ahora": "sí" if disponible else "no",
                "Motivo": motivo,
            }
        )
    return {
        "proveedores": filas,
        "claves_totales": sum(
            len(provider_credentials(provider)) for provider in catalog.providers.values()
        ),
        "tope_por_usuario": BUDGET.user_daily_cap,
        "usadas_por_usuario": BUDGET.user_usage(usuario),
        "usadas_totales": usadas_totales,
    }


def catalog_summary() -> Dict[str, Any]:
    """Resumen del catálogo para la interfaz."""
    catalog = load_catalog()
    return {
        "version": catalog.version,
        "actualizado": catalog.raw.get("updated_at", ""),
        "politica": catalog.raw.get("policy", ""),
        "proveedores": describe_providers(catalog),
        "total_modelos": len(catalog.models),
        "modelos_disponibles": len(available_models(catalog)),
        "presupuesto": BUDGET.snapshot(),
    }
