import json
import sys
from dataclasses import asdict
from pathlib import Path

# Es la interfaz gráfica, hecha con Streamlit, Permite editar los datos en tablas,
# cargar y guardar escenarios en JSON, ejecutar la optimización y ver los resultados

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from datos.cargador import escenario_desde_dict
from datos.tablas import tablas_vacias, tablas_a_escenario, tablas_desde_escenario
from validacion.validador import validar
from modelo.constructor import construir_modelo
from solver.ejecutor import resolver
from resultados.interprete import interpretar

st.set_page_config(page_title="Ayudas humanitarias", layout="wide")
st.title("Optimización de la distribución de ayudas humanitarias")

ss = st.session_state
if "base" not in ss:
    ss.base, ss.v = tablas_vacias(), 0
base, v = ss.base, ss.v

# ---------- Carga de archivo ----------
with st.sidebar:
    st.header("Escenario")
    archivo = st.file_uploader("Cargar escenario (JSON)", type="json")
    if archivo is not None and ss.get("archivo") != (archivo.name, archivo.size):
        try:
            nuevo = tablas_desde_escenario(escenario_desde_dict(json.load(archivo)))
        except Exception as ex:
            st.error(f"No se pudo leer el archivo: {ex}")
        else:
            ss.base, ss.v, ss.archivo = nuevo, v + 1, (archivo.name, archivo.size)
            ss.pop("res", None)
            st.rerun()

# ---------- Edición de datos ----------
act = {}

def editor(nombre, **kw):
    return st.data_editor(base[nombre], key=f"{nombre}_{v}", num_rows="dynamic", **kw)

def opciones(nombre, col):
    return [x for x in act[nombre][col].dropna() if str(x).strip()]

def sel(titulo, opts):
    return st.column_config.SelectboxColumn(titulo, options=opts)

tab_t, tab_c, tab_z, tab_r, tab_res = st.tabs(
    ["Tipos y prioridades", "Centros e inventarios", "Zonas y demandas", "Rutas", "Resultados"])

with tab_t:
    st.subheader("Tipos de ayuda")
    st.caption("Marque 'indivisible' si la ayuda no se puede fraccionar. "
               "Volumen: espacio que ocupa una unidad.")
    act["tipos"] = editor("tipos")
    st.subheader("Prioridades")
    st.caption("Peso de cada nivel de prioridad (mayor peso = mayor relevancia).")
    act["prioridades"] = editor("prioridades")

with tab_c:
    st.subheader("Centros de almacenamiento")
    st.caption("Despacho máximo vacío = sin límite. Desmarque 'activo' para inactivar un centro.")
    act["centros"] = editor("centros", column_config={
        "activo": st.column_config.CheckboxColumn("activo", default=True)})
    st.subheader("Inventarios")
    st.caption("Cantidad disponible, reserva mínima (no se despacha) e incompatibilidad "
               "(el centro no puede enviar ese tipo).")
    act["inventarios"] = editor("inventarios", column_config={
        "centro": sel("centro", opciones("centros", "nombre")),
        "tipo": sel("tipo", opciones("tipos", "nombre"))})

with tab_z:
    st.subheader("Zonas afectadas")
    st.caption("Cobertura mínima entre 0 y 1 (por ejemplo 0.5 = al menos 50 % de la demanda).")
    act["zonas"] = editor("zonas", column_config={
        "prioridad": sel("prioridad", opciones("prioridades", "prioridad"))})
    st.subheader("Demandas")
    act["demandas"] = editor("demandas", column_config={
        "zona": sel("zona", opciones("zonas", "nombre")),
        "tipo": sel("tipo", opciones("tipos", "nombre"))})

with tab_r:
    st.subheader("Rutas")
    st.caption("Desmarque 'disponible' para bloquear una ruta. Capacidad vacía = sin límite.")
    act["rutas"] = editor("rutas", column_config={
        "origen": sel("origen", opciones("centros", "nombre")),
        "destino": sel("destino", opciones("zonas", "nombre")),
        "disponible": st.column_config.CheckboxColumn("disponible", default=True)})

# ---------- Guardar escenario ----------
with st.sidebar:
    try:
        st.download_button("Guardar escenario (JSON)",
                           json.dumps(asdict(tablas_a_escenario(act)), ensure_ascii=False, indent=2),
                           file_name="escenario.json", mime="application/json")
    except Exception:
        pass

# ---------- Resultados ----------
def mostrar(esc, r):
    if r["estado"] != "Optimal":
        st.warning(f"El solver terminó con estado: {r['estado']}.")
        return
    c1, c2, c3 = st.columns(3)
    c1.metric("Estado", r["estado"])
    c2.metric("Cobertura global", f"{r['cobertura_global']} %")
    c3.metric("Costo total de transporte", r["costo_total"])
    st.caption(f"Variables: {r['n_variables']} · Restricciones: {r['n_restricciones']} · "
               f"Tiempo: {r['tiempo']:.3f} s")

    a, b = st.columns(2)
    a.subheader("Cobertura por zona (%)")
    a.dataframe(pd.DataFrame(r["cobertura_zona"].items(), columns=["Zona", "Cobertura (%)"]),
                hide_index=True)
    b.subheader("Cobertura por tipo de ayuda (%)")
    b.dataframe(pd.DataFrame(r["cobertura_tipo"].items(), columns=["Tipo", "Cobertura (%)"]),
                hide_index=True)

    st.subheader("Demanda atendida y no atendida (cantidades recibidas por cada zona)")
    filas = [(z.nombre, k, d, r["recibido_por_zona"].get((z.nombre, k), 0),
              r["demanda_no_atendida"][z.nombre, k])
             for z in esc.zonas for k, d in z.demanda.items()]
    st.dataframe(pd.DataFrame(filas, columns=["Zona", "Tipo", "Demanda", "Atendida", "No atendida"]),
                 hide_index=True)

    st.subheader("Cantidades enviadas desde cada centro")
    st.dataframe(pd.DataFrame(sorted(r["envios"]), columns=["Centro", "Zona", "Tipo", "Cantidad"]),
                 hide_index=True)

    a, b = st.columns(2)
    a.subheader("Rutas utilizadas")
    a.dataframe(pd.DataFrame([(c, z, q) for (c, z), q in r["rutas_usadas"].items()],
                             columns=["Origen", "Destino", "Volumen transportado"]),
                hide_index=True)
    b.subheader("Inventario restante")
    b.dataframe(pd.DataFrame([(c, k, q) for (c, k), q in r["inventario_restante"].items()],
                             columns=["Centro", "Tipo", "Restante"]),
                hide_index=True)

with tab_res:
    if st.button("Ejecutar optimización", type="primary"):
        try:
            esc = tablas_a_escenario(act)
            errores = validar(esc)
            if errores:
                ss.pop("res", None)
                for m in errores:
                    st.error(m)
            else:
                mc = construir_modelo(esc)
                ss.res = (esc, interpretar(esc, mc, resolver(mc)))
        except Exception as ex:
            ss.pop("res", None)
            st.error(f"No se pudo ejecutar la optimización: {ex}")
    if "res" in ss:
        mostrar(*ss.res)