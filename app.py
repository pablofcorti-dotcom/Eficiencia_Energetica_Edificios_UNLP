import os
import re
import unicodedata

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Consumo Energético UNLP",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

ANIOS_OBJETIVO = [2019, 2025]
AZUL_MARINO = "#1F4E78"

ARCHIVOS_CSV = {
    "consumo_electricidad": "01.Consumo Electricidad.csv",
    "intermedia_electricidad": "01.Tabla Intermedia Electricidad.csv",
    "consumo_gas": "02.Consumo Gas.csv",
    "intermedia_gas": "02.Tabla Intermedia Gas.csv",
}

NOMBRES_FACULTADES = {
    3001: "Facultad de Arquitectura y Urbanismo",
    3002: "Facultad de Bellas Artes",
    3003: "Facultad de Ciencias Agrarias y Forestales",
    3004: "Facultad de Ciencias Astronómicas y Geofísicas",
    3005: "Facultad de Ciencias Económicas",
    3006: "Facultad de Ciencias Exactas",
    3007: "Facultad de Ciencias Jurídicas y Sociales",
    3008: "Facultad de Ciencias Médicas",
    3009: "Facultad de Ciencias Naturales y Museo",
    3010: "Facultad de Ciencias Veterinarias",
    3011: "Facultad de Humanidades y Ciencias de la Educación",
    3012: "Facultad de Informática",
    3013: "Facultad de Ingeniería",
    3014: "Facultad de Odontología",
    3015: "Facultad de Periodismo y Comunicación Social",
    3016: "Facultad de Psicología",
    3017: "Facultad de Trabajo Social",
}

SUPERFICIES_CUBIERTAS = {
    3001: 9154.0,
    3002: 19742.0,
    3003: 39365.0,
    3004: 15500.0,
    3005: 5190.0,
    3006: 43397.0,
    3007: 11500.0,
    3008: 25000.0,
    3009: 33684.0,
    3010: 39767.0,
    3011: 19547.0,
    3012: 8783.0,
    3013: 39466.0,
    3014: 6500.0,
    3015: 8571.0,
    3016: 7200.0,
    3017: 4404.0,
}

_COLORES_FACULTADES = [
    "#4EA8DE", "#48BFE3", "#56CFE1", "#64DFDF", "#72EFDD",
    "#80FFDB", "#90BE6D", "#F9C74F", "#F9844A", "#F8961E",
    "#F3722C", "#E07A5F", "#B5838D", "#9D8189", "#A29BFE",
    "#74B9FF", "#55EFC4",
]

PALETA_FACULTADES = {
    nombre: _COLORES_FACULTADES[idx % len(_COLORES_FACULTADES)]
    for idx, nombre in enumerate(NOMBRES_FACULTADES.values())
}

st.markdown(
    """
    <style>
        .stApp, [data-testid="stSidebar"] {
            background-color: #0E1117;
            color: #FAFAFA;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# LECTURA LOCAL DESDE EL REPOSITORIO GITHUB
# ============================================================

def _quitar_acentos(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _leer_csv_seguro(path: str) -> pd.DataFrame:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        for sep in (";", ","):
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc)
                if df.shape[1] > 1:
                    return df
            except Exception:
                continue
    return pd.read_csv(path, sep=None, engine="python", encoding="latin-1")


def _normalizar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")].copy()
    cols_limpias = []
    for col in df.columns:
        c = _quitar_acentos(str(col).strip().lower())
        c = re.sub(r"[^a-z0-9]+", "", c)
        if c in ("a_o", "ao", "anio"):
            c = "ano"
        cols_limpias.append(c)
    df.columns = cols_limpias
    return df


@st.cache_data(show_spinner="Cargando CSV del repositorio...")
def cargar_csvs_locales(_cache_bust: int = 0) -> dict[str, pd.DataFrame]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    mapeo: dict[str, pd.DataFrame] = {}

    for clave, nombre_archivo in ARCHIVOS_CSV.items():
        ruta = os.path.join(base_dir, nombre_archivo)
        if os.path.isfile(ruta):
            df = _normalizar_columnas(_leer_csv_seguro(ruta)).dropna(how="all")
            mapeo[clave] = df

    return mapeo


# ============================================================
# LIMPIEZA Y CRUCE DE DATOS
# ============================================================

def a_numero(serie: pd.Series, default: float | None = None) -> pd.Series:
    s = (
        serie.astype(str)
        .str.replace("%", "", regex=False)
        .str.replace(",", ".", regex=False)
        .str.strip()
    )
    num = pd.to_numeric(s, errors="coerce")
    return num.fillna(default) if default is not None else num


def limpiar_cobertura(serie: pd.Series) -> pd.Series:
    valores = a_numero(serie, default=100.0)
    return valores.where(valores <= 1.0, valores / 100.0)


def _resolver_columna(
    df: pd.DataFrame,
    candidatas: list[str],
    subcadenas: list[str] | None = None,
) -> str | None:
    cols = list(df.columns)
    for cand in candidatas:
        c_norm = re.sub(r"[^a-z0-9]+", "", _quitar_acentos(cand.lower()))
        if c_norm in cols:
            return c_norm
    if subcadenas:
        for col in cols:
            if all(sub in col for sub in subcadenas):
                return col
    return None


def preparar_datos(
    df_consumo: pd.DataFrame,
    df_intermedia: pd.DataFrame,
    col_consumo: str,
    col_medidor: str,
) -> pd.DataFrame:
    df_c = df_consumo.copy()
    df_i = df_intermedia.copy()

    es_gas = "gas" in col_medidor or "gas" in col_consumo
    tipo_tag = "gas" if es_gas else "elec"

    med_c = _resolver_columna(
        df_c,
        [col_medidor, f"idmedidor{tipo_tag}", "idmedidor", "medidor", f"nromedidor{tipo_tag}", "nromedidor"],
        subcadenas=["medidor"],
    )
    med_i = _resolver_columna(
        df_i,
        [col_medidor, f"idmedidor{tipo_tag}", "idmedidor", "medidor", f"nromedidor{tipo_tag}", "nromedidor"],
        subcadenas=["medidor"],
    )
    dep_i = _resolver_columna(
        df_i,
        ["iddependencias", "iddependencia", "dependencia", "dependencias", "idfacultad", "facultad"],
        subcadenas=["dependenc"],
    )
    cons_c = _resolver_columna(
        df_c,
        [col_consumo, f"consumo{tipo_tag}", "consumo", "total", "valor"],
        subcadenas=["consumo"],
    )

    if not med_c:
        raise KeyError(
            f"No se encontró columna de medidor en tabla de consumo ({col_medidor}). "
            f"Columnas disponibles: {list(df_c.columns)}"
        )
    if not med_i:
        raise KeyError(
            f"No se encontró columna de medidor en tabla intermedia ({col_medidor}). "
            f"Columnas disponibles: {list(df_i.columns)}"
        )
    if not dep_i:
        raise KeyError(
            f"No se encontró columna de dependencia en tabla intermedia. "
            f"Columnas disponibles: {list(df_i.columns)}"
        )
    if not cons_c:
        raise KeyError(
            f"No se encontró columna de consumo ({col_consumo}). "
            f"Columnas disponibles: {list(df_c.columns)}"
        )

    df_c["_medidor_clave"] = a_numero(df_c[med_c])
    df_i["_medidor_clave"] = a_numero(df_i[med_i])
    df_i["_dep_id"] = a_numero(df_i[dep_i])

    cob_col = _resolver_columna(
        df_i,
        ["porcentajecobertura", "cobertura", "factor", "ponderacion"],
        subcadenas=["cobert"],
    )

    if cob_col:
        df_i["_factor"] = limpiar_cobertura(df_i[cob_col])
        df_i_grp = (
            df_i.dropna(subset=["_medidor_clave", "_dep_id"])
            .groupby(["_medidor_clave", "_dep_id"], as_index=False)["_factor"]
            .sum()
        )
    else:
        df_i_grp = (
            df_i.dropna(subset=["_medidor_clave", "_dep_id"])[
                ["_medidor_clave", "_dep_id"]
            ]
            .drop_duplicates()
        )
        df_i_grp["_factor"] = 1.0

    df = df_c.merge(df_i_grp, on="_medidor_clave", how="inner")
    df = df.dropna(subset=["_dep_id"]).copy()
    df["id_dependencias"] = df["_dep_id"].astype(int)
    df = df[df["id_dependencias"].between(3001, 3017)].copy()

    if "ano" in df.columns:
        df["ano"] = a_numero(df["ano"])
        df = df.dropna(subset=["ano"])
        df["ano"] = df["ano"].astype(int)

    if "mes" in df.columns:
        df["mes"] = a_numero(df["mes"], default=0).astype(int)

    valor_consumo = a_numero(df[cons_c], default=0.0)
    df["consumo_ajustado"] = valor_consumo * df["_factor"]
    df["facultad"] = df["id_dependencias"].map(NOMBRES_FACULTADES)
    return df


def aplicar_fondo_negro(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0E1117",
        plot_bgcolor="#0E1117",
    )
    return fig


# ============================================================
# INTERFAZ PRINCIPAL
# ============================================================

st.title("⚡ Gestión y Análisis de Consumo Energético — UNLP")
st.markdown("Dashboard conectado a los archivos CSV del repositorio en GitHub.")

if "cache_version" not in st.session_state:
    st.session_state.cache_version = 0

if st.sidebar.button("🔄 Recargar CSV (limpiar caché)"):
    st.cache_data.clear()
    st.session_state.cache_version += 1
    st.rerun()

mapeo = cargar_csvs_locales(st.session_state.cache_version)

faltantes = [k for k in ARCHIVOS_CSV if k not in mapeo]
if faltantes:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    archivos_repo = sorted(
        f for f in os.listdir(base_dir) if os.path.isfile(os.path.join(base_dir, f))
    )
    st.error(
        "Faltan los siguientes CSV en el repositorio: "
        + ", ".join(f"{ARCHIVOS_CSV[k]} ({k})" for k in faltantes)
    )
    st.write("Archivos detectados en la carpeta de la app:", archivos_repo)
    st.stop()

with st.expander("🔍 Diagnóstico: tablas cargadas desde el repositorio", expanded=False):
    for clave, df in mapeo.items():
        st.success(
            f"✅ *{ARCHIVOS_CSV[clave]}* (`{clave}`) — {df.shape[0]} filas × {df.shape[1]} columnas | "
            f"columnas: {list(df.columns)}"
        )

df_elec_raw = mapeo["consumo_electricidad"]
df_int_elec = mapeo["intermedia_electricidad"]
df_gas_raw = mapeo["consumo_gas"]
df_int_gas = mapeo["intermedia_gas"]

# --- Barra lateral ---
st.sidebar.title("Navegación")
opcion = st.sidebar.radio(
    "Selecciona una vista:",
    [
        "Inicio & KPIs",
        "Consumo Eléctrico",
        "Consumo de Gas",
        "Indicadores Eficiencia (m²)",
    ],
)

if opcion == "Inicio & KPIs":
    st.subheader("📍 Estado General del Sistema")
    col1, col2, col3 = st.columns(3)
    col1.metric("Facultades Monitoreadas", "17")
    col2.metric("Fuentes Energéticas", "Electricidad y Gas")
    col3.metric("Período Comparativo", "2019 vs 2025")
    st.info(
        "Usa el menú lateral para explorar el consumo eléctrico, el consumo de gas "
        "y el indicador por m² cubierto."
    )

elif opcion == "Consumo Eléctrico":
    st.subheader("⚡ Consumo Eléctrico Ajustado")
    try:
        df_elec = preparar_datos(
            df_elec_raw,
            df_int_elec,
            col_consumo="consumo_electricidad",
            col_medidor="id_medidor_electricidad",
        )
    except KeyError as e:
        st.error(str(e))
        st.stop()

    if df_elec.empty:
        st.warning("No se encontraron registros eléctricos para las facultades 3001–3017.")
        st.stop()

    anios_disponibles = sorted(a for a in df_elec["ano"].unique() if a in ANIOS_OBJETIVO)
    if not anios_disponibles:
        st.warning(
            f"No hay datos eléctricos para {ANIOS_OBJETIVO}. "
            f"Años hallados: {sorted(df_elec['ano'].unique())}"
        )
        st.stop()

    anio_sel = st.selectbox(
        "Selecciona un año:", anios_disponibles, index=len(anios_disponibles) - 1
    )
    df_anio = df_elec[df_elec["ano"] == anio_sel]

    df_agrupado = (
        df_anio.groupby("facultad", as_index=False)["consumo_ajustado"]
        .sum()
        .sort_values(by="consumo_ajustado", ascending=True)
    )

    fig_bar = px.bar(
        df_agrupado,
        x="consumo_ajustado",
        y="facultad",
        orientation="h",
        category_orders={"facultad": df_agrupado["facultad"].tolist()},
        title=f"Consumo Eléctrico Ajustado por Facultad ({anio_sel})",
        labels={"consumo_ajustado": "Consumo Ajustado (kWh)", "facultad": "Facultad"},
        color_discrete_sequence=[AZUL_MARINO],
    )
    fig_bar.update_layout(showlegend=False)
    fig_bar = aplicar_fondo_negro(fig_bar)
    st.plotly_chart(fig_bar, use_container_width=True)

    if "mes" in df_anio.columns and (df_anio["mes"] > 0).any():
        facultades_mes = sorted(
            df_anio[df_anio["mes"] > 0]["facultad"].dropna().unique()
        )
        facultades_sel = st.multiselect(
            "Selecciona una o varias facultades para comparar el consumo mensual:",
            options=facultades_mes,
            default=[facultades_mes[0]] if facultades_mes else [],
        )
        if facultades_sel:
            df_mensual = (
                df_anio[
                    (df_anio["mes"] > 0) & (df_anio["facultad"].isin(facultades_sel))
                ]
                .groupby(["mes", "facultad"], as_index=False)["consumo_ajustado"]
                .sum()
                .sort_values(by="mes")
            )
            fig_line = px.line(
                df_mensual,
                x="mes",
                y="consumo_ajustado",
                color="facultad",
                markers=True,
                title=f"Comparativa Mensual de Consumo Eléctrico ({anio_sel})",
                labels={
                    "consumo_ajustado": "Consumo Ajustado (kWh)",
                    "mes": "Mes",
                    "facultad": "Facultad",
                },
            )
            fig_line.update_xaxes(dtick=1)
            fig_line = aplicar_fondo_negro(fig_line)
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.info("Seleccioná al menos una facultad para visualizar la evolución mensual.")
    else:
        st.caption(
            f"ℹ️ Los datos del año {anio_sel} corresponden a totales anuales consolidados (Mes = 0)."
        )

elif opcion == "Consumo de Gas":
    st.subheader("🔥 Consumo de Gas Ajustado (2019 vs 2025)")
    try:
        df_gas = preparar_datos(
            df_gas_raw,
            df_int_gas,
            col_consumo="consumo_gas",
            col_medidor="id_medidor_gas",
        )
    except KeyError as e:
        st.error(str(e))
        st.stop()

    if df_gas.empty:
        st.warning("No se encontraron registros de gas para las facultades 3001–3017.")
        st.stop()

    df_comp = (
        df_gas[df_gas["ano"].isin(ANIOS_OBJETIVO)]
        .groupby(["ano", "facultad"], as_index=False)["consumo_ajustado"]
        .sum()
    )

    if df_comp.empty:
        st.warning(
            f"No hay datos de gas para {ANIOS_OBJETIVO}. "
            f"Años hallados: {sorted(df_gas['ano'].unique())}"
        )
        st.stop()

    df_comp["ano_label"] = df_comp["ano"].astype(str)

    fig_comp = px.bar(
        df_comp,
        x="consumo_ajustado",
        y="facultad",
        color="ano_label",
        barmode="group",
        title="Comparativa de Consumo de Gas Ajustado: 2019 vs 2025",
        labels={
            "consumo_ajustado": "Consumo Ajustado (m³)",
            "facultad": "Facultad",
            "ano_label": "Año",
        },
        color_discrete_map={"2019": "#A6C0E5", "2025": "#336699"},
    )
    fig_comp = aplicar_fondo_negro(fig_comp)
    st.plotly_chart(fig_comp, use_container_width=True)

elif opcion == "Indicadores Eficiencia (m²)":
    st.subheader("📊 Consumo Eléctrico Específico por m² Cubierto (2025)")
    try:
        df_elec = preparar_datos(
            df_elec_raw,
            df_int_elec,
            col_consumo="consumo_electricidad",
            col_medidor="id_medidor_electricidad",
        )
    except KeyError as e:
        st.error(str(e))
        st.stop()

    df_2025 = df_elec[df_elec["ano"] == 2025]

    if df_2025.empty:
        st.warning("No hay datos eléctricos correspondientes al año 2025.")
        st.stop()

    df_kwh = df_2025.groupby("id_dependencias", as_index=False)["consumo_ajustado"].sum()
    df_kwh["facultad"] = df_kwh["id_dependencias"].map(NOMBRES_FACULTADES)
    df_kwh["superficie_m2"] = df_kwh["id_dependencias"].map(SUPERFICIES_CUBIERTAS)
    df_kwh = df_kwh.dropna(subset=["superficie_m2"])
    df_kwh = df_kwh[df_kwh["superficie_m2"] > 0]
    df_kwh["kwh_m2"] = df_kwh["consumo_ajustado"] / df_kwh["superficie_m2"]
    df_kwh = df_kwh.sort_values(by="kwh_m2", ascending=True)

    media_unlp = df_kwh["kwh_m2"].mean()

    fig_eff = px.bar(
        df_kwh,
        x="kwh_m2",
        y="facultad",
        orientation="h",
        category_orders={"facultad": df_kwh["facultad"].tolist()},
        title="Consumo Específico Eléctrico (kWh / m²) — Año 2025",
        labels={"kwh_m2": "kWh / m² cubierto", "facultad": "Facultad"},
        color_discrete_sequence=[AZUL_MARINO],
    )
    fig_eff.update_layout(showlegend=False)
    fig_eff.add_vline(
        x=media_unlp,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Media: {media_unlp:.2f} kWh/m²",
    )
    fig_eff = aplicar_fondo_negro(fig_eff)
    st.plotly_chart(fig_eff, use_container_width=True)
