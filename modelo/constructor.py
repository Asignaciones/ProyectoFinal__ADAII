from dataclasses import dataclass
from collections import defaultdict
import pulp

# El corazón del proyecto. Toma el Escenario y construye, de forma
# automática, el modelo matemático: variables, función objetivo y restricciones

# 1. Preparacion de datos
@dataclass
class ModeloConstruido:
    prob: pulp.LpProblem
    x: dict
    holgura: dict
    eps: float

def construir_modelo(e) -> ModeloConstruido: 
    tipo = {t.nombre: t for t in e.tipos}
    centro = {c.nombre: c for c in e.centros if c.activo}
    zona = {z.nombre: z for z in e.zonas}
    INF = float("inf")

    # Prioridad ponderada
    g = {}
    for z in e.zonas:
        w = e.prioridades[z.prioridad]
        for k, d in z.demanda.items():
            if d > 0:
                g[z.nombre, k] = w / d
    if not g:
        raise ValueError("No hay demanda positiva en el escenario.")

    # ---- Variables x[c,z,k] ----
    x, costo = {}, {}
    ruta_de = {}
    for r in e.rutas:
        if not r.disponible or r.origen not in centro:
            continue
        c = centro[r.origen]
        for k, t in tipo.items():
            d = zona[r.destino].demanda.get(k, 0)
            disp = c.inventario.get(k, 0) - c.reserva.get(k, 0)
            if d <= 0 or disp <= 0 or k in c.incompatibles:
                continue
            x[r.origen, r.destino, k] = pulp.LpVariable(
                f"x_{len(x)}", lowBound=0, cat="Integer" if t.indivisible else "Continuous")
            costo[r.origen, r.destino, k] = r.costo
        ruta_de[r.origen, r.destino] = r

    # ---- Peso del costo: el costo solo desempata ----
    max_costo = max([r.costo for r in ruta_de.values()], default=0)
    eps = 0.01 * min(g.values()) / max_costo if max_costo > 0 else 0.0
    prob = pulp.LpProblem("Distribucion_Ayudas", pulp.LpMaximize)

    # ---- Holguras para la cobertura mínima ----
    holgura = {}
    P = 100 * max(e.prioridades.values())
    for z in e.zonas:
        if z.cobertura_minima > 0:
            for k, d in z.demanda.items():
                if d > 0:
                    holgura[z.nombre, k] = pulp.LpVariable(
                        f"m_{len(holgura)}", lowBound=0, upBound=z.cobertura_minima * d)

    # ---- Función objetivo ----
    cobertura = pulp.lpSum(g[z, k] * v for (c, z, k), v in x.items())
    transporte = pulp.lpSum(costo[key] * v for key, v in x.items())
    penal = pulp.lpSum(P * m / zona[z].demanda[k] for (z, k), m in holgura.items())
    prob += cobertura - eps * transporte - penal
    # Fórmula: max Z = Σ g·x − ε · Σ t·x − P · Σ m/d

    # ---- Agrupaciones ----
    por_ck, por_c, por_cz, por_zk = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for (c, z, k), v in x.items():
        por_ck[c, k].append(v); por_c[c].append((k, v))
        por_cz[c, z].append((k, v)); por_zk[z, k].append(v)

    # R1: inventario disponible (menos reserva mínima)
    for (c, k), vs in por_ck.items():
        prob += pulp.lpSum(vs) <= centro[c].inventario.get(k, 0) - centro[c].reserva.get(k, 0), f"inv_{c}_{k}"

    # R2: capacidad de despacho del centro
    for c, lst in por_c.items():
        if centro[c].despacho_max is not None:
            prob += pulp.lpSum(tipo[k].volumen * v for k, v in lst) <= centro[c].despacho_max, f"desp_{c}"

    # R3: capacidad de transporte de la ruta
    for (c, z), lst in por_cz.items():
        cap = ruta_de[c, z].capacidad
        if cap is not None:
            prob += pulp.lpSum(tipo[k].volumen * v for k, v in lst) <= cap, f"ruta_{c}_{z}"

    # R5: no atender más que la demanda
    for (z, k), vs in por_zk.items():
        prob += pulp.lpSum(vs) <= zona[z].demanda[k], f"dem_{z}_{k}"

    # Adicional 1: cobertura mínima
    for (z, k), m in holgura.items():
        prob += pulp.lpSum(por_zk.get((z, k), [])) + m >= zona[z].cobertura_minima * zona[z].demanda[k], f"min_{z}_{k}"

    # (R4: bloqueo, R8: no negatividad, R9: enteras y Adicional 2: incompatibilidad
    #  ya están implementadas al generar las variables)

    return ModeloConstruido(prob, x, holgura, eps)