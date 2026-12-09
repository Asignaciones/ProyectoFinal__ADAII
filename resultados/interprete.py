from collections import defaultdict
import pulp

# convierte la solución del solver en información útil para la persona

def interpretar(e, mc, info) -> dict:
    tipo = {t.nombre: t for t in e.tipos}
    zona = {z.nombre: z for z in e.zonas}
    ruta = {(r.origen, r.destino): r for r in e.rutas}

    envios = []  # (centro, zona, tipo, cantidad)
    for (c, z, k), v in mc.x.items():
        q = pulp.value(v) or 0
        if q > 1e-6:
            envios.append((c, z, k, round(q) if tipo[k].indivisible else round(q, 3)))

    recibido = defaultdict(float)
    enviado = defaultdict(float)
    usado_cent = defaultdict(float)
    rutas_usadas = defaultdict(float)
    costo_total = 0.0
    for c, z, k, q in envios:
        recibido[z, k] += q
        enviado[c] += q * tipo[k].volumen
        usado_cent[c, k] += q
        rutas_usadas[c, z] += q * tipo[k].volumen
        costo_total += ruta[c, z].costo * q

    dem_zona, at_zona, dem_tipo, at_tipo = defaultdict(float), defaultdict(float), defaultdict(float), defaultdict(float)
    no_atendida = {}
    for z in e.zonas:
        for k, d in z.demanda.items():
            a = recibido[z.nombre, k]
            dem_zona[z.nombre] += d; at_zona[z.nombre] += a
            dem_tipo[k] += d; at_tipo[k] += a
            no_atendida[z.nombre, k] = round(d - a, 3)

    total_dem, total_at = sum(dem_zona.values()), sum(at_zona.values())
    pct = lambda a, d: round(100 * a / d, 2) if d else 100.0

    inventario_rest = {(c.nombre, k): c.inventario.get(k, 0) - usado_cent[c.nombre, k]
                       for c in e.centros for k in c.inventario}

    return {
        "estado": info["estado"],
        "cobertura_global": pct(total_at, total_dem),
        "cobertura_zona": {z: pct(at_zona[z], dem_zona[z]) for z in dem_zona},
        "cobertura_tipo": {k: pct(at_tipo[k], dem_tipo[k]) for k in dem_tipo},
        "envios": envios,
        "enviado_por_centro": dict(enviado),
        "recibido_por_zona": dict(recibido),
        "demanda_no_atendida": no_atendida,
        "rutas_usadas": dict(rutas_usadas),
        "costo_total": round(costo_total, 2),
        "inventario_restante": inventario_rest,
        "tiempo": info["tiempo"], "n_variables": info["n_variables"],
        "n_restricciones": info["n_restricciones"], "objetivo": info["objetivo"],
    }