import pandas as pd
from generador import generar, guardar
from validacion.validador import validar
from modelo.constructor import construir_modelo
from solver.ejecutor import resolver
from resultados.interprete import interpretar

# nombre: (centros, zonas, tipos, semilla)
INSTANCIAS = {
    "pequena": (3, 5, 3, 1),
    "mediana": (5, 12, 5, 2),
    "grande": (10, 25, 8, 3),
}

filas = []
for nombre, (nc, nz, nt, semilla) in INSTANCIAS.items():
    esc = generar(nc, nz, nt, semilla)
    guardar(esc, f"escenarios/instancia_{nombre}.json")
    assert not validar(esc), validar(esc)

    mc = construir_modelo(esc)
    info = resolver(mc)
    res = interpretar(esc, mc, info)

    filas.append({
        "Instancia": nombre,
        "Centros": nc, "Zonas": nz, "Tipos": nt,
        "Rutas bloqueadas": sum(not r.disponible for r in esc.rutas),
        "Estado": res["estado"],
        "Variables": res["n_variables"],
        "Restricciones": res["n_restricciones"],
        "Tiempo (s)": round(res["tiempo"], 3),
        "Valor objetivo": round(res["objetivo"], 4),
        "Cobertura (%)": res["cobertura_global"],
        "Demanda no satisfecha (unid.)": round(sum(res["demanda_no_atendida"].values()), 2),
        "Costo transporte": res["costo_total"],
    })

tabla = pd.DataFrame(filas)
print(tabla.to_string(index=False))
tabla.to_csv("resultados_experimentos.csv", index=False)