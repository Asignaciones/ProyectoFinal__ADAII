# Revisa el Escenario antes de construir el modelo en busca de errores

def _duplicados(nombres): # Devuelve los nombres que aparecen más de una vez
    vistos, dup = set(), set()
    for n in nombres:
        (dup if n in vistos else vistos).add(n)
    return dup

def validar(e) -> list[str]:  # Crea tres conjuntos con los nombres existentes de tipos, centros y zonas

    err = []
    tipos = {t.nombre for t in e.tipos}
    centros = {c.nombre for c in e.centros}
    zonas = {z.nombre for z in e.zonas}

    if not e.centros: err.append("Debe existir al menos un centro.")
    if not e.zonas: err.append("Debe existir al menos una zona.")
    if not e.tipos: err.append("Debe existir al menos un tipo de ayuda.")

    for etiqueta, lista in (("tipo de ayuda", e.tipos), ("centro", e.centros), ("zona", e.zonas)):
        for n in _duplicados([x.nombre for x in lista]):
            err.append(f"Nombre de {etiqueta} repetido: '{n}'.")

    for p, w in e.prioridades.items():
        if w <= 0: err.append(f"La prioridad '{p}' debe tener peso > 0 (tiene {w}).")

    for t in e.tipos:
        if t.volumen <= 0: err.append(f"El tipo '{t.nombre}' debe tener volumen > 0.")

    for c in e.centros:
        if c.despacho_max is not None and c.despacho_max < 0:
            err.append(f"Centro '{c.nombre}': despacho máximo negativo.")
        for k, q in c.inventario.items():
            if k not in tipos: err.append(f"Centro '{c.nombre}': tipo de ayuda desconocido '{k}' en inventario.")
            if q < 0: err.append(f"Centro '{c.nombre}': inventario negativo de '{k}'.")
        for k, q in c.reserva.items():
            if k not in tipos: err.append(f"Centro '{c.nombre}': tipo desconocido '{k}' en reserva.")
            if q < 0: err.append(f"Centro '{c.nombre}': reserva negativa de '{k}'.")
        for k in c.incompatibles:
            if k not in tipos: err.append(f"Centro '{c.nombre}': tipo incompatible desconocido '{k}'.")

    for z in e.zonas:
        if z.prioridad not in e.prioridades:
            err.append(f"Zona '{z.nombre}': la prioridad '{z.prioridad}' no está definida.")
        if z.poblacion < 0: err.append(f"Zona '{z.nombre}': población negativa.")
        if not 0 <= z.cobertura_minima <= 1:
            err.append(f"Zona '{z.nombre}': la cobertura mínima debe estar entre 0 y 1.")
        for k, q in z.demanda.items():
            if k not in tipos: err.append(f"Zona '{z.nombre}': tipo desconocido '{k}' en demanda.")
            if q < 0: err.append(f"Zona '{z.nombre}': demanda negativa de '{k}'.")
        if sum(z.demanda.values()) == 0:
            err.append(f"Zona '{z.nombre}': no tiene demanda registrada.")

    vistas = set()
    for r in e.rutas:
        if r.origen not in centros: err.append(f"Ruta {r.origen}->{r.destino}: centro de origen inexistente.")
        if r.destino not in zonas: err.append(f"Ruta {r.origen}->{r.destino}: zona de destino inexistente.")
        if r.costo < 0: err.append(f"Ruta {r.origen}->{r.destino}: costo negativo.")
        if r.capacidad is not None and r.capacidad < 0:
            err.append(f"Ruta {r.origen}->{r.destino}: capacidad negativa.")
        if (r.origen, r.destino) in vistas:
            err.append(f"Ruta {r.origen}->{r.destino} repetida.")
        vistas.add((r.origen, r.destino))
    return err