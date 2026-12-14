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

_COLORES_BASE = [
    "#1F4E78", "#2E75B6", "#4A89AA", "#5B84B1", "#2B6CB0",
    "#3B6E8C", "#4C72B0", "#558B6E", "#6B8E7B", "#7A8B99",
    "#8C7A6B", "#9E7B56", "#7D6B7D", "#5C6BC0", "#4E79A7",
    "#6A7B76", "#8A6D62",
]

PALETA_FACULTADES = {
    nombre: _COLORES_BASE[idx % len(_COLORES_BASE)]
    for idx, nombre in enumerate(NOMBRES_FACULTADES.values())
}


def aplicar_estilo_minimalista() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background-color: #FAFAFA;
                color: #1E242B;
            }
            [data-testid="stSidebar"] {
                background-color: #F2F4F7;
                border-right: 1px solid #E1E6EC;
            }
            h1, h2, h3 {
                color: #1A202C;
                font-weight: 600;
                letter-spacing: -0.01em;
            }
            div[data-testid="stMetric"] {
                background-color: #FFFFFF;
                border: 1px solid #E5E9F0;
                border-radius: 6px;
                padding: 14px 16px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def estilizar_figura(fig, titulo: str, x_titulo: str, y_titulo: str):
    fig.update_layout(
        title=dict(text=titulo, font=dict(size=15, color="#1A202C")),
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="sans-serif", size=12, color="#2D3748"),
        margin=dict(t=48, b=40, l=16, r=16),
        legend=dict(
            title_text="",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(255,255,255,0.8)",
        ),
    )
    fig.update_xaxes(
        title_text=x_titulo,
        showgrid=True,
        gridcolor="#ECEFF4",
        linecolor="#CBD5E0",
        linewidth=1,
    )
    fig.update_yaxes(
        title_text=y_titulo,
        showgrid=False,
        linecolor="#CBD5E0",
        linewidth=1,
    )
    return fig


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


# ============================================================
# INTERFAZ PRINCIPAL
# ============================================================

aplicar_estilo_minimalista()

st.title("Consumo Energético — UNLP")
st.caption("Análisis comparativo de electricidad y gas (2019 y 2025).")

if "cache_version" not in st.session_state:
    st.session_state.cache_version = 0

if st.sidebar.button("Recargar CSV"):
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

with st.expander("Diagnóstico de tablas cargadas", expanded=False):
    for clave, df in mapeo.items():
        st.write(
            f"**{ARCHIVOS_CSV[clave]}** (`{clave}`): {df.shape[0]} filas × {df.shape[1]} columnas — "
            f"columnas: `{list(df.columns)}`"
        )

df_elec_raw = mapeo["consumo_electricidad"]
df_int_elec = mapeo["intermedia_electricidad"]
df_gas_raw = mapeo["consumo_gas"]
df_int_gas = mapeo["intermedia_gas"]

# --- Barra lateral ---
st.sidebar.title("Navegación")
opcion = st.sidebar.radio(
    "Vista",
    [
        "Inicio & KPIs",
        "Consumo Eléctrico",
        "Consumo de Gas",
        "Indicadores Eficiencia (m²)",
    ],
)

if opcion == "Inicio & KPIs":
    st.subheader("Estado General del Sistema")
    col1, col2, col3 = st.columns(3)
    col1.metric("Facultades Monitoreadas", "17")
    col2.metric("Fuentes Energéticas", "Electricidad y Gas")
    col3.metric("Período Comparativo", "2019 vs. 2025")
    st.info(
        "Seleccioná una vista en la barra lateral para consultar consumo eléctrico, "
        "consumo de gas o indicadores por superficie cubierta."
    )

elif opcion == "Consumo Eléctrico":
    st.subheader("Consumo Eléctrico Ajustado (2019 vs. 2025)")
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

    df_ambos = df_elec[df_elec["ano"].isin(ANIOS_OBJETIVO)].copy()
    if df_ambos.empty:
        st.warning(
            f"No hay datos eléctricos para {ANIOS_OBJETIVO}. "
            f"Años hallados: {sorted(df_elec['ano'].unique())}"
        )
        st.stop()

    df_agrupado = (
        df_ambos.groupby(["facultad", "ano"], as_index=False)["consumo_ajustado"]
        .sum()
    )
    orden_facultades = (
        df_agrupado.groupby("facultad")["consumo_ajustado"]
        .sum()
        .sort_values(ascending=True)
        .index.tolist()
    )
    df_agrupado["ano_str"] = df_agrupado["ano"].astype(str)

    fig_bar = px.bar(
        df_agrupado,
        x="consumo_ajustado",
        y="facultad",
        color="facultad",
        pattern_shape="ano_str",
        barmode="group",
        orientation="h",
        category_orders={"facultad": orden_facultades, "ano_str": ["2019", "2025"]},
        color_discrete_map=PALETA_FACULTADES,
        hover_data={"ano_str": True, "consumo_ajustado": ":,.2f"},
        labels={
            "consumo_ajustado": "Consumo Ajustado (kWh)",
            "facultad": "Facultad",
            "ano_str": "Año",
        },
    )
    fig_bar.update_traces(marker_line_width=0.5, marker_line_color="#FFFFFF")
    fig_bar = estilizar_figura(
        fig_bar,
        titulo="Consumo Eléctrico Ajustado por Facultad (2019 vs. 2025)",
        x_titulo="Consumo Ajustado (kWh)",
        y_titulo="",
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    st.divider()
    st.subheader("Evolución Mensual por Dependencia")

    facultades_disponibles = sorted(df_ambos["facultad"].dropna().unique())
    facultad_sel = st.selectbox(
        "Buscar y seleccionar dependencia:",
        options=facultades_disponibles,
        index=0,
    )

    df_fac = df_ambos[df_ambos["facultad"] == facultad_sel]
    if "mes" in df_fac.columns and (df_fac["mes"] > 0).any():
        df_mensual = (
            df_fac[df_fac["mes"] > 0]
            .groupby(["mes", "ano"], as_index=False)["consumo_ajustado"]
            .sum()
            .sort_values(by="mes")
        )
        df_mensual["ano_str"] = df_mensual["ano"].astype(str)
        color_fac = PALETA_FACULTADES.get(facultad_sel, "#1F4E78")

        fig_line = px.line(
            df_mensual,
            x="mes",
            y="consumo_ajustado",
            line_dash="ano_str",
            markers=True,
            color_discrete_sequence=[color_fac],
            labels={
                "consumo_ajustado": "Consumo Ajustado (kWh)",
                "mes": "Mes",
                "ano_str": "Año",
            },
        )
        fig_line.update_traces(line=dict(color=color_fac, width=2.5), marker=dict(color=color_fac, size=7))
        fig_line.update_xaxes(dtick=1)
        fig_line = estilizar_figura(
            fig_line,
            titulo=f"Evolución Mensual — {facultad_sel}",
            x_titulo="Mes",
            y_titulo="Consumo Ajustado (kWh)",
        )
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.caption(
            f"Los datos de {facultad_sel} corresponden a totales anuales consolidados (sin desagregación mensual)."
        )

elif opcion == "Consumo de Gas":
    st.subheader("Consumo de Gas Ajustado (2019 vs. 2025)")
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

    orden_gas = (
        df_comp.groupby("facultad")["consumo_ajustado"]
        .sum()
        .sort_values(ascending=True)
        .index.tolist()
    )
    df_comp["ano_label"] = df_comp["ano"].astype(str)

    fig_comp = px.bar(
        df_comp,
        x="consumo_ajustado",
        y="facultad",
        color="ano_label",
        barmode="group",
        orientation="h",
        category_orders={"facultad": orden_gas, "ano_label": ["2019", "2025"]},
        color_discrete_map={"2019": "#9BB7D4", "2025": "#1F4E78"},
        labels={
            "consumo_ajustado": "Consumo Ajustado (m³)",
            "facultad": "Facultad",
            "ano_label": "Año",
        },
    )
    fig_comp = estilizar_figura(
        fig_comp,
        titulo="Comparativa de Consumo de Gas Ajustado: 2019 vs. 2025",
        x_titulo="Consumo Ajustado (m³)",
        y_titulo="",
    )
    st.plotly_chart(fig_comp, use_container_width=True)

elif opcion == "Indicadores Eficiencia (m²)":
    st.subheader("Consumo Eléctrico Específico por m² Cubierto (2025)")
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
        color="facultad",
        orientation="h",
        category_orders={"facultad": df_kwh["facultad"].tolist()},
        color_discrete_map=PALETA_FACULTADES,
        labels={"kwh_m2": "kWh / m² cubierto", "facultad": "Facultad"},
    )
    fig_eff.add_vline(
        x=media_unlp,
        line_dash="dash",
        line_color="#C53030",
        annotation_text=f"Media: {media_unlp:.2f} kWh/m²",
    )
    fig_eff = estilizar_figura(
        fig_eff,
        titulo="Consumo Específico Eléctrico (kWh / m²) — Año 2025",
        x_titulo="kWh / m² cubierto",
        y_titulo="",
    )
    st.plotly_chart(fig_eff, use_container_width=True)
