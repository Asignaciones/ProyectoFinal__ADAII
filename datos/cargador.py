import json
from dominio.modelos import *

# convierte el JSON en un Escenario

def escenario_desde_dict(d: dict) -> Escenario:  # Recibe un diccionario y construye cada objeto del dominio.
    return Escenario(
        tipos=[TipoAyuda(**t) for t in d["tipos"]],
        prioridades=d["prioridades"],
        centros=[Centro(**c) for c in d["centros"]],
        zonas=[Zona(**z) for z in d["zonas"]],
        rutas=[Ruta(**r) for r in d["rutas"]],
    )

def cargar_json(ruta: str) -> Escenario:         # Abre el archivo con codificación UTF-8 para que las tildes y la ñ se lean bien
    with open(ruta, encoding="utf-8") as f:
        return escenario_desde_dict(json.load(f))