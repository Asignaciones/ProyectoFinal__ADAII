import sys
from datos.cargador import cargar_json
from validacion.validador import validar
from modelo.constructor import construir_modelo
from solver.ejecutor import resolver
from resultados.interprete import interpretar

# Ejecuta por consola

ruta = sys.argv[1] if len(sys.argv) > 1 else "escenarios/instancia_grande.json"
esc = cargar_json(ruta)

errores = validar(esc)
if errores:
    print("ERRORES EN EL ESCENARIO:")
    for m in errores: print(" -", m)
    sys.exit(1)

mc = construir_modelo(esc)
info = resolver(mc)
res = interpretar(esc, mc, info)

print("Estado:", res["estado"])
print(f"Cobertura global: {res['cobertura_global']}%")
print("Cobertura por zona:", res["cobertura_zona"])
print("Cobertura por tipo:", res["cobertura_tipo"])
print("Costo total:", res["costo_total"])
print(f"Variables: {res['n_variables']} | Restricciones: {res['n_restricciones']} | Tiempo: {res['tiempo']:.3f}s")
print("Envíos:")
for c, z, k, q in res["envios"]: print(f"  {c} -> {z}: {q} de {k}")
print("Inventario restante:", res["inventario_restante"])