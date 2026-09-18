"""Gestión de cuotas de los proveedores de IA: persistente, compartida y por usuario.

El presupuesto vive en SQLite, no en memoria, por tres razones:

1. **Persistencia**: un reinicio del servidor no devuelve cuota que el proveedor ya contabilizó.
2. **Concurrencia**: varias sesiones de Streamlit (cientos de usuarios) comparten un único contador;
   la reserva se hace dentro de una transacción `BEGIN IMMEDIATE` para que dos usuarios simultáneos no
   consuman la misma última solicitud.
3. **Trazabilidad**: se puede auditar cuánto consumió cada usuario y cuánto queda por proveedor.

El sistema nunca bloquea al usuario: si la cuota se agota, la aplicación responde con su análisis
determinista, que no consume cuota alguna.
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List


def _default_db_path() -> Path:
    """Ruta escribible para el contador: la del proyecto o, si no se puede, la temporal."""
    configurada = os.environ.get("AI_CUOTA_DB", "").strip()
    if configurada:
        return Path(configurada)
    candidata = Path(__file__).resolve().parent / "ai_quota.sqlite3"
    try:
        candidata.parent.mkdir(parents=True, exist_ok=True)
        with candidata.open("a", encoding="utf-8"):
            pass
        return candidata
    except OSError:
        return Path(tempfile.gettempdir()) / "gjvcorp_ai_quota.sqlite3"


QUOTA_DB_PATH = _default_db_path()
WINDOW_MINUTE = 60.0
WINDOW_DAY = 86400.0
# Tope diario por usuario. Desactivado (0) por defecto: solo tiene sentido con usuarios autenticados,
# porque una sesión anónima puede reiniciarse. Se activa con AI_LIMITE_USUARIO_DIA.
DEFAULT_USER_DAILY_CAP = int(os.environ.get("AI_LIMITE_USUARIO_DIA", "0") or 0)
# Antigüedad de los registros que se conservan para auditoría.
RETENTION_SECONDS = 7 * WINDOW_DAY


@dataclass(frozen=True)
class QuotaDecision:
    allowed: bool
    reason: str = ""
    retry_in: float = 0.0


class QuotaStore:
    """Contador persistente de consumo por proveedor y por usuario."""

    def __init__(self, path: Path | str = QUOTA_DB_PATH) -> None:
        self.path = str(path)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conexion = sqlite3.connect(self.path, timeout=10.0)
        conexion.execute("PRAGMA journal_mode=WAL")
        return conexion

    def _ensure_schema(self) -> None:
        with self._connect() as conexion:
            conexion.execute(
                "CREATE TABLE IF NOT EXISTS consumo ("
                " proveedor TEXT NOT NULL, usuario TEXT NOT NULL DEFAULT '',"
                " momento REAL NOT NULL, exito INTEGER NOT NULL DEFAULT 1)"
            )
            conexion.execute(
                "CREATE INDEX IF NOT EXISTS idx_consumo ON consumo (proveedor, momento)"
            )
            conexion.execute(
                "CREATE TABLE IF NOT EXISTS bloqueo (proveedor TEXT PRIMARY KEY, hasta REAL NOT NULL)"
            )

    # ------------------------------------------------------------------ consultas
    def contar(self, proveedor: str, ventana: float, usuario: str | None = None) -> int:
        desde = time.time() - ventana
        consulta = "SELECT COUNT(*) FROM consumo WHERE proveedor = ? AND momento > ?"
        parametros: List[Any] = [proveedor, desde]
        if usuario is not None:
            consulta += " AND usuario = ?"
            parametros.append(usuario)
        with self._connect() as conexion:
            return int(conexion.execute(consulta, parametros).fetchone()[0])

    def bloqueado_hasta(self, proveedor: str) -> float:
        with self._connect() as conexion:
            fila = conexion.execute(
                "SELECT hasta FROM bloqueo WHERE proveedor = ?", (proveedor,)
            ).fetchone()
        return float(fila[0]) if fila else 0.0

    def resumen_consumo(
        self, ventana_minuto: float = WINDOW_MINUTE, ventana_dia: float = WINDOW_DAY
    ) -> Dict[str, Dict[str, int]]:
        """Consumo por clave en una sola consulta (minuto y día)."""
        ahora = time.time()
        with self._connect() as conexion:
            filas = conexion.execute(
                "SELECT proveedor,"
                " SUM(CASE WHEN momento > ? THEN 1 ELSE 0 END),"
                " SUM(CASE WHEN momento > ? THEN 1 ELSE 0 END)"
                " FROM consumo GROUP BY proveedor",
                (ahora - ventana_dia, ahora - ventana_minuto),
            ).fetchall()
        return {
            str(proveedor): {"dia": int(dia or 0), "minuto": int(minuto or 0)}
            for proveedor, dia, minuto in filas
        }

    def bloqueos_vigentes(self) -> Dict[str, float]:
        """Bloqueos activos en una sola consulta."""
        with self._connect() as conexion:
            filas = conexion.execute(
                "SELECT proveedor, hasta FROM bloqueo WHERE hasta > ?", (time.time(),)
            ).fetchall()
        return {str(proveedor): float(hasta) for proveedor, hasta in filas}

    def total_por_proveedor(self, ventana: float = WINDOW_DAY) -> Dict[str, int]:
        desde = time.time() - ventana
        with self._connect() as conexion:
            filas = conexion.execute(
                "SELECT proveedor, COUNT(*) FROM consumo WHERE momento > ? GROUP BY proveedor",
                (desde,),
            ).fetchall()
        return {str(proveedor): int(total) for proveedor, total in filas}

    def contar_usuario(self, usuario: str, ventana: float = WINDOW_DAY) -> int:
        if not usuario:
            return 0
        desde = time.time() - ventana
        with self._connect() as conexion:
            return int(
                conexion.execute(
                    "SELECT COUNT(*) FROM consumo WHERE usuario = ? AND momento > ?",
                    (usuario, desde),
                ).fetchone()[0]
            )

    def total_por_usuario(self, ventana: float = WINDOW_DAY) -> Dict[str, int]:
        desde = time.time() - ventana
        with self._connect() as conexion:
            filas = conexion.execute(
                "SELECT usuario, COUNT(*) FROM consumo WHERE momento > ? GROUP BY usuario",
                (desde,),
            ).fetchall()
        return {str(usuario or "anónimo"): int(total) for usuario, total in filas}

    # ------------------------------------------------------------------ escrituras
    def reservar(self, proveedor: str, usuario: str) -> None:
        """Registra el consumo de forma atómica (la reserva cuenta aunque falle la llamada)."""
        with self._connect() as conexion:
            conexion.execute("BEGIN IMMEDIATE")
            conexion.execute(
                "INSERT INTO consumo (proveedor, usuario, momento, exito) VALUES (?, ?, ?, ?)",
                (proveedor, usuario, time.time(), 1),
            )

    def marcar_fallo(self, proveedor: str, usuario: str) -> None:
        with self._connect() as conexion:
            conexion.execute(
                "UPDATE consumo SET exito = 0 WHERE rowid = ("
                " SELECT rowid FROM consumo WHERE proveedor = ? AND usuario = ?"
                " ORDER BY momento DESC LIMIT 1)",
                (proveedor, usuario),
            )

    def bloquear(self, proveedor: str, segundos: float) -> None:
        hasta = time.time() + max(segundos, 1.0)
        with self._connect() as conexion:
            conexion.execute(
                "INSERT INTO bloqueo (proveedor, hasta) VALUES (?, ?)"
                " ON CONFLICT(proveedor) DO UPDATE SET hasta = MAX(hasta, excluded.hasta)",
                (proveedor, hasta),
            )

    def limpiar(self, antiguedad: float = RETENTION_SECONDS) -> int:
        with self._connect() as conexion:
            cursor = conexion.execute(
                "DELETE FROM consumo WHERE momento < ?", (time.time() - antiguedad,)
            )
            conexion.execute("DELETE FROM bloqueo WHERE hasta < ?", (time.time(),))
        return int(cursor.rowcount or 0)

    def reiniciar(self) -> None:
        with self._connect() as conexion:
            conexion.execute("DELETE FROM consumo")
            conexion.execute("DELETE FROM bloqueo")


class QuotaBudget:
    """Decide si una llamada cabe en la cuota del proveedor y del usuario.

    Sin `store` funciona en memoria, que es lo que usan las pruebas y los usos efímeros.
    """

    def __init__(
        self,
        store: QuotaStore | None = None,
        user_daily_cap: int | None = None,
    ) -> None:
        self._store = store
        self._hits: Dict[str, List[float]] = {}
        self._blocked_until: Dict[str, float] = {}
        self.user_daily_cap = DEFAULT_USER_DAILY_CAP if user_daily_cap is None else user_daily_cap

    # ------------------------------------------------------------------ consultas
    def _prune(self, provider_id: str, now: float) -> List[float]:
        marcas = [ts for ts in self._hits.get(provider_id, []) if now - ts < WINDOW_DAY]
        self._hits[provider_id] = marcas
        return marcas

    @staticmethod
    def clave_id(provider_id: str, clave: int = 0) -> str:
        """Identificador contable: la primera clave usa el nombre simple del proveedor."""
        return provider_id if clave <= 0 else f"{provider_id}#{clave}"

    def allows(
        self,
        provider: Any,
        now: float | None = None,
        usuario: str = "",
        clave: int = 0,
    ) -> tuple[bool, str]:
        now = now if now is not None else time.time()
        contable = self.clave_id(provider.id, clave)
        bloqueo = (
            self._store.bloqueado_hasta(contable)
            if self._store
            else self._blocked_until.get(contable, 0.0)
        )
        if bloqueo > now:
            return False, f"{provider.label} en espera por límite del proveedor ({int(bloqueo - now)} s)."

        if self._store:
            usadas_minuto = self._store.contar(contable, WINDOW_MINUTE)
            usadas_dia = self._store.contar(contable, WINDOW_DAY)
            usadas_usuario = (
                self._store.contar(contable, WINDOW_DAY, usuario) if usuario else 0
            )
        else:
            marcas = self._prune(contable, now)
            usadas_minuto = len([ts for ts in marcas if now - ts < WINDOW_MINUTE])
            usadas_dia = len(marcas)
            usadas_usuario = len([ts for ts in marcas if usuario and now - ts < WINDOW_DAY])

        if self.user_daily_cap and usuario and usadas_usuario >= self.user_daily_cap:
            return False, (
                f"Alcanzó su tope personal de {self.user_daily_cap} consultas de IA por día."
            )
        sufijo = f" (clave {clave + 1})" if clave > 0 else ""
        if provider.rpd and usadas_dia >= provider.rpd:
            return False, f"{provider.label}{sufijo} alcanzó su tope diario ({provider.rpd})."
        if provider.rpm and usadas_minuto >= provider.rpm:
            return False, f"{provider.label}{sufijo} alcanzó su tope por minuto ({provider.rpm})."
        return True, ""

    def espera_restante(self, provider: Any, clave: int = 0) -> float:
        """Segundos que faltan para que el proveedor vuelva a estar disponible (0 si lo está)."""
        contable = self.clave_id(provider.id, clave)
        hasta = (
            self._store.bloqueado_hasta(contable)
            if self._store
            else self._blocked_until.get(contable, 0.0)
        )
        return max(hasta - time.time(), 0.0)

    def consume(
        self,
        provider_id: str,
        now: float | None = None,
        usuario: str = "",
        exito: bool = True,
        clave: int = 0,
    ) -> None:
        contable = self.clave_id(provider_id, clave)
        if self._store:
            self._store.reservar(contable, usuario)
            if not exito:
                self._store.marcar_fallo(contable, usuario)
            return
        self._hits.setdefault(contable, []).append(now if now is not None else time.time())

    def block_for(self, provider_id: str, seconds: float, clave: int = 0) -> None:
        contable = self.clave_id(provider_id, clave)
        if self._store:
            self._store.bloquear(contable, seconds)
            return
        self._blocked_until[contable] = time.time() + max(seconds, 1.0)

    def remaining(self, provider: Any, claves: int = 1) -> int:
        """Solicitudes disponibles hoy sumando todas las cuentas configuradas."""
        if not provider.rpd:
            return -1
        total = 0
        for indice in range(max(claves, 1)):
            contable = self.clave_id(provider.id, indice)
            usadas = (
                self._store.contar(contable, WINDOW_DAY)
                if self._store
                else len(self._prune(contable, time.time()))
            )
            total += max(provider.rpd - usadas, 0)
        return total

    def consumo_por_clave(self) -> Dict[str, Dict[str, int]]:
        """Consumo por clave; vacío si el presupuesto es en memoria."""
        if not self._store:
            return {
                contable: {"dia": len(marcas), "minuto": len(marcas)}
                for contable, marcas in self._hits.items()
            }
        return self._store.resumen_consumo()

    def bloqueos(self) -> Dict[str, float]:
        if not self._store:
            ahora = time.time()
            return {k: v for k, v in self._blocked_until.items() if v > ahora}
        return self._store.bloqueos_vigentes()

    def snapshot_por_proveedor(self) -> Dict[str, int]:
        """Consumo agregado por proveedor, sumando todas sus claves."""
        agregado: Dict[str, int] = {}
        for contable, total in self.snapshot().items():
            base = contable.split("#")[0]
            agregado[base] = agregado.get(base, 0) + total
        return agregado

    def user_usage(self, usuario: str) -> int:
        """Consultas de IA que ese usuario consumió hoy en todos los proveedores."""
        if not usuario or not self._store:
            return 0
        return self._store.contar_usuario(usuario)

    def snapshot(self) -> Dict[str, int]:
        if self._store:
            return self._store.total_por_proveedor()
        return {pid: len(marcas) for pid, marcas in self._hits.items()}

    def reset(self) -> None:
        if self._store:
            self._store.reiniciar()
            return
        self._hits.clear()
        self._blocked_until.clear()
