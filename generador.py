import json
import random
from dataclasses import asdict
from dominio.modelos import *

# crea escenarios de prueba de cualquier tamaño de forma automática

CATALOGO = [
    ("Agua", False, 1.0),
    ("Kit Mercado", True, 2.0),
    ("Kit Aseo", True, 1.0),
    ("Kit Cocina", True, 2.0),
    ("Kit Descanso", True, 3.0),
    ("Kit Primera Infancia", True, 2.0),
    ("Medicinas", True, 1.0),
    ("Alimento no perecedero", False, 1.0),
]

PRIORIDADES = {"Crítica": 4, "Alta": 3, "Media": 2, "Baja": 1}

def generar(n_centros, n_zonas, n_tipos, semilla, factor_demanda=1.3, prob_bloqueo=0.1) -> Escenario:
    rnd = random.Random(semilla)
    tipos = [TipoAyuda(*t) for t in CATALOGO[:n_tipos]]
    vol = {t.nombre: t.volumen for t in tipos}
    niveles = list(PRIORIDADES)

    zonas = []
    for j in range(n_zonas):
        prio = rnd.choices(niveles, weights=[1, 2, 3, 3])[0]
        dem = {}
        for t in tipos:
            lo, hi = (100, 400) if not t.indivisible else (10, 60)
            dem[t.nombre] = rnd.randint(lo, hi)
        zonas.append(Zona(f"Zona {j+1}", rnd.randint(100, 1000), prio, dem,
                          0.3 if prio == "Crítica" else 0.0))

    centros = [Centro(f"Centro {i+1}") for i in range(n_centros)]
    for t in tipos:
        total_dem = sum(z.demanda[t.nombre] for z in zonas)
        oferta = total_dem / factor_demanda
        partes = [rnd.random() + 0.2 for _ in centros]
        for c, p in zip(centros, partes):
            c.inventario[t.nombre] = round(oferta * p / sum(partes))
            if c is not centros[0] and rnd.random() < 0.1:
                c.incompatibles.append(t.nombre)
    for c in centros:
        c.despacho_max = round(0.8 * sum(vol[k] * q for k, q in c.inventario.items()))

    vol_dem = {z.nombre: sum(vol[k] * d for k, d in z.demanda.items()) for z in zonas}
    rutas = [Ruta(c.nombre, z.nombre, rnd.random() > prob_bloqueo, rnd.randint(1, 10),
                  round(vol_dem[z.nombre] * rnd.uniform(0.3, 0.8)))
             for c in centros for z in zonas]
    for z in zonas:
        propias = [r for r in rutas if r.destino == z.nombre]
        if not any(r.disponible for r in propias):
            rnd.choice(propias).disponible = True
    if all(r.disponible for r in rutas):
        for z in zonas:
            propias = [r for r in rutas if r.destino == z.nombre]
            if sum(r.disponible for r in propias) >= 2:
                propias[0].disponible = False
                break

    return Escenario(tipos, dict(PRIORIDADES), centros, zonas, rutas)

def guardar(esc, ruta):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(asdict(esc), f, ensure_ascii=False, indent=2)