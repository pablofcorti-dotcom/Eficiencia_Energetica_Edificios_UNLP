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

st.markdown(
    """
    <style>
        .stApp, [data-testid="stSidebar"] {
            background-color: #0E1117;
            color: #FAFAFA;
        }
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
        }
        @media (max-width: 768px) {
            .block-container {
                padding-top: 1rem;
                padding-bottom: 1.5rem;
                padding-left: 0.75rem;
                padding-right: 0.75rem;
            }
            h1 {
                font-size: 1.55rem !important;
                line-height: 1.25 !important;
            }
            h2, h3, .stSubheader {
                font-size: 1.15rem !important;
                line-height: 1.3 !important;
            }
            [data-testid="stMetricValue"] {
                font-size: 1.35rem !important;
            }
            .stPlotlyChart {
                min-height: 320px;
            }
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


def aplicar_estilo_grafico(fig, es_barras_horizontales: bool = False):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0E1117",
        plot_bgcolor="#0E1117",
        autosize=True,
        margin=dict(
            l=10,
            r=15,
            t=55,
            b=45,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=11),
        ),
    )
    if es_barras_horizontales:
        fig.update_layout(height=520)
    else:
        fig.update_layout(height=380)
    return fig


def render_vista_consumo(
    df_raw: pd.DataFrame,
    df_int: pd.DataFrame,
    col_consumo: str,
    col_medidor: str,
    titulo_seccion: str,
    unidad: str,
    etiqueta_sin_datos: str,
):
    st.subheader(titulo_seccion)
    try:
        df_prep = preparar_datos(
            df_raw,
            df_int,
            col_consumo=col_consumo,
            col_medidor=col_medidor,
        )
    except KeyError as e:
        st.error(str(e))
        st.stop()

    if df_prep.empty:
        st.warning(etiqueta_sin_datos)
        st.stop()

    anios_disponibles = sorted(a for a in df_prep["ano"].unique() if a in ANIOS_OBJETIVO)
    if not anios_disponibles:
        st.warning(
            f"No hay datos para {ANIOS_OBJETIVO}. "
            f"Años hallados: {sorted(df_prep['ano'].unique())}"
        )
        st.stop()

    anios_barras_sel = st.multiselect(
        "Selecciona uno o más años para el diagrama de barras:",
        options=anios_disponibles,
        default=anios_disponibles,
        key=f"barras_anios_{col_consumo}",
    )

    if anios_barras_sel:
        df_barras = df_prep[df_prep["ano"].isin(anios_barras_sel)].copy()
        df_agrupado = (
            df_barras.groupby(["facultad", "ano"], as_index=False)["consumo_ajustado"]
            .sum()
        )
        orden_facultades = (
            df_agrupado.groupby("facultad")["consumo_ajustado"]
            .sum()
            .sort_values(ascending=True)
            .index.tolist()
        )
        df_agrupado["ano_str"] = df_agrupado["ano"].astype(str)
        anios_txt = ", ".join(str(a) for a in sorted(anios_barras_sel))

        if len(anios_barras_sel) > 1:
            fig_bar = px.bar(
                df_agrupado,
                x="consumo_ajustado",
                y="facultad",
                color="ano_str",
                barmode="group",
                orientation="h",
                category_orders={
                    "facultad": orden_facultades,
                    "ano_str": [str(a) for a in sorted(anios_barras_sel)],
                },
                title=f"Consumo Ajustado por Facultad ({anios_txt})",
                labels={
                    "consumo_ajustado": f"Consumo Ajustado ({unidad})",
                    "facultad": "Facultad",
                    "ano_str": "Año",
                },
                color_discrete_sequence=[AZUL_MARINO, "#3B82C4"],
            )
            fig_bar.update_layout(showlegend=True)
        else:
            fig_bar = px.bar(
                df_agrupado,
                x="consumo_ajustado",
                y="facultad",
                orientation="h",
                category_orders={"facultad": orden_facultades},
                title=f"Consumo Ajustado por Facultad ({anios_txt})",
                labels={
                    "consumo_ajustado": f"Consumo Ajustado ({unidad})",
                    "facultad": "Facultad",
                },
                color_discrete_sequence=[AZUL_MARINO],
            )
            fig_bar.update_layout(showlegend=False)

        fig_bar = aplicar_estilo_grafico(fig_bar, es_barras_horizontales=True)
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("Seleccioná al menos un año para mostrar el diagrama de barras.")

    st.divider()

    if "mes" in df_prep.columns and (df_prep["mes"] > 0).any():
        df_mes_base = df_prep[
            (df_prep["mes"] > 0) & (df_prep["ano"].isin(anios_disponibles))
        ]
        facultades_mes = sorted(df_mes_base["facultad"].dropna().unique())

        col_f, col_a = st.columns([2, 1])
        with col_f:
            facultades_sel = st.multiselect(
                "Selecciona una o varias facultades para el consumo mensual:",
                options=facultades_mes,
                default=[facultades_mes[0]] if facultades_mes else [],
                key=f"lineas_fac_{col_consumo}",
            )
        with col_a:
            anios_lineas_sel = st.multiselect(
                "Selecciona uno o ambos años para comparar:",
                options=anios_disponibles,
                default=anios_disponibles,
                key=f"lineas_anios_{col_consumo}",
            )

        if facultades_sel and anios_lineas_sel:
            df_mensual = (
                df_mes_base[
                    (df_mes_base["facultad"].isin(facultades_sel))
                    & (df_mes_base["ano"].isin(anios_lineas_sel))
                ]
                .groupby(["mes", "facultad", "ano"], as_index=False)["consumo_ajustado"]
                .sum()
                .sort_values(by=["mes", "facultad", "ano"])
            )
            df_mensual["serie"] = (
                df_mensual["facultad"] + " (" + df_mensual["ano"].astype(str) + ")"
            )
            anios_lineas_txt = ", ".join(str(a) for a in sorted(anios_lineas_sel))

            fig_line = px.line(
                df_mensual,
                x="mes",
                y="consumo_ajustado",
                color="serie",
                markers=True,
                title=f"Evolución Mensual del Consumo ({anios_lineas_txt})",
                labels={
                    "consumo_ajustado": f"Consumo Ajustado ({unidad})",
                    "mes": "Mes",
                    "serie": "Facultad / Año",
                },
            )
            fig_line.update_xaxes(dtick=1)
            fig_line = aplicar_estilo_grafico(fig_line, es_barras_horizontales=False)
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.info(
                "Seleccioná al menos una facultad y un año para visualizar la evolución mensual."
            )
    else:
        st.caption(
            "ℹ️ Los datos corresponden a totales anuales consolidados (Mes = 0)."
        )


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
    render_vista_consumo(
        df_raw=df_elec_raw,
        df_int=df_int_elec,
        col_consumo="consumo_electricidad",
        col_medidor="id_medidor_electricidad",
        titulo_seccion="⚡ Consumo Eléctrico Ajustado",
        unidad="kWh",
        etiqueta_sin_datos="No se encontraron registros eléctricos para las facultades 3001–3017.",
    )

elif opcion == "Consumo de Gas":
    render_vista_consumo(
        df_raw=df_gas_raw,
        df_int=df_int_gas,
        col_consumo="consumo_gas",
        col_medidor="id_medidor_gas",
        titulo_seccion="🔥 Consumo de Gas Ajustado",
        unidad="m³",
        etiqueta_sin_datos="No se encontraron registros de gas para las facultades 3001–3017.",
    )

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
    fig_eff = aplicar_estilo_grafico(fig_eff, es_barras_horizontales=True)
    st.plotly_chart(fig_eff, use_container_width=True)
