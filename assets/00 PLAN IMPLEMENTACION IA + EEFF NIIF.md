# PLAN DE IMPLEMENTACIÓN
## GJVcorp Business Plan Platform — (A) IA multi-modelo gratuita y actualizable · (B) EEFF proyectados en formato Supercias NIIF

| Campo | Valor |
|---|---|
| Proyecto | `C:\codeDESARROLLO\GJVcorp_BusinessPLAN` |
| Base de código auditada | `GJVbp.py` 3.433 líneas · `exporters.py` 2.773 · `finance.py` 1.377 · `ai_auditor.py` 468 · `ui_helpers.py` 142 |
| Versión documentada de partida | `v0.64` (respaldos reales `v068`/`v069`) |
| Entorno verificado | Python 3.11.0 · Streamlit 1.60.0 · pandas 3.0.5 · numpy 2.4.6 · plotly 6.9.0 · matplotlib 3.11.1 · fpdf2 · openpyxl |
| Alcance | 2 hilos independientes y paralelizables |
| Esfuerzo estimado | Hilo A: 4,5 días · Hilo B: 8,25 días · Total 12,75 días-persona (≈ 8-9 días en paralelo) |
| Fecha del plan | 13 de septiembre de 2026 |

---

## Estado de ejecución (actualizado el 17/09/2026)

| Hilo | Estado | Evidencia |
|---|---|---|
| A — IA multi-modelo gratuita y actualizable | **Completado** | `ai_catalog.json` (7 proveedores, 28 modelos, cadenas por tarea), `ai_providers.py` (3 adaptadores de protocolo, rotación de claves, techo de reloj), `ai_quota.py` (cuota compartida en SQLite), selector e interfaz con declaración del modelo efectivo; `test_ai_providers.py` y `test_ai_quota.py` |
| B0 — Catálogo NIIF Supercias | **Completado** | `assets/niif/supercias_catalogo_esf.json` (376 cuentas) y `..._eri.json` (246) |
| B1 — Brechas del motor: 15 % trabajadores y reserva legal | **Completado** | `finance.py`; balance cuadrado; 4 pruebas nuevas |
| B2 — Mapeo NIIF y validaciones de cuadre | **Completado** | `niif_mapping.py`; validaciones V1 a V8 en verde |
| B3 — Exportadores PDF y Excel | **Completado** | `create_niif_projection_pdf` y `create_niif_projection_excel` en `exporters.py` |
| B4 — Interfaz, pruebas y documentación | **Completado** | Pestaña 7; `test_niif_mapping.py` (11 pruebas); manual y CHANGELOG al día |
| Restricción legal de la declaración jurada | **Completado** | `legal_constraints.py`, etiqueta PROYECCIÓN en el pie y prueba de regresión |

**Trabajo adicional ya ejecutado:** corrección de las 10 inconsistencias de la auditoría técnica,
reemplazo de la API retirada `components.html` por `st.video`, clasificación configurable en
`assets/niif/niif_clasificacion.json`, normalización de la tipografía que envían los modelos (evita
párrafos colapsados y «?» en los PDF), encabezado del informe que declara el modelo real y ciclo del
botón de auditoría (bloqueado mientras corre, libre al terminar). Versión actual de la aplicación:
**v0.77**, con **152 pruebas** en verde.

**Decisión de política que corrige el apartado 0:** la recomendación inicial de usar **GitHub Models**
y **modelos locales** (Ollama/vLLM) quedó **descartada por decisión del proyecto**. El sistema solo
admite proveedores **remotos, gratuitos y sin tarjeta**, y la carga del catálogo **falla** si alguno
declara lo contrario. DeepSeek se obtiene por vías gratuitas admitidas (Cloudflare Workers AI y
OpenRouter `:free`), no por su API oficial de pago.

**Simplificaciones vigentes del mapeo NIIF** (documentadas en el manual y en el propio módulo): el
inventario se reporta como materia prima; la nómina completa va a gastos administrativos; y la
participación de trabajadores y el impuesto a la renta se liquidan en el mismo ejercicio.

---

## 0. Resumen ejecutivo

**Hilo A — IA.** Hoy la aplicación tiene **3 asistentes cableados en duro** (`Gemini 2.5 Flash`, `Llama 3.1`, `Gemma 2`), un cliente HTTP por proveedor escrito a mano, un *rate limiter* fijo de 5 req/min y un respaldo local con voz propia. El plan sustituye eso por un **registro declarativo de modelos (`ai_catalog.json`) + adaptadores por protocolo + cadenas de respaldo + presupuesto de cuota**, de modo que **agregar, retirar o cambiar de modelo sea edición de datos, no de código**. Se incorporan los proveedores con **capa gratuita permanente y sin tarjeta** verificados a la fecha.

**Respuesta directa sobre DeepSeek:** la **API oficial de DeepSeek NO es gratuita** (no otorga crédito de prueba; sus variantes `:free` fueron retiradas del pool gratuito de OpenRouter a mediados de 2026). Este apartado proponía dos vías de $0 —**GitHub Models** y **ejecución local** con Ollama/vLLM— que el proyecto **descartó después** (véase «Estado de ejecución»): el sistema solo admite proveedores remotos, gratuitos y sin tarjeta. DeepSeek se obtiene por las vías admitidas: **Cloudflare Workers AI** (`DeepSeek R1 Distill Qwen 32B`) y **OpenRouter `:free`**, cuando el proveedor las publica.

**Hilo B — EEFF NIIF.** Se añade un entregable nuevo: **proyección del Estado de Situación Financiera y del Estado de Resultado Integral en la estructura oficial de la Superintendencia de Compañías, Valores y Seguros (formulario `SCV.NIIF.6196.2025.1`)**. La estructura exacta ya fue extraída de los dos PDF aportados y convertida a catálogo máquina-legible: **376 cuentas para el ESF y 246 para el ERI, sin duplicados**, conservando la jerarquía por prefijo y **el orden físico del formulario** (clave para transcribir). El plan detalla el mapeo cuenta por cuenta, las **10 brechas** que hoy impiden un ESF NIIF correcto (entre ellas la **participación del 15 % a trabajadores** y la **reserva legal**, que el motor no calcula) y el diseño de los entregables PDF/Excel.

**Restricción de coste respetada:** ningún componente de este plan requiere tarjeta de crédito, plan de pago ni consumo mínimo.

---

# HILO A — IA multi-modelo, gratuita y actualizable

## A.1 Diagnóstico del estado actual (evidencia)

| Elemento | Ubicación real | Problema para "más modelos / actualizable" |
|---|---|---|
| Selector de asistentes | `GJVbp.py:1958-1964` — `st.selectbox(["Gemini 2.5 Flash","Llama 3.1","Gemma 2"])` | Lista literal en la UI |
| Enrutado por nombre | `ai_auditor.py:283-291` — `if assistant_choice == "Gemini 2.5 Flash": ... elif "Llama 3.1": ...` | Agregar un modelo exige tocar 4 ramas |
| Cliente Gemini | `ai_auditor.py:220-235` `call_gemini_api` | Protocolo nativo, URL y payload fijos |
| Cliente Groq | `ai_auditor.py:237-254` `call_groq_api` | Modelo por parámetro, pero proveedor fijo |
| Rate limiter | `ai_auditor.py:29-92` — 5 req/min en memoria | Un único presupuesto global; ignora el límite real de cada proveedor |
| Respaldo local | `ai_auditor.py:94-218` `_local_fallback_audit` | Ramas por `"llama"`, `"gemma"`, resto → Gemini |
| Modelo hardcodeado | `ai_auditor.py:14` `GEMINI_MODEL_NAME = "gemini-2.5-flash"` | Un solo modelo por proveedor |
| Claves | `.env` (`GEMINI_API_KEY`, `GROQ_API_KEY`) + `st.secrets` | Sólo 2 proveedores |
| Salida estructurada | `run_ai_audit` → `json.loads` con tolerancia | No todos los modelos soportan `response_format=json_object` |

**Conclusión:** el diseño actual es de "2 proveedores", no de "catálogo". Es la raíz del trabajo del Hilo A.

## A.2 ¿Se puede incluir DeepSeek gratis? — respuesta documentada

| Vía | ¿$0 permanente? | Detalle verificado | Recomendación |
|---|---|---|---|
| **API oficial DeepSeek** | ❌ | La API es **paga** (aprox. USD 0,22/1M entrada y 0,66/1M salida en horario valle) y **no entrega crédito de prueba** a cuentas nuevas. Existe una referencia previa de "10M de tokens de prueba" en documentación de junio de 2026, pero la propia documentación de agosto de 2026 la contradice: cuenta nueva = saldo cero. | **No incluir como opción por defecto.** Dejar el adaptador listo y desactivado. |
| **OpenRouter (variantes `:free` de DeepSeek)** | ❌ | Las variantes gratuitas de DeepSeek **fueron retiradas del pool gratuito a mediados de 2026**; hoy las entradas DeepSeek en OpenRouter son de pago (desde ~USD 0,035/1M de entrada en V4 Flash). | No cuenta como gratis |
| **GitHub Models** | ✅ | Sirve **`DeepSeek-R1`, `DeepSeek-R1-0528` y `DeepSeek-V3-0324`** gratis con cuenta GitHub, sobre endpoint compatible con Azure OpenAI (`https://models.inference.ai.azure.com`). | ✅ **Vía principal para DeepSeek por API** |
| **Local (Ollama / vLLM)** | ✅ | Pesos **MIT**; `deepseek-r1` en destilados 7B/8B/14B/32B corre en equipo de escritorio. Sin coste por token, sin límites y sin salida de datos. | ✅ **Vía principal para planes confidenciales** |
| Agregadores con crédito de bienvenida | ⚠️ | Créditos de USD 1-30, caducan o exigen tarjeta. | Solo evaluación puntual |

## A.3 Catálogo de modelos gratuitos a incorporar (verificado a la fecha)

Leyenda: **RPD** = solicitudes/día · **RPM** = solicitudes/minuto · todas las capas son **sin tarjeta de crédito**.

### A.3.1 Proveedores y modelos

| # | Proveedor | Modelos a registrar | Transporte | Cuota gratuita | Notas |
|---|---|---|---|---|---|
| 1 | **GitHub Models** | `DeepSeek-R1`, `DeepSeek-R1-0528`, `DeepSeek-V3-0324`, `gpt-5`, `gpt-5-mini`, `gpt-4.1`, `gpt-4o`, `o4-mini`, `Llama-3.3-70B`, `Llama-4-Scout`, `Llama-4-Maverick`, `Mistral-Medium-3`, `Phi-4`, `Cohere-Command-A`, `Grok-3` | OpenAI-compatible (Azure) | Depende del tier de Copilot; **límites de tokens muy restrictivos** | **Única vía $0 a DeepSeek vía API.** Token = PAT de GitHub |
| 2 | **Google AI Studio** | `gemini-3-flash`, `gemini-3.1-flash-lite`, `gemini-2.5-flash`, `gemini-2.5-flash-lite`, `gemma-3-27b-it`, `gemma-3-12b-it`, `gemma-3-4b-it` | Nativo (Gemini) | 250.000 TPM; 5-15 RPM; 20-500 RPD según modelo; Gemma 14.400 RPD | ⚠️ Fuera de UE/UK/CH/EEE **los datos se usan para entrenamiento**. Ya integrado |
| 3 | **Groq** | `openai/gpt-oss-120b`, `gpt-oss-20b`, `llama-3.3-70b-versatile`, `llama-4-scout`, `llama-4-maverick`, `qwen/qwen3-32b`, `moonshotai/kimi-k2-instruct`, `groq/compound` | OpenAI-compatible | 250-14.400 RPD; 6.000-70.000 TPM | Muy baja latencia. Ya integrado (parcial) |
| 4 | **Cerebras** | `gpt-oss-120b`, `qwen-3-235b-a22b`, `llama3.3-70b`, `qwen-3-32b`, `zai-glm-4.6` | OpenAI-compatible | 30 RPM · 900 RPH · 14.400 RPD · **1M tokens/día** | **Mayor volumen gratuito** para lotes |
| 5 | **OpenRouter** | `openai/gpt-oss-120b:free`, `gpt-oss-20b:free`, `qwen/qwen3-coder:free` (1M contexto), `qwen3-next-80b-a3b-instruct:free`, `z-ai/glm-4.5-air:free`, `google/gemma-3-27b-it:free`, `gemma-3-12b-it:free`, `meta-llama/llama-3.3-70b-instruct:free`, `nousresearch/hermes-3-llama-3.1-405b:free`, `nvidia/nemotron-3-nano-30b-a3b:free`, `stepfun/step-3.5-flash:free` | OpenAI-compatible | 20 RPM · **50 RPD** (1.000 RPD con recarga única de USD 10) | **Una sola clave para 20+ modelos** y conmutación por caída |
| 6 | **Mistral La Plateforme** | `mistral-small-3.1`, `codestral` | OpenAI-compatible | ~1.000 M tokens/mes | Requiere **opt-in** de entrenamiento con los datos |
| 7 | **Cloudflare Workers AI** | 70+ modelos del catálogo | OpenAI parcial | ~10.000 neuronas/día | Contexto corto (2K-8K) |
| 8 | **NVIDIA NIM** | `nemotron`, variantes Llama | OpenAI parcial | ~1.000 RPD | Alternativa de respaldo |
| 9 | **HuggingFace Inference Providers** | 100K+ modelos OSS | OpenAI parcial | Cuota comunitaria | Último recurso remoto |
| 10 | **Ollama (local)** | `deepseek-r1:7b/8b/14b/32b`, `qwen3`, `gpt-oss:20b`, `gemma3`, `llama3.3` | OpenAI local (`http://localhost:11434/v1`) | **Ilimitado** | $0 real, privado, sin red |

> **Cohere** se omite del catálogo por defecto: su capa gratuita es **exclusivamente no comercial** (~100 RPD), incompatible con planes de negocio de clientes.

### A.3.2 Perfil de enrutado por tarea

| Tarea | Requisito | Cadena primaria | Respaldo |
|---|---|---|---|
| Auditoría AI (JSON estricto) | Salida JSON + razonamiento | `github/DeepSeek-R1` → `cerebras/gpt-oss-120b` → `groq/gpt-oss-120b` | `google/gemini-2.5-flash` → `openrouter/gpt-oss-120b:free` → respaldo local |
| Interpretación Montecarlo (texto 3 secciones) | Redacción ejecutiva | `google/gemini-2.5-flash` → `groq/llama-3.3-70b-versatile` | `cerebras/llama3.3-70b` → `github/gpt-4.1` → respaldo local |
| Redacción/análisis largo | Contexto grande | `openrouter/qwen3-coder:free` (1M) | `google/gemini-2.5-flash` |
| Modo privado (sin red) | Cero salida de datos | `ollama/deepseek-r1:14b` | Respaldo local determinista |

## A.4 Arquitectura propuesta

```
GJVbp.py  (UI: selector dinámico, badges, presupuesto)
    │
    ▼
ai_providers.py            ← NUEVO: registro + adaptadores + cadenas + presupuesto
    │   ├── load_catalog()            lee ai_catalog.json (validado)
    │   ├── available_models()        filtra por clave presente / Ollama vivo
    │   ├── chat(model_id, msgs, json_mode)  → unifica protocolos
    │   ├── resolve_chain(task)       cadena de respaldo por tarea
    │   └── QuotaBudget               RPM/RPD por proveedor, lee Retry-After
    │
    ▼
ai_auditor.py              ← MODIFICADO: run_ai_audit(model_id), interpretación
    │   └── _local_fallback_audit()   respaldo local (voz por FAMILIA, no por nombre)
    ▼
ai_catalog.json            ← NUEVO: datos, no código (aquí se "actualiza" el sistema)
```

**Principios de diseño**
1. **El catálogo es dato.** Añadir un modelo = añadir un objeto JSON. Cero cambios en `.py`.
2. **Un adaptador por protocolo, no por proveedor.** `openai_chat`, `gemini_chat`, `ollama_chat`. Un proveedor nuevo casi siempre reutiliza un protocolo existente.
3. **Degradación garantizada.** Toda cadena termina en el respaldo local determinista: la app **nunca** se queda sin respuesta.
4. **Sin secretos en claro.** Claves sólo por `.env`/`st.secrets`; errores HTTP redactados (ya existe prueba de regresión que lo verifica).

## A.5 Esquema del catálogo (`ai_catalog.json`)

```json
{
  "catalog_version": 1,
  "updated_at": "2026-09-13",
  "providers": {
    "github": {
      "label": "GitHub Models",
      "protocol": "openai",
      "base_url": "https://models.inference.ai.azure.com",
      "env_key": "GITHUB_MODELS_TOKEN",
      "rpm": 15, "rpd": 150,
      "free": true, "card_required": false, "trains_on_data": false
    },
    "google": {
      "label": "Google AI Studio",
      "protocol": "gemini",
      "base_url": "https://generativelanguage.googleapis.com/v1beta",
      "env_key": "GEMINI_API_KEY",
      "rpm": 5, "rpd": 20,
      "free": true, "card_required": false, "trains_on_data": true,
      "privacy_note": "Fuera de UE/UK/CH/EEE los prompts pueden usarse para entrenamiento."
    },
    "cerebras": {
      "label": "Cerebras",
      "protocol": "openai",
      "base_url": "https://api.cerebras.ai/v1",
      "env_key": "CEREBRAS_API_KEY",
      "rpm": 30, "rpd": 14400, "tokens_per_day": 1000000,
      "free": true, "card_required": false
    },
    "ollama": {
      "label": "Local (Ollama)",
      "protocol": "openai",
      "base_url": "http://localhost:11434/v1",
      "env_key": null,
      "free": true, "local": true, "offline_capable": true
    }
  },
  "models": [
    {
      "id": "github/deepseek-r1",
      "provider": "github",
      "model": "DeepSeek-R1",
      "label": "DeepSeek R1 — GitHub Models",
      "family": "deepseek",
      "tier": "razonamiento",
      "json_mode": false,
      "context_tokens": 65536,
      "enabled": true
    },
    {
      "id": "cerebras/gpt-oss-120b",
      "provider": "cerebras",
      "model": "gpt-oss-120b",
      "label": "GPT-OSS 120B — Cerebras",
      "family": "gpt-oss",
      "tier": "razonamiento",
      "json_mode": true,
      "context_tokens": 131072,
      "enabled": true
    },
    {
      "id": "ollama/deepseek-r1-14b",
      "provider": "ollama",
      "model": "deepseek-r1:14b",
      "label": "DeepSeek R1 14B — Local",
      "family": "deepseek",
      "tier": "razonamiento",
      "json_mode": false,
      "enabled": true,
      "local": true
    }
  ],
  "chains": {
    "audit": ["github/deepseek-r1", "cerebras/gpt-oss-120b", "groq/gpt-oss-120b", "google/gemini-2.5-flash", "openrouter/gpt-oss-120b:free", "local"],
    "montecarlo": ["google/gemini-2.5-flash", "groq/llama-3.3-70b-versatile", "cerebras/llama3.3-70b", "local"],
    "narrative": ["openrouter/qwen3-coder:free", "google/gemini-2.5-flash", "local"]
  }
}
```

## A.6 Cambios por archivo

| Archivo | Acción | Contenido |
|---|---|---|
| `ai_catalog.json` | **Nuevo** | Catálogo de A.5 (proveedores, modelos, cadenas) |
| `ai_providers.py` | **Nuevo** (~320 líneas) | `load_catalog()`, `validate_catalog()`, `available_models()`, `chat()`, `resolve_chain()`, `QuotaBudget`, `ProviderError` |
| `ai_auditor.py` | Modificar | Firma `run_ai_audit(draft, model_id="auto")` y `generate_monte_carlo_interpretation(..., model_id="auto")`; borrar `call_gemini_api`/`call_groq_api` (los absorben los adaptadores); `_local_fallback_audit` pasa a ramificar por **familia** (`deepseek`, `qwen`, `gpt-oss`, `gemini`, `llama`, `gemma`) reutilizando el texto existente y añadiendo una voz nueva para DeepSeek/qwen/gpt-oss |
| `GJVbp.py` | Modificar | `show_ai_audit_modal` (líneas 1946-2100): selector dinámico agrupado por proveedor + opción **"🔄 Auto (mejor disponible)"**, badge de estado por modelo (`●` clave OK / `○` sin clave / `◌` local), panel lateral de presupuesto consumido, persistencia en `session_state["ai_model_id"]`. Se conserva `reset_ai_audit_results` como `on_change` |
| `.env.example` | Modificar | Añadir `GITHUB_MODELS_TOKEN`, `CEREBRAS_API_KEY`, `OPENROUTER_API_KEY`, `MISTRAL_API_KEY`, `OLLAMA_BASE_URL` |
| `requirements.txt` | Modificar | Declarar `requests>=2.32` (hoy se usa sin declarar) |
| `test_ai_providers.py` | **Nuevo** (~180 líneas) | Ver A.9 |
| `assets/README.md`, `assets/MANUAL_OPERATIVO_USUARIO.md`, `assets/00 CHANGELOG…md` | Modificar | Documentar catálogo, coste $0, privacidad y cómo añadir modelos |

**Compatibilidad:** los IDs `"Gemini 2.5 Flash" | "Llama 3.1" | "Gemma 2"` guardados en `session_state` o en borradores JSON se traducen por tabla de equivalencias al nuevo `model_id`. Los borradores existentes siguen cargando.

## A.7 "Upgradeable": cómo se actualizan los modelos sin reescribir código

1. **Edición manual del catálogo** — añadir/retirar un modelo es un bloque JSON.
2. **`tools/refresh_ai_catalog.py` (opcional, no bloqueante)** — consulta endpoints públicos de catálogo (OpenRouter `/api/v1/models`, sin clave; y `/models` de los proveedores con clave) y **propone** un parche del catálogo. Se ejecuta a mano; **nunca** en el arranque de la app (la app debe funcionar sin red).
3. **Tolerancia a la desaparición de un modelo** — si un `model_id` deja de existir o el proveedor responde 404, la cadena avanza al siguiente y se registra una advertencia visible; la app no falla.
4. **`catalog_version` + `updated_at`** visibles en la UI, con aviso si el catálogo tiene más de 180 días.
5. **Modo privado** — interruptor "Sólo local (Ollama)" que restringe el catálogo a `local: true`, para planes que no deben salir del equipo.

## A.8 UI (pestaña de auditoría y pestaña 4)

```
┌─ Auditoría AI del Plan de Negocios ─────────────────────────────┐
│ Asistente:  [ 🔄 Auto (mejor disponible)            ▾ ]         │
│   Local (Ollama)      ● DeepSeek R1 14B — sin red, ilimitado    │
│   GitHub Models       ● DeepSeek R1   ○ DeepSeek V3             │
│   Cerebras            ● GPT-OSS 120B (1M tok/día)               │
│   Groq                ● Llama 3.3 70B ○ Kimi K2                 │
│   Google AI Studio    ● Gemini 2.5 Flash (⚠ datos a Google)     │
│   OpenRouter          ● GPT-OSS 120B :free (50/día)             │
│ Presupuesto hoy:  Cerebras 3/14.400 · Groq 2/1.000 · OR 1/50    │
│                              [ Ejecutar Auditoría AI ]          │
│ Fuente de la última respuesta:  En vivo · DeepSeek R1 (GitHub)  │
└─────────────────────────────────────────────────────────────────┘
```

- El **origen** (`En vivo` / `Respaldo local`) y el **modelo efectivo** se muestran siempre, reutilizando el mecanismo de `metadata` que ya existe.
- Advertencia de privacidad explícita junto a los proveedores que entrenan con los datos.
- La interpretación Montecarlo usa el mismo selector (o `auto`), reutilizando `generate_monte_carlo_interpretation`.

## A.9 Pruebas

| Prueba | Qué verifica |
|---|---|
| `test_catalog_is_valid` | Esquema, IDs únicos, todo `provider` referenciado existe, toda cadena apunta a modelos existentes y termina en `local` |
| `test_available_models_skips_missing_keys` | Sin claves en el entorno, `available_models()` sólo devuelve locales; no lanza excepción |
| `test_openai_adapter_builds_payload` | URL, cabeceras `Authorization` y `messages` correctos para un proveedor OpenAI-compatible |
| `test_gemini_adapter_builds_payload` | Traducción a `contents`/`generationConfig` y URL con `:generateContent` |
| `test_json_mode_fallback` | Con `json_mode: false` se usa prompt reforzado + parser tolerante y se obtiene dict válido |
| `test_chain_advances_on_provider_error` | Un 429 avanza al siguiente modelo y **no** propaga la excepción |
| `test_chain_ends_in_local_fallback` | Con todos los proveedores caídos, la respuesta sale con `source="fallback_local"` y `warning` |
| `test_quota_budget_respects_rpd` | Agotado el RPD, el proveedor se omite sin llamada de red |
| `test_retry_after_is_honored` | Cabecera `Retry-After` pospone el proveedor |
| `test_credentials_never_leak` | Extiende la regresión existente a los 6 proveedores nuevos |
| `test_legacy_model_ids_migrate` | Los IDs antiguos se traducen al nuevo `model_id` |

## A.10 Riesgos del Hilo A

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Los límites gratuitos cambian sin aviso | Medio | Catálogo versionado + `refresh_ai_catalog.py` + tolerancia a 404/429 |
| Proveedor entrena con los datos del plan | **Alto** (confidencialidad) | Campo `trains_on_data` + advertencia visible + modo "Sólo local (Ollama)" |
| Confusión de cifras entre modelos | Medio | Mostrar siempre modelo y familia que emitió el dictamen |
| `requests` no declarado rompe instalaciones limpias | Bajo | Declararlo en `requirements.txt` |
| Coste inadvertido | Bajo | Ningún proveedor del catálogo exige tarjeta; se excluye Cohere (no comercial) |

## A.11 Criterios de aceptación — Hilo A

1. El selector muestra **≥ 20 modelos de ≥ 6 proveedores gratuitos**, incluidos **3 modelos DeepSeek**.
2. Añadir un modelo nuevo **no requiere editar ningún `.py`** (demostrable en la revisión).
3. Con **cero claves configuradas**, la app arranca, la auditoría funciona y devuelve respaldo local con aviso.
4. Con la clave de un solo proveedor, la auditoría responde **`En vivo`** e indica proveedor y modelo.
5. `python -m unittest test_ai_providers.py` en verde, y `test_finance.py` + `test_regressions.py` **sin regresiones**.
6. Ninguna clave ni cabecera de autorización aparece en logs, PDFs ni mensajes de error.

---

# HILO B — Proyección de EEFF en formato Supercias NIIF

## B.1 Evidencia del formato objetivo

Ambos formularios aportados son del **mismo expediente**: `SCV.NIIF.6196.2025.1`, ejercicio **2025**, razón social **LA POSTA S.A.**, RUC **0190102459001**, contador **Pesantez Pesantez Nelly Johanna** (cédula 0105143952001), representante legal **Diaz Heredia Pedro Esteban** (cédula 0101499770), junta de aprobación **17/04/2025**.

**Encabezado del formulario (bloque fijo a reproducir):**

| Campo | Ejemplo |
|---|---|
| RAZÓN SOCIAL | LA POSTA S.A. |
| DIRECCIÓN | VIA CUENCA CUMBE LA CONFIANZA Y S/N No. S/N BARRIO: |
| EXPEDIENTE | 6196 |
| RUC | 0190102459001 |
| AÑO | 2025 |
| FORMULARIO | SCV.NIIF.6196.2025.1 |
| FECHA DE LA JUNTA QUE APROBÓ LOS ESTADOS FINANCIEROS | Apr 17, 20… (DD/MM/AAAA) |
| Título | ESTADO DE SITUACIÓN FINANCIERA · ESTADO DE RESULTADO INTEGRAL |
| Columnas de tabla | `CUENTA` · `CÓDIGO` · `VALOR (En USD$)` |

**Catálogo extraído y ya convertido a JSON (Fase B0 hecha):**

| Formulario | Filas | Duplicados | JSON generado |
|---|---|---|---|
| Estado de Situación Financiera | **376 cuentas** | 0 | `supercias_catalogo_esf.json` |
| Estado de Resultado Integral | **246 cuentas** | 0 | `supercias_catalogo_eri.json` |

Cada entrada conserva: `code`, `label`, `level`, `parent`, `sample_2025` y **el orden físico del formulario**.

**Estructura macro verificada**

- **ESF:** `1 ACTIVO` → `101` corriente (`10101`..`10108`) · `102` no corriente (`10201`..`10210`); `2 PASIVO` → `201` corriente (`20101`..`20114`) · `202` no corriente (`20201`..`20210`); `3 PATRIMONIO NETO` → `30` atribuible a la controladora (`301`..`307`) · `31` participación controladora.
- **ERI:** `401` ingresos · `402` **ganancia bruta** · `403` otros ingresos · `501` costo de ventas y producción · `502` gastos (`50201` venta, `50202` administrativos, `50203` financieros, `50204` otros) · `600`-`607` resultado de operaciones continuadas · `700`-`707` discontinuadas y **resultado neto** · `800`-`80102` otro resultado integral y **resultado integral total**.
- ⚠️ **El orden físico del ERI coloca `402` y `403` antes de `501` y `502`.** La exportación debe respetar ese orden para que la transcripción al portal no se desalinee.

## B.2 Diseño del entregable

**Producto nuevo:** *Proyección de Estados Financieros NIIF — Supercias*, con dos salidas:

1. **`EEFF_Proyectados_NIIF_<empresa>.pdf`** (formato SCVS, A4 vertical)
   - Bloque de encabezado idéntico al formulario (Razón Social, RUC, Año, Expediente/Formulario si se informan, Dirección, fecha de junta opcional).
   - **Estado de Situación Financiera proyectado**: todas las cuentas del catálogo en su orden, con **columnas por año** (Año 1..N) y columna de totales.
   - **Estado de Resultado Integral proyectado**: ídem.
   - Variante fiel "un ejercicio por página" para transcripción literal.
   - **Marca de agua diagonal `PROYECCIÓN`** y leyenda al pie.
2. **`EEFF_NIIF_<empresa>.xlsx`**
   - Hoja `ESF`, hoja `ERI`, hoja `Carga SCVS` (`código;valor` por año, sin filas ni columnas extra) y hoja `Cuadre` con las validaciones de B.5.

**Regla de contenido obligatoria:** sólo se emiten las cuentas del catálogo oficial, **en su orden**, con la etiqueta textual del formulario. Cero filas inventadas, cero reordenamientos: el objetivo es transcribir, no reinterpretar.

**Restricción legal (importante):** el PDF **no** reproducirá la *Declaración de Responsabilidad* jurada del formulario real (perjurio, arts. 20/445/460 de la Ley de Compañías). Ese texto corresponde a una presentación efectiva ante la SCVS. En su lugar: nota metodológica, base normativa (NIIF vigentes), supuestos y, opcionalmente, firma del elaborador **sin** carácter de declaración juramentada.

## B.3 Brechas del motor actual que deben cerrarse antes del mapeo

El motor `finance.py` ya produce P&L, caja, balance, IVA, nómina y amortización, pero **no** tiene granularidad NIIF. Brechas identificadas:

| # | Brecha | Impacto en el ESF/ERI | Cambio propuesto |
|---|---|---|---|
| 1 | **No calcula el 15 % de participación a trabajadores** | `601` y el pasivo `2010705` quedan en cero → **resultado y patrimonio incorrectos** | Nuevo `BusinessInputs.worker_profit_sharing_rate = 0.15` (Ecuador) y cálculo en el P&L antes del impuesto |
| 2 | **No calcula reserva legal** | `30401` no se alimenta; el patrimonio queda subvaluado | `legal_reserve_rate = 0.10`, tope `20 %` del capital; traslado a `30601` al año siguiente |
| 3 | **No distingue naturaleza del ingreso** | No se puede separar `40101` venta de bienes de `40102` prestación de servicios | `ProductLine.revenue_nature: "bien" | "servicio"` |
| 4 | **No clasifica roles por centro de costo** | Todo iría a un único rubro; no hay `50102`/`50103`/`50201`/`50202` | `TeamRole.cost_center: "produccion_directa" | "produccion_indirecta" | "ventas" | "administracion"` |
| 5 | **Gastos sin rubro NIIF** | No se separa `50201` de `50202` ni `50104` | `ExpenseItem.niif_code` con heurística por nombre y edición manual en la tabla |
| 6 | **Inversiones sin clase NIIF** | `1020101` terrenos, `1020106` maquinaria, `1020109` vehículos, `1020403` licencias… no se distinguen | `InvestmentItem.asset_class` + `niif_code` (con precarga para las 20 inversiones de fábrica) |
| 7 | **Sólo depreciación anual agregada** | Faltan `1020112` y `1020405` (depreciación/amortización **acumulada**) | Acumular por clase y separar intangible |
| 8 | **Sin desglose de inventario por tipo** | `50101` requiere inicial/compras/final por clase | Derivar de `inventory_days` y del detalle de compras |
| 9 | **Saldo de caja y porción corriente de deuda no explícitos por año** | `1010103` y `2010401`/`202020101` | Exponer `cash_closing`, `debt_current_portion`, `debt_noncurrent` en `calculate_scenario` |
| 10 | **Sin saldo inicial (año 0) de balance** | El ESF del Año 1 necesita apertura coherente | Cuadro de apertura a partir de aporte de capital + CAPEX año 1 |

> Las brechas 1 y 2 son **bloqueantes de corrección financiera**, no sólo de formato: sin ellas el plan sobreestima utilidad y patrimonio frente a la normativa ecuatoriana.

## B.4 Mapeo motor → cuentas SCVS

### B.4.1 Estado de Situación Financiera

| Código SCVS | Cuenta | Origen en el motor |
|---|---|---|
| `1010103` | Instituciones financieras privadas | `cash_closing[año]` (saldo final de tesorería) |
| `10102050201` | Cuentas y documentos a cobrar a clientes | `ventas × collection_days/365` |
| `1010301` / `1010305` | Inventario materia prima / producto terminado | `costo de ventas × inventory_days/365` según clase |
| `1010403` | Anticipos a proveedores | Campo nuevo opcional (hoy 0) |
| `1010501` | Crédito tributario IVA | `annual_vat["Crédito tributario al cierre"]` |
| `1010503` | Anticipo de impuesto a la renta | Campo nuevo opcional |
| `10108` | Otros activos corrientes | Residual de cuadre corriente |
| `1020101` | Terrenos | `InvestmentItem` con `asset_class="terreno"` |
| `1020102` `1020104` `1020105` `1020106` `1020108` `1020109` `1020110` `1020111` | Edificios, instalaciones, muebles, maquinaria, cómputo, vehículos, otros, repuestos | `InvestmentItem.niif_code` (precarga de las 20 inversiones de fábrica) |
| `1020112` | (−) Depreciación acumulada PP&E | Suma acumulada de la depreciación anual por clase |
| `1020403` | Concesiones y licencias | Licencia ambiental MAATE y permisos |
| `1020405` | (−) Amortización acumulada de intangibles | Amortización acumulada de intangibles |
| `10205` | Activos por impuestos diferidos | Campo nuevo opcional (0 por defecto) |
| `10208` | Otros activos no corrientes | Residual |
| `201030102` | Proveedores (corriente) | `costo de ventas × payable_days/365` |
| `2010401` | Obligaciones con instituciones financieras (corriente) | `debt_current_portion[año]` = capital de las 12 cuotas del año |
| `2010701` | Con la administración tributaria | IVA por pagar al cierre |
| `2010702` | Impuesto a la renta por pagar del ejercicio | Impuesto causado − pagado |
| `2010703` | Con el IESS | `annual_payroll["IESS por pagar al cierre"]` |
| `2010704` | Por beneficios de ley a empleados | Décimos, vacaciones y fondo de reserva por pagar |
| `2010705` | Participación trabajadores por pagar | **Nuevo** cálculo 15 % (brecha 1) |
| `202020101` | Préstamos (no corriente) | Saldo de deuda al cierre − porción corriente |
| `2020902` | Pasivos por impuestos diferidos | Campo nuevo opcional |
| `30101` | Capital suscrito o asignado | `equity_contribution` (aporte del promotor, incluido el aporte en especie) |
| `30401` | Reserva legal | **Nuevo**: 10 % de la utilidad, tope 20 % del capital (brecha 2) |
| `30601` / `30602` | Ganancias / (−) Pérdidas acumuladas | Resultados de ejercicios anteriores |
| `30701` / `30702` | Ganancia / (−) Pérdida neta del periodo | `annual_pnl["Beneficio después de impuestos"]` |

### B.4.2 Estado de Resultado Integral

| Código SCVS | Cuenta | Origen en el motor |
|---|---|---|
| `40101` / `40102` | Venta de bienes / Prestación de servicios | `annual_sales` por `revenue_nature` (brecha 3) |
| `40112`-`40115` | (−) Descuentos, devoluciones, bonificaciones, rebajas | Supuestos nuevos opcionales (hoy 0) |
| `402` | **Ganancia bruta** | `401` − `501` |
| `403` | Otros ingresos | Campo nuevo opcional |
| `50101` (+ `5010101`…`5010112`) | Materiales utilizados o productos vendidos | Costo variable directo, con apertura inicial/compras/final |
| `50102`/`5010201` | (+) Mano de obra directa | `annual_payroll` con `cost_center="produccion_directa"` (brecha 4) |
| `50103`/`5010301` | (+) Mano de obra indirecta | `cost_center="produccion_indirecta"` |
| `50104`/`5010401` | (+) Otros costos indirectos · Depreciación PP&E productiva | Depreciación de activos de producción (brecha 6/7) |
| `5020101`, `5020102`, `5020111`, `5020112`, `5020115`, `5020117`, `5020120/502012001`, `5020121/502012101` | Gastos de venta (sueldos, IESS, publicidad, combustible, transporte, viajes, depreciación, amortización) | Gastos con `niif_code` de la familia `50201` (brecha 5) |
| `5020201`, `5020202`, `5020203`, `5020208`, `5020218`, `5020220`, `5020221/502022101`, `5020222/502022201`, `5020228`, `5020229` | Gastos administrativos | Ídem familia `50202`; `5020202` incluye fondo de reserva |
| `502030101` | Intereses por préstamos | `annual_pnl["Resultados financieros"]` |
| `5020302` | Comisiones | Campo nuevo opcional |
| `5020307` | Diferencia en cambio | Campo nuevo opcional |
| `600` | Ganancia (pérdida) antes de 15 % a trabajadores e IR | Suma de resultados antes de participación |
| `601` | **15 % participación trabajadores** | **Nuevo** (brecha 1) |
| `602` | Ganancia (pérdida) antes de impuestos | `600` − `601` |
| `603` | Impuesto a la renta causado | `annual_pnl["Impuestos"]` |
| `604`-`607` | Operaciones continuadas y diferido | Derivados |
| `707` | **Ganancia (pérdida) neta del periodo** | `607` + `706` |
| `800`-`80009` | Otro resultado integral | 0 en proyección (sin revaluaciones ni conversión) |
| `801` / `80101` | **Resultado integral total del año** | `707` + `800` |

## B.5 Reglas de cuadre y validaciones (bloqueantes)

| # | Validación | Acción si falla |
|---|---|---|
| V1 | `101 + 102 = 1 ACTIVO` | Bloquea exportación; señala cuentas imputadas |
| V2 | `201 + 202 = 2 PASIVO` | Idem |
| V3 | `1 = 2 + 3` (cuadre patrimonial) | Idem — es el requisito central del formulario |
| V4 | `30701/30702` = `707` del ERI del mismo año | Aviso + ajuste sugerido |
| V5 | `402 = 401 − 501` | Bloquea |
| V6 | `602 = 600 − 601` y `707 = 602 − 603 ± 604/605/606` | Bloquea |
| V7 | `801 = 707 + 800` | Aviso (el formulario real de ejemplo lo incumple: `707=9.798,73` con `801=0,00`) |
| V8 | Toda cuenta emitida existe en el catálogo JSON oficial | Bloquea |
| V9 | Importes redondeados a 2 decimales; diferencias de ±0,01 absorbidas en "Otros" | Automático, con traza |

## B.6 Archivos nuevos y modificados (Hilo B)

| Archivo | Acción | Contenido |
|---|---|---|
| `assets/niif/supercias_catalogo_esf.json` | **Nuevo (ya generado)** | 376 cuentas con código, etiqueta, nivel, padre, orden |
| `assets/niif/supercias_catalogo_eri.json` | **Nuevo (ya generado)** | 246 cuentas, ídem |
| `assets/niif/README.md` | **Nuevo** | Origen del catálogo, formulario `SCV.NIIF.6196.2025.1`, fecha de extracción, procedimiento de actualización |
| `niif_mapping.py` | **Nuevo** (~450 líneas) | `build_esf(inputs, result, year)`, `build_eri(inputs, result, year)`, `build_all_years()`, `validate_cuadre()`, tablas `NIIF_MAP_*` |
| `finance.py` | Modificar | Brechas 1-10: participación 15 %, reserva legal, `revenue_nature`, `cost_center`, `niif_code`, `asset_class`, depreciación acumulada por clase, `cash_closing`, porciones de deuda, apertura año 0 |
| `exporters.py` | Modificar | `create_niif_projection_pdf()` y `create_niif_projection_excel()` reutilizando `BusinessPlanPDF` (logo enmarcado y pie institucional ya existentes) |
| `GJVbp.py` | Modificar | Nueva subsección de descarga en la pestaña 7 + tabla en pantalla del ESF/ERI proyectado + panel **Cuadre NIIF**; campos nuevos en las tablas de la pestaña 1 |
| `test_niif_mapping.py` | **Nuevo** (~220 líneas) | Ver B.8 |
| `assets/MANUAL_OPERATIVO_USUARIO.md` | Modificar | Sección nueva: "Proyección de EEFF en formato Supercias NIIF" + advertencia de uso |

## B.7 UI y ubicación del entregable

- **Pestaña 1 (Modelo estructurado):** tres columnas nuevas — `Naturaleza del ingreso` (líneas de negocio), `Centro de costo` (equipo) y `Rubro NIIF` (gastos e inversiones), precargadas con los valores de fábrica para que el caso GJVrecycle produzca un ESF completo sin trabajo adicional.
- **Pestaña 7 (Estados y exportación):** dos tablas nuevas — *ESF proyectado (NIIF Supercias)* y *ERI proyectado (NIIF Supercias)* — con selector de año, más el panel **Cuadre NIIF** (V1-V9) con semáforo y detalle del descuadre.
- **Descargas:** se suman a las 5 actuales, quedando **7 entregables PDF + 2 Excel**:
  - `EEFF_NIIF_Proyectados_<empresa>.pdf`
  - `EEFF_NIIF_<empresa>.xlsx`

## B.8 Pruebas (golden tests)

| Prueba | Qué verifica |
|---|---|
| `test_catalog_matches_official_form` | La lista de códigos+etiquetas+orden generada coincide exactamente con el catálogo JSON (376 ESF / 246 ERI) |
| `test_esf_balances` | `1 = 2 + 3` en **todos** los años y escenarios |
| `test_no_unknown_accounts` | Ninguna cuenta emitida fuera del catálogo |
| `test_eri_totals_chain` | V5, V6, V7 sobre el caso de fábrica |
| `test_participation_15_percent` | La base y el monto del 15 % son correctos y afectan `2010705` y la caja |
| `test_legal_reserve_cap` | La reserva legal se detiene al 20 % del capital |
| `test_pp_and_accumulated_depreciation` | Activo bruto − acumulada = neto, por clase |
| `test_debt_split` | `2010401 + 202020101` = saldo de deuda del año |
| `test_pdf_and_excel_are_generated` | Ambos entregables se generan sin error y contienen los totales |
| `test_multiyear_continuity` | El cierre del año N es la apertura del año N+1 |

## B.9 Riesgos del Hilo B

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Confundir una **proyección** con una declaración presentada | **Alto (legal/reputacional)** | Marca de agua `PROYECCIÓN`, leyenda, y **exclusión deliberada** de la declaración jurada |
| El catálogo SCVS cambia por resolución | Medio | Catálogo en JSON versionado con `form` y `updated_at`; actualización por re-extracción documentada |
| Nuevos campos en las tablas rompen borradores JSON antiguos | Medio | Mantener `DRAFT_VERSION = 1` con valores por defecto y migración tolerante al cargar |
| Descuadre por redondeo | Bajo | V9 con absorción en "Otros" y traza |
| Sobreinterpretación del resultado por parte del usuario | Medio | Nota metodológica: es un modelo, no un estado financiero auditado |

## B.10 Criterios de aceptación — Hilo B

1. El caso de fábrica (GJVrecycle) produce ESF y ERI **cuadrados en los 5-7 años** proyectados.
2. Los códigos y etiquetas emitidos coinciden **al 100 %** con el formulario `SCV.NIIF.6196.2025.1` y en el mismo orden.
3. Se generan PDF y Excel sin error, con branding institucional existente.
4. `test_niif_mapping.py` en verde y suite previa sin regresiones.
5. El PDF lleva marca de agua `PROYECCIÓN` y **no** incluye declaración juramentada.
6. El manual operativo explica que el documento es una proyección y cómo transcribirla.

---

# 3. Plan por fases

## 3.1 Hilo A — IA ($0, actualizable)

| Fase | Entregable | Archivos | Días |
|---|---|---|---|
| **A0** | Catálogo de proveedores/modelos verificado y escrito | `ai_catalog.json` | 0,5 |
| **A1** | Registro + adaptadores (`openai`, `gemini`, `ollama`) + presupuesto de cuota | `ai_providers.py` | 1,5 |
| **A2** | Cadenas de respaldo, refactor de `ai_auditor.py`, voces nuevas del respaldo local | `ai_auditor.py` | 1,0 |
| **A3** | Selector dinámico, badges, panel de presupuesto, modo "Sólo local" | `GJVbp.py` | 1,0 |
| **A4** | Pruebas, `.env.example`, documentación | `test_ai_providers.py`, docs | 0,5 |
| | | **Total** | **4,5** |

## 3.2 Hilo B — EEFF NIIF Supercias

| Fase | Entregable | Archivos | Días |
|---|---|---|---|
| **B0** | Catálogo oficial extraído y validado | `assets/niif/*.json` ✅ **hecho** | 0,25 |
| **B1** | Brechas del motor (15 % trabajadores, reserva legal, clasificaciones, acumulados, apertura) | `finance.py` | 2,0 |
| **B2** | Motor de mapeo NIIF + validaciones de cuadre | `niif_mapping.py` | 2,0 |
| **B3** | Exportadores PDF (formato SCVS) y Excel (`ESF`, `ERI`, `Carga SCVS`, `Cuadre`) | `exporters.py` | 2,5 |
| **B4** | UI (pestaña 1 y 7), pruebas golden, manual | `GJVbp.py`, `test_niif_mapping.py`, docs | 1,5 |
| | | **Total** | **8,25** |

## 3.3 Secuencia recomendada

```
Semana 1   A0 A1 A2          │  B0 B1
Semana 2   A3 A4 (cierre A)  │  B2 B3
Semana 3   —                 │  B4  → cierre B + respaldo v070 + CHANGELOG
```

Los dos hilos **no comparten archivos salvo `GJVbp.py`** (A toca el modal de auditoría; B toca las pestañas 1 y 7) y `assets/MANUAL_OPERATIVO_USUARIO.md`. Pueden ejecutarse en paralelo con una única regla: **A cierra su edición de `GJVbp.py` antes de que B empiece la suya**, o se integra por ramas separadas.

---

# 4. Definition of Done (transversal)

1. `python -m unittest test_finance.py test_ai_providers.py test_niif_mapping.py test_regressions.py` en verde.
2. Sin claves de API configuradas, la app arranca y **todas** las funciones operan en modo local.
3. Documentación actualizada: `README.md`, `MANUAL_OPERATIVO_USUARIO.md`, `00 CHANGELOG GJVcorp_BusinessPLAN.md`, `assets/niif/README.md`.
4. Respaldo versionado `v070 GJVcorp_BusinessPLAN.zip` generado con el batch existente.
5. `requirements.txt` declara **todas** las dependencias reales (incluido `requests`).
6. Revisión de secretos: ninguna clave en código, logs, PDFs ni borradores JSON.
7. Corrección de los dos hallazgos de la auditoría previa que tocan a este trabajo: **subtítulos literales del deck** (págs. 13, 14, 16, 17 y 18 de `exporters.py`) y **funciones duplicadas** de `GJVbp.py` (líneas 1019/1177 y 1056/1312).

---

# 5. Anexo — Artefactos producidos en esta sesión

| Artefacto | Ruta | Contenido |
|---|---|---|
| Texto extraído ESF (plano) | `C:\dsh\supercias_extract\…Balance….plain.txt` | 463 líneas, estructura + declaración |
| Texto extraído ESF (layout) | `C:\dsh\supercias_extract\…Balance….layout.txt` | Columnas CUENTA/CÓDIGO/VALOR preservadas |
| Texto extraído ERI (plano/layout) | `C:\dsh\supercias_extract\…Resultado….plain.txt` / `.layout.txt` | 327 líneas |
| **Catálogo ESF JSON** | `C:\dsh\supercias_extract\supercias_catalogo_esf.json` | **376 cuentas**, 0 duplicados |
| **Catálogo ERI JSON** | `C:\dsh\supercias_extract\supercias_catalogo_eri.json` | **246 cuentas**, 0 duplicados |
| Script de extracción | `C:\dsh\extract_supercias_text.py` | pypdf, modos plano y layout |
| Script de catálogo | `C:\dsh\build_supercias_catalog.py` | Reparación de mojibake, parseo y árbol por prefijo |

**Fuentes consultadas para el catálogo de IA (13/09/2026):** [OpenRouter — Free LLM APIs Compared (2026)](https://openrouter.ai/blog/tutorials/free-llm-apis-compared/) · [cheahjs/free-llm-api-resources — OpenRouter](https://mintlify.wiki/cheahjs/free-llm-api-resources/providers/free/openrouter) · [GitHub Models](https://mintlify.wiki/cheahjs/free-llm-api-resources/providers/free/github-models) · [Google AI Studio](https://mintlify.wiki/cheahjs/free-llm-api-resources/providers/free/google-ai-studio) · [Groq](https://mintlify.wiki/cheahjs/free-llm-api-resources/providers/free/groq) · [Cerebras](https://mintlify.wiki/cheahjs/free-llm-api-resources/providers/free/cerebras) · [Is DeepSeek Free? (2026)](https://apidog.com/blog/is-deepseek-free/).

> Los límites de las capas gratuitas cambian con frecuencia. El diseño de catálogo versionado (`ai_catalog.json` + `refresh_ai_catalog.py`) existe precisamente para absorber ese cambio sin tocar código.
