import pandas as pd
from dominio.modelos import *

# hace de traductor entre las tablas editables de la interfaz y el Escenario

ESQUEMAS = {  # Define las siete tablas de la interfaz con el nombre y el tipo de dato de cada columna
    "tipos":       {"nombre": "object", "indivisible": "bool", "volumen": "float"},
    "prioridades": {"prioridad": "object", "peso": "float"},
    "centros":     {"nombre": "object", "activo": "bool", "despacho_max": "float"},
    "inventarios": {"centro": "object", "tipo": "object", "cantidad": "float",
                    "reserva": "float", "incompatible": "bool"},
    "zonas":       {"nombre": "object", "poblacion": "float", "prioridad": "object",
                    "cobertura_minima": "float"},
    "demandas":    {"zona": "object", "tipo": "object", "cantidad": "float"},
    "rutas":       {"origen": "object", "destino": "object", "disponible": "bool",
                    "costo": "float", "capacidad": "float"},
}

def tablas_vacias(): # Crea un DataFrame vacío para cada esquema
    return {k: pd.DataFrame({c: pd.Series(dtype=d) for c, d in esq.items()})
            for k, esq in ESQUEMAS.items()}

def _ok(x): # Dice si una celda de texto tiene contenido real
    return pd.notna(x) and str(x).strip() != ""

def _num(x, defecto=None): # Convierte a número o devuelve un valor por defecto
    return defecto if pd.isna(x) else float(x)

def _bool(x, defecto): # Lo mismo pero para casillas de verificación
    return defecto if pd.isna(x) else bool(x)

def tablas_a_escenario(t) -> Escenario:  # Lee las tablas de la interfaz y construye el Escenario

    tipos = [TipoAyuda(r.nombre, _bool(r.indivisible, False), _num(r.volumen, 1.0))
             for r in t["tipos"].itertuples() if _ok(r.nombre)]
    prioridades = {r.prioridad: _num(r.peso, 0.0)
                   for r in t["prioridades"].itertuples() if _ok(r.prioridad)}
    centros, por_nombre = [], {}
    for r in t["centros"].itertuples():
        if _ok(r.nombre):
            c = Centro(r.nombre, _bool(r.activo, True), _num(r.despacho_max))
            centros.append(c)
            por_nombre.setdefault(r.nombre, c)
    for r in t["inventarios"].itertuples():
        c = por_nombre.get(r.centro)
        if c is None or not _ok(r.tipo):
            continue
        c.inventario[r.tipo] = _num(r.cantidad, 0.0)
        if _num(r.reserva, 0.0) != 0:
            c.reserva[r.tipo] = _num(r.reserva, 0.0)
        if _bool(r.incompatible, False):
            c.incompatibles.append(r.tipo)

    zonas, por_zona = [], {}
    for r in t["zonas"].itertuples():
        if _ok(r.nombre):
            z = Zona(r.nombre, int(_num(r.poblacion, 0)), str(r.prioridad) if _ok(r.prioridad) else "",
                     {}, _num(r.cobertura_minima, 0.0))
            zonas.append(z)
            por_zona.setdefault(r.nombre, z)
    for r in t["demandas"].itertuples():
        z = por_zona.get(r.zona)
        if z is not None and _ok(r.tipo):
            z.demanda[r.tipo] = _num(r.cantidad, 0.0)

    rutas = [Ruta(r.origen, r.destino, _bool(r.disponible, True), _num(r.costo, 0.0), _num(r.capacidad))
             for r in t["rutas"].itertuples() if _ok(r.origen) and _ok(r.destino)]
    return Escenario(tipos, prioridades, centros, zonas, rutas)

def tablas_desde_escenario(e: Escenario) -> dict:  # Lo contrario, De Escenario a tablas
    f = {k: [] for k in ESQUEMAS}
    for t in e.tipos:
        f["tipos"].append([t.nombre, t.indivisible, t.volumen])
    for p, w in e.prioridades.items():
        f["prioridades"].append([p, w])
    for c in e.centros:
        f["centros"].append([c.nombre, c.activo, c.despacho_max])
        for k in dict.fromkeys([*c.inventario, *c.reserva, *c.incompatibles]):
            f["inventarios"].append([c.nombre, k, c.inventario.get(k, 0), c.reserva.get(k, 0),
                                     k in c.incompatibles])
    for z in e.zonas:
        f["zonas"].append([z.nombre, z.poblacion, z.prioridad, z.cobertura_minima])
        for k, d in z.demanda.items():
            f["demandas"].append([z.nombre, k, d])
    for r in e.rutas:
        f["rutas"].append([r.origen, r.destino, r.disponible, r.costo, r.capacidad])
    return {k: pd.DataFrame(f[k], columns=list(ESQUEMAS[k])).astype(ESQUEMAS[k]) for k in ESQUEMAS}