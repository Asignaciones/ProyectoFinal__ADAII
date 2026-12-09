from dataclasses import dataclass, field
from typing import Optional


# Define el vocabulario del problema con clases simples que solo guardan datos.
# No contiene lógica ni cálculos.

@dataclass
class TipoAyuda:
    nombre: str                 # El nombre
    indivisible: bool = False   # True -> variable entera
    volumen: float = 1.0        # v_k: espacio que ocupa una unidad

@dataclass
class Centro:
    nombre: str                                        # El nombre
    activo: bool = True                                # El estado
    despacho_max: Optional[float] = None               # Limite de despacho
    inventario: dict = field(default_factory=dict)     # Cantidad almacenada
    reserva: dict = field(default_factory=dict)        # Reserva mínima
    incompatibles: list = field(default_factory=list)  # Tipos que no puede enviar

@dataclass
class Zona:
    nombre: str                                     # El nombre
    poblacion: int                                  # Cantida de gente
    prioridad: str                                  # Prioridad
    demanda: dict = field(default_factory=dict)     # Cantidad necesitada
    cobertura_minima: float = 0.0                   # Minima demanda necesitada

@dataclass
class Ruta:
    origen: str                                     # Desde
    destino: str                                    # Hasta
    disponible: bool = True                         # Estado
    costo: float = 0.0                              # Costo de transporte
    capacidad: Optional[float] = None               # Volumen maximo

@dataclass
class Escenario:
    tipos: list
    prioridades: dict
    centros: list
    zonas: list
    rutas: list