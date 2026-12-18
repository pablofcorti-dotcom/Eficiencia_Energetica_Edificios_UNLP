import glob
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
ESTADOS_ORDEN = ["Malo", "Regular", "Bueno", "Muy bueno"]

ARCHIVOS_CSV = {
    "ocupacion": "00.Ocupacion.csv",
    "consumo_electricidad": "01.Consumo Electricidad.csv",
    "intermedia_electricidad": "01.Tabla Intermedia Electricidad.csv",
    "consumo_gas": "02.Consumo Gas.csv",
    "intermedia_gas": "02.Tabla Intermedia Gas.csv",
    "construcciones": "03.Construcciones.csv",
    "historial_construcciones": "03.Historial Construcciones.csv",
    "sedes": "SEDES.csv",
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
        .stApp, [data-testid="stSidebar"], [data-testid="stHeader"] {
            background-color: #0E1117 !important;
            color: #F0F6FC !important;
        }
        .stApp p, .stApp span, .stApp label, .stApp li,
        [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label,
        [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {
            color: #F0F6FC !important;
        }
        .stCaption, [data-testid="stCaptionContainer"] {
            color: #9BA3B0 !important;
        }
        [data-testid="stMetricLabel"] {
            color: #9BA3B0 !important;
        }
        [data-testid="stMetricValue"] {
            color: #F0F6FC !important;
        }
        [data-testid="stExpander"],
        [data-testid="stExpander"] details,
        [data-testid="stExpander"] summary {
            background-color: #161B22 !important;
            color: #F0F6FC !important;
            border-color: #262E3A !important;
        }
        [data-testid="stDataFrame"],
        [data-testid="stDataFrame"] div,
        [data-testid="stDataFrame"] span,
        [data-testid="stDataFrame"] th,
        [data-testid="stDataFrame"] td,
        [data-testid="stTable"],
        [data-testid="stTable"] th,
        [data-testid="stTable"] td,
        table, th, td {
            background-color: #161B22 !important;
            color: #F0F6FC !important;
            border-color: #262E3A !important;
        }
        [data-testid="stDataFrame"] th,
        [data-testid="stTable"] th,
        thead th {
            background-color: #1F2632 !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
        }
        .kpi-card {
            background-color: #161B22;
            border: 1px solid #262E3A;
            border-left: 3px solid #1F4E78;
            border-radius: 8px;
            padding: 14px 16px;
            margin-bottom: 10px;
        }
        .kpi-card-title {
            font-size: 0.95rem;
            font-weight: 600;
            color: #F0F6FC !important;
            margin-bottom: 4px;
        }
        .kpi-card-desc {
            font-size: 0.85rem;
            color: #9BA3B0 !important;
            line-height: 1.4;
        }
        .estado-box {
            background-color: #161B22;
            border: 1px solid #262E3A;
            border-top: 3px solid #1F4E78;
            border-radius: 8px;
            padding: 14px 12px;
            text-align: center;
            margin-bottom: 10px;
        }
        .estado-label {
            font-size: 0.95rem;
            font-weight: 600;
            color: #C9D1D9 !important;
            margin-bottom: 6px;
        }
        .estado-num {
            font-size: 1.75rem;
            font-weight: 700;
            color: #FFFFFF !important;
            line-height: 1.2;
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
                min-height: 300px;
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


def _leer_tabla_segura(path: str) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(path)

    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        for sep in (";", ",", "\t"):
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


def _normalizar_texto_clave(texto: str) -> str:
    t = _quitar_acentos(str(texto).lower().strip())
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


MAPA_NOMBRE_A_ID = {
    _normalizar_texto_clave(nombre): dep_id
    for dep_id, nombre in NOMBRES_FACULTADES.items()
}

REGLAS_PALABRAS_CLAVE: list[tuple[list[str], int]] = [
    (["arquitect", "urbanism", "fau"], 3001),
    (["bellas artes", "artes", "fda", "fba"], 3002),
    (["agrari", "forestal", "fcaif"], 3003),
    (["astronom", "geofis", "fcag"], 3004),
    (["economic", "fce"], 3005),
    (["exact", "fce"], 3006),
    (["juridic", "sociales", "derecho", "fcjs"], 3007),
    (["medic", "fcm"], 3008),
    (["natural", "museo", "fcnym"], 3009),
    (["veterinari", "fcv"], 3010),
    (["humanidad", "educacion", "fahce"], 3011),
    (["informatic", "info"], 3012),
    (["ingenier", "ing"], 3013),
    (["odontolog", "folp"], 3014),
    (["periodism", "comunicacion", "fpycs"], 3015),
    (["psicolog", "psi"], 3016),
    (["trabajo social", "fts"], 3017),
]


def _coincidir_id_por_texto(valor: str) -> float:
    norm = _normalizar_texto_clave(valor)
    if not norm or norm in ("nan", "none", "null"):
        return float("nan")
    if norm in MAPA_NOMBRE_A_ID:
        return float(MAPA_NOMBRE_A_ID[norm])
    for claves, dep_id in REGLAS_PALABRAS_CLAVE:
        if any(k in norm for k in claves):
            return float(dep_id)
    return float("nan")


def _normalizar_estado(valor: str) -> str | None:
    norm = _normalizar_texto_clave(valor)
    if not norm or norm in ("nan", "none", "null"):
        return None
    if "muy" in norm and "buen" in norm:
        return "Muy bueno"
    if "buen" in norm:
        return "Bueno"
    if "regular" in norm:
        return "Regular"
    if "mal" in norm:
        return "Malo"
    return None


def _normalizar_nombre_archivo(nombre: str) -> str:
    n = _quitar_acentos(nombre.lower().strip())
    n = re.sub(r"\.(csv|xlsx|xls)$", "", n)
    return re.sub(r"[^a-z0-9]+", "", n)


def _buscar_ruta_archivo(base_dir: str, nombre_objetivo: str, clave: str = "") -> str | None:
    ruta_directa = os.path.join(base_dir, nombre_objetivo)
    if os.path.isfile(ruta_directa):
        return ruta_directa

    objetivo_norm = _normalizar_nombre_archivo(nombre_objetivo)
    candidatos = [
        p
        for p in glob.glob(os.path.join(base_dir, "**", "*"), recursive=True)
        if os.path.isfile(p)
        and os.path.basename(p).lower() != os.path.basename(__file__).lower()
    ]

    for ruta in sorted(set(candidatos)):
        if _normalizar_nombre_archivo(os.path.basename(ruta)) == objetivo_norm:
            return ruta

    if clave == "sedes":
        for ruta in sorted(set(candidatos)):
            base_norm = _normalizar_nombre_archivo(os.path.basename(ruta))
            if "sede" in base_norm:
                return ruta

    if clave == "historial_construcciones":
        for ruta in sorted(set(candidatos)):
            base_norm = _normalizar_nombre_archivo(os.path.basename(ruta))
            if "historial" in base_norm and "construc" in base_norm:
                return ruta

    return None


@st.cache_data(show_spinner="Cargando CSV del repositorio...")
def cargar_csvs_locales() -> dict[str, pd.DataFrame]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    mapeo: dict[str, pd.DataFrame] = {}

    for clave, nombre_archivo in ARCHIVOS_CSV.items():
        ruta = _buscar_ruta_archivo(base_dir, nombre_archivo, clave=clave)
        if ruta and os.path.isfile(ruta):
            df = _normalizar_columnas(_leer_tabla_segura(ruta)).dropna(how="all")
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


def _resolver_id_dependencia(serie: pd.Series) -> pd.Series:
    num = a_numero(serie)
    mapeado = serie.astype(str).map(_coincidir_id_por_texto)
    return num.fillna(mapeado)


def _limpiar_clave_id(serie: pd.Series) -> pd.Series:
    s = serie.astype(str).str.strip()
    num = pd.to_numeric(s.str.replace(",", ".", regex=False), errors="coerce")
    return num.dropna().astype(int).astype(str).reindex(serie.index).fillna(s)


def _construir_vinculo_sedes_facultades(
    df_historial: pd.DataFrame | None,
    df_construcciones: pd.DataFrame | None = None,
    df_int_elec: pd.DataFrame | None = None,
    df_int_gas: pd.DataFrame | None = None,
) -> dict[str, set[int]]:
    """Devuelve {id_sede_str: {id_dependencias_en_3001_3017}}."""
    vinculos: dict[str, set[int]] = {}

    def _acumular(df: pd.DataFrame | None) -> None:
        if df is None or df.empty:
            return
        col_sede_id = _resolver_columna(
            df, ["idsedes", "idsede", "id_sedes", "id_sede", "sedeid"], subcadenas=["sede"]
        )
        col_dep = _resolver_columna(
            df,
            ["iddependencias", "iddependencia", "dependencia", "dependencias", "idfacultad", "facultad"],
            subcadenas=["dependenc"],
        )
        if not col_sede_id or not col_dep:
            return

        sedes_keys = _limpiar_clave_id(df[col_sede_id])
        deps_vals = _resolver_id_dependencia(df[col_dep])
        for s_key, d_val in zip(sedes_keys, deps_vals):
            if pd.isna(d_val):
                continue
            d_int = int(d_val)
            if not (3001 <= d_int <= 3017):
                continue
            s_txt = str(s_key).strip()
            if not s_txt or s_txt.lower() in ("nan", "none", "null"):
                continue
            vinculos.setdefault(s_txt, set()).add(d_int)

    _acumular(df_historial)
    if not vinculos:
        for aux in (df_construcciones, df_int_elec, df_int_gas):
            _acumular(aux)

    return vinculos


def _obtener_catalogo_sedes(
    df_sedes: pd.DataFrame | None,
    df_historial: pd.DataFrame | None = None,
    df_construcciones: pd.DataFrame | None = None,
    df_int_elec: pd.DataFrame | None = None,
    df_int_gas: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Devuelve solo las sedes vinculadas a facultades (3001–3017) con su dependencia."""
    if df_sedes is None or df_sedes.empty:
        return pd.DataFrame(columns=["Sede", "Facultad"])

    col_sede_id = _resolver_columna(
        df_sedes, ["idsedes", "idsede", "id_sedes", "id_sede", "id"], subcadenas=["sede"]
    ) or _resolver_columna(df_sedes, ["id"])
    col_sede_nom = _resolver_columna(
        df_sedes,
        ["sede", "sedes", "nombresede", "nombre_sede", "denominacion", "nombre", "descripcion"],
        subcadenas=["sede"],
    ) or _resolver_columna(
        df_sedes,
        ["sede", "sedes", "nombresede", "nombre_sede", "denominacion", "nombre", "descripcion"],
    )
    if not col_sede_nom:
        return pd.DataFrame(columns=["Sede", "Facultad"])

    vinculos = _construir_vinculo_sedes_facultades(
        df_historial, df_construcciones, df_int_elec, df_int_gas
    )

    col_dep_directa = _resolver_columna(
        df_sedes,
        ["iddependencias", "iddependencia", "dependencia", "dependencias", "idfacultad", "facultad"],
        subcadenas=["dependenc"],
    )

    registros: list[tuple[str, str]] = []
    sede_ids_serie = (
        _limpiar_clave_id(df_sedes[col_sede_id])
        if col_sede_id
        else pd.Series([""] * len(df_sedes), index=df_sedes.index)
    )
    deps_directas = (
        _resolver_id_dependencia(df_sedes[col_dep_directa])
        if col_dep_directa
        else pd.Series([float("nan")] * len(df_sedes), index=df_sedes.index)
    )

    for s_id, s_nom, d_dir in zip(sede_ids_serie, df_sedes[col_sede_nom], deps_directas):
        s_txt = str(s_nom).strip()
        if not s_txt or s_txt.lower() in ("nan", "none", "null", "-", "sin dato"):
            continue

        deps_asociadas: set[int] = set()
        s_id_txt = str(s_id).strip()
        if s_id_txt and s_id_txt in vinculos:
            deps_asociadas |= vinculos[s_id_txt]
        if pd.notna(d_dir) and 3001 <= int(d_dir) <= 3017:
            deps_asociadas.add(int(d_dir))

        if not deps_asociadas:
            continue

        fac_nombres = " / ".join(
            NOMBRES_FACULTADES[d] for d in sorted(deps_asociadas) if d in NOMBRES_FACULTADES
        )
        if fac_nombres:
            registros.append((s_txt, fac_nombres))

    if not registros:
        return pd.DataFrame(columns=["Sede", "Facultad"])

    df_cat = (
        pd.DataFrame(registros, columns=["Sede", "Facultad"])
        .drop_duplicates()
        .sort_values(by=["Facultad", "Sede"])
        .reset_index(drop=True)
    )
    return df_cat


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
    df_i["_dep_id"] = _resolver_id_dependencia(df_i[dep_i])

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


def _preparar_consumo_sedes_dependencia(
    df_consumo: pd.DataFrame,
    df_intermedia: pd.DataFrame,
    df_sedes: pd.DataFrame | None,
    col_consumo: str,
    col_medidor: str,
    df_historial: pd.DataFrame | None = None,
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

    if not med_c or not med_i or not dep_i or not cons_c:
        return pd.DataFrame()

    df_c["_medidor_clave"] = a_numero(df_c[med_c])
    df_i["_medidor_clave"] = a_numero(df_i[med_i])
    df_i["_dep_id"] = _resolver_id_dependencia(df_i[dep_i])

    cob_col = _resolver_columna(
        df_i,
        ["porcentajecobertura", "cobertura", "factor", "ponderacion"],
        subcadenas=["cobert"],
    )
    df_i["_factor"] = limpiar_cobertura(df_i[cob_col]) if cob_col else 1.0

    sede_i = _resolver_columna(df_i, ["idsedes", "idsede", "sede", "sedes", "nombresede"], subcadenas=["sede"])

    if df_sedes is not None and not df_sedes.empty:
        df_s = df_sedes.copy()
        sede_s_id = _resolver_columna(df_s, ["idsedes", "idsede", "id"], subcadenas=["sede"]) or _resolver_columna(df_s, ["id"])
        sede_s_nom = _resolver_columna(
            df_s,
            ["sede", "sedes", "nombresede", "nombre_sede", "denominacion", "nombre", "descripcion"],
            subcadenas=["sede"],
        ) or _resolver_columna(
            df_s,
            ["sede", "sedes", "nombresede", "nombre_sede", "denominacion", "nombre", "descripcion"],
        )
        dep_s = _resolver_columna(
            df_s,
            ["iddependencias", "iddependencia", "dependencia", "dependencias", "idfacultad", "facultad"],
            subcadenas=["dependenc"],
        )

        if sede_i and sede_s_id and sede_s_nom:
            mapa_id = dict(
                zip(
                    _limpiar_clave_id(df_s[sede_s_id]),
                    df_s[sede_s_nom].astype(str).str.strip(),
                )
            )
            df_i["sede"] = _limpiar_clave_id(df_i[sede_i]).map(mapa_id).fillna(df_i[sede_i].astype(str).str.strip())
        elif sede_i:
            df_i["sede"] = df_i[sede_i].astype(str).str.strip()
        elif dep_s and sede_s_nom:
            df_s["_dep_s"] = _resolver_id_dependencia(df_s[dep_s])
            sedes_agg = (
                df_s.dropna(subset=["_dep_s"])
                .groupby("_dep_s", as_index=False)[sede_s_nom]
                .agg(
                    lambda s: " / ".join(
                        sorted(
                            {
                                str(x).strip()
                                for x in s
                                if str(x).strip() and str(x).strip().lower() not in ("nan", "none", "null")
                            }
                        )
                    )
                )
                .rename(columns={sede_s_nom: "sede"})
            )
            df_i = df_i.merge(sedes_agg, left_on="_dep_id", right_on="_dep_s", how="left")
        elif df_historial is not None and not df_historial.empty and sede_s_id and sede_s_nom:
            col_h_sede = _resolver_columna(df_historial, ["idsedes", "idsede"], subcadenas=["sede"])
            col_h_dep = _resolver_columna(df_historial, ["iddependencias", "iddependencia"], subcadenas=["dependenc"])
            if col_h_sede and col_h_dep:
                mapa_nom = dict(zip(_limpiar_clave_id(df_s[sede_s_id]), df_s[sede_s_nom].astype(str).str.strip()))
                df_h = df_historial.copy()
                df_h["_dep_h"] = _resolver_id_dependencia(df_h[col_h_dep])
                df_h["sede"] = _limpiar_clave_id(df_h[col_h_sede]).map(mapa_nom)
                sedes_h = (
                    df_h.dropna(subset=["_dep_h", "sede"])
                    .groupby("_dep_h", as_index=False)["sede"]
                    .agg(lambda s: " / ".join(sorted({x.strip() for x in s if x.strip()})))
                )
                df_i = df_i.merge(sedes_h, left_on="_dep_id", right_on="_dep_h", how="left")
            else:
                return pd.DataFrame()
        else:
            return pd.DataFrame()
    elif sede_i:
        df_i["sede"] = df_i[sede_i].astype(str).str.strip()
    else:
        return pd.DataFrame()

    df_i["sede"] = df_i["sede"].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    df_i = df_i.dropna(subset=["_medidor_clave", "_dep_id", "sede"])

    df = df_c.merge(
        df_i[["_medidor_clave", "_dep_id", "sede", "_factor"]],
        on="_medidor_clave",
        how="inner",
    )
    df["id_dependencias"] = df["_dep_id"].astype(int)
    df = df[df["id_dependencias"].between(3001, 3017)].copy()
    df["facultad"] = df["id_dependencias"].map(NOMBRES_FACULTADES)

    if "ano" in df.columns:
        df["ano"] = a_numero(df["ano"])
        df = df.dropna(subset=["ano"])
        df["ano"] = df["ano"].astype(int)

    df["consumo_ajustado"] = a_numero(df[cons_c], default=0.0) * df["_factor"]
    return df


def _preparar_ocupacion(df_ocupacion: pd.DataFrame) -> pd.DataFrame:
    df_o = df_ocupacion.copy()
    dep_col = _resolver_columna(
        df_o,
        ["iddependencias", "iddependencia", "dependencia", "dependencias", "idfacultad", "facultad"],
        subcadenas=["dependenc"],
    )
    if not dep_col:
        return pd.DataFrame(
            columns=[
                "id_dependencias",
                "ano",
                "estudiantes_grado",
                "estudiantes_posgrado",
                "estudiantes_pregrado",
                "estudiantes_total",
                "trabajadores",
                "ocupacion_total",
            ]
        )

    anio_col = _resolver_columna(df_o, ["ano", "anio", "ao"])
    if anio_col:
        df_o["ano"] = a_numero(df_o[anio_col])
    else:
        fecha_ini_col = _resolver_columna(df_o, ["fechainicio", "fecha_inicio", "inicio"])
        fecha_fin_col = _resolver_columna(df_o, ["fechafin", "fecha_fin", "fin"])
        serie_fecha = pd.Series(pd.NaT, index=df_o.index)
        if fecha_ini_col:
            serie_fecha = pd.to_datetime(df_o[fecha_ini_col], dayfirst=True, errors="coerce")
        if fecha_fin_col:
            fechas_fin = pd.to_datetime(df_o[fecha_fin_col], dayfirst=True, errors="coerce")
            serie_fecha = serie_fecha.fillna(fechas_fin)
        df_o["ano"] = serie_fecha.dt.year

    df_o["id_dependencias"] = _resolver_id_dependencia(df_o[dep_col])
    df_o = df_o.dropna(subset=["id_dependencias", "ano"]).copy()
    df_o["id_dependencias"] = df_o["id_dependencias"].astype(int)
    df_o["ano"] = df_o["ano"].astype(int)
    df_o = df_o[df_o["id_dependencias"].between(3001, 3017)].copy()

    col_grado = _resolver_columna(df_o, ["estudiantesgrado", "grado"])
    col_posgrado = _resolver_columna(df_o, ["estudiantesposgrado", "posgrado"])
    col_pregrado = _resolver_columna(df_o, ["estudiantespregrado", "pregrado"])
    col_trab = _resolver_columna(df_o, ["trabajadores", "personal", "nodocentes", "docentes"])

    df_o["estudiantes_grado"] = a_numero(df_o[col_grado], default=0.0) if col_grado else 0.0
    df_o["estudiantes_posgrado"] = a_numero(df_o[col_posgrado], default=0.0) if col_posgrado else 0.0
    df_o["estudiantes_pregrado"] = a_numero(df_o[col_pregrado], default=0.0) if col_pregrado else 0.0
    df_o["trabajadores"] = a_numero(df_o[col_trab], default=0.0) if col_trab else 0.0

    df_o["estudiantes_total"] = (
        df_o["estudiantes_grado"]
        + df_o["estudiantes_posgrado"]
        + df_o["estudiantes_pregrado"]
    )
    df_o["ocupacion_total"] = df_o["estudiantes_total"] + df_o["trabajadores"]

    return df_o.groupby(["id_dependencias", "ano"], as_index=False)[
        [
            "estudiantes_grado",
            "estudiantes_posgrado",
            "estudiantes_pregrado",
            "estudiantes_total",
            "trabajadores",
            "ocupacion_total",
        ]
    ].sum()


def _preparar_construcciones(
    df_construcciones: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    df_c = df_construcciones.copy()
    dep_col = _resolver_columna(
        df_c,
        ["iddependencias", "iddependencia", "dependencia", "dependencias", "idfacultad", "facultad"],
        subcadenas=["dependenc"],
    )
    if not dep_col:
        return (
            pd.DataFrame(columns=["id_dependencias", "facultad", "cantidad_construcciones"]),
            pd.DataFrame(columns=["id_dependencias", "facultad", "estado_norm", "cantidad"]),
        )

    df_c["_dep_resuelto"] = _resolver_id_dependencia(df_c[dep_col])
    df_c = df_c.dropna(subset=["_dep_resuelto"]).copy()
    df_c["id_dependencias"] = df_c["_dep_resuelto"].astype(int)
    df_c = df_c[df_c["id_dependencias"].between(3001, 3017)].copy()

    col_cant = _resolver_columna(
        df_c,
        [
            "cantidadconstrucciones",
            "cantidad_construcciones",
            "cantconstrucciones",
            "construcciones",
            "cantidad",
        ],
    )
    if col_cant:
        df_c["_peso"] = a_numero(df_c[col_cant], default=1.0).fillna(1.0)
    else:
        df_c["_peso"] = 1.0

    res = (
        df_c.groupby("id_dependencias", as_index=False)["_peso"]
        .sum()
        .rename(columns={"_peso": "cantidad_construcciones"})
    )
    res["facultad"] = res["id_dependencias"].map(NOMBRES_FACULTADES)

    col_estado = _resolver_columna(df_c, ["estado", "estados"])
    if col_estado:
        df_c["estado_norm"] = df_c[col_estado].astype(str).map(_normalizar_estado)
        df_est = (
            df_c.dropna(subset=["estado_norm"])
            .groupby(["id_dependencias", "estado_norm"], as_index=False)["_peso"]
            .sum()
            .rename(columns={"_peso": "cantidad"})
        )
        df_est["facultad"] = df_est["id_dependencias"].map(NOMBRES_FACULTADES)
    else:
        df_est = pd.DataFrame(columns=["id_dependencias", "facultad", "estado_norm", "cantidad"])

    return res, df_est


def aplicar_estilo_grafico(fig, es_barras_horizontales: bool = False, altura: int | None = None):
    blanco = "#FFFFFF"
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0E1117",
        plot_bgcolor="#0E1117",
        font=dict(color=blanco),
        autosize=True,
        title=dict(
            y=0.96,
            x=0.0,
            xanchor="left",
            yanchor="top",
            font=dict(size=15, color=blanco),
        ),
        margin=dict(
            l=10,
            r=15,
            t=80,
            b=45,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.04,
            xanchor="left",
            x=0,
            font=dict(size=11, color=blanco),
            title=dict(font=dict(color=blanco)),
        ),
        xaxis=dict(
            color=blanco,
            tickfont=dict(color=blanco),
            title=dict(font=dict(color=blanco)),
            gridcolor="#262E3A",
            linecolor="#4B5563",
        ),
        yaxis=dict(
            color=blanco,
            tickfont=dict(color=blanco),
            title=dict(font=dict(color=blanco)),
            gridcolor="#262E3A",
            linecolor="#4B5563",
        ),
    )
    fig.update_annotations(font=dict(color=blanco))
    if altura is not None:
        fig.update_layout(height=altura)
    elif es_barras_horizontales:
        fig.update_layout(height=520)
    else:
        fig.update_layout(height=390)
    return fig


def _formatear_variacion(val_2019: float | None, val_2025: float | None) -> str | None:
    if val_2019 is None or val_2025 is None or val_2019 == 0:
        return None
    pct = ((val_2025 - val_2019) / val_2019) * 100
    return f"{pct:+.1f}% vs. 2019"


def render_vista_consumo(
    df_raw: pd.DataFrame,
    df_int: pd.DataFrame,
    col_consumo: str,
    col_medidor: str,
    titulo_seccion: str,
    unidad: str,
    etiqueta_sin_datos: str,
    excluir_2019_en_lineas: bool = False,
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
                title=f"Consumo por Facultad ({anios_txt})",
                labels={
                    "consumo_ajustado": f"Consumo ({unidad})",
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
                title=f"Consumo por Facultad ({anios_txt})",
                labels={
                    "consumo_ajustado": f"Consumo ({unidad})",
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

    anios_lineas_opciones = (
        [a for a in anios_disponibles if a != 2019]
        if excluir_2019_en_lineas
        else anios_disponibles
    )

    if "mes" in df_prep.columns and (df_prep["mes"] > 0).any() and anios_lineas_opciones:
        df_mes_base = df_prep[
            (df_prep["mes"] > 0) & (df_prep["ano"].isin(anios_lineas_opciones))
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
            etiqueta_anios = (
                "Selecciona el año para el consumo mensual:"
                if len(anios_lineas_opciones) == 1
                else "Selecciona uno o ambos años para comparar:"
            )
            anios_lineas_sel = st.multiselect(
                etiqueta_anios,
                options=anios_lineas_opciones,
                default=anios_lineas_opciones,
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
                    "consumo_ajustado": f"Consumo ({unidad})",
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
            "No hay datos mensuales disponibles para los años habilitados en este gráfico."
        )


# ============================================================
# INTERFAZ PRINCIPAL
# ============================================================

st.title("Gestión y Análisis de Consumo Energético — UNLP")
st.markdown("Dashboard conectado a los archivos CSV del repositorio en GitHub.")

mapeo = cargar_csvs_locales()

requeridos_base = [
    "consumo_electricidad",
    "intermedia_electricidad",
    "consumo_gas",
    "intermedia_gas",
]
faltantes_base = [k for k in requeridos_base if k not in mapeo]
if faltantes_base:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    archivos_repo = sorted(
        f for f in os.listdir(base_dir) if os.path.isfile(os.path.join(base_dir, f))
    )
    st.error(
        "Faltan los siguientes CSV en el repositorio: "
        + ", ".join(f"{ARCHIVOS_CSV[k]} ({k})" for k in faltantes_base)
    )
    st.write("Archivos detectados en la carpeta de la app:", archivos_repo)
    st.stop()

with st.expander("Diagnóstico: tablas cargadas desde el repositorio", expanded=False):
    for clave, df in mapeo.items():
        st.write(
            f"- {ARCHIVOS_CSV[clave]} ({clave}) — {df.shape[0]} filas x {df.shape[1]} columnas | "
            f"columnas: {list(df.columns)}"
        )
    if "ocupacion" not in mapeo:
        st.warning(f"Aún no se detectó {ARCHIVOS_CSV['ocupacion']} en el repositorio.")
    if "construcciones" not in mapeo:
        st.warning(f"Aún no se detectó {ARCHIVOS_CSV['construcciones']} en el repositorio.")
    if "historial_construcciones" not in mapeo:
        st.warning(f"Aún no se detectó {ARCHIVOS_CSV['historial_construcciones']} en el repositorio.")
    if "sedes" not in mapeo:
        st.warning(f"Aún no se detectó {ARCHIVOS_CSV['sedes']} en el repositorio.")

df_elec_raw = mapeo["consumo_electricidad"]
df_int_elec = mapeo["intermedia_electricidad"]
df_gas_raw = mapeo["consumo_gas"]
df_int_gas = mapeo["intermedia_gas"]
df_ocup_raw = mapeo.get("ocupacion")
df_const_raw = mapeo.get("construcciones")
df_hist_const_raw = mapeo.get("historial_construcciones")
df_sedes_raw = mapeo.get("sedes")

# --- Barra lateral ---
st.sidebar.title("Navegación")
opcion = st.sidebar.radio(
    "Selecciona una vista:",
    [
        "Datos Globales",
        "Consumo Eléctrico",
        "Consumo de Gas",
        "Indicadores Eficiencia (m²)",
        "Cantidad de Construcciones",
    ],
)

if opcion == "Datos Globales":
    st.subheader("Panorama General del Sistema")

    df_elec_ok = None
    df_gas_ok = None
    try:
        df_elec_ok = preparar_datos(
            df_elec_raw, df_int_elec, "consumo_electricidad", "id_medidor_electricidad"
        )
    except Exception:
        df_elec_ok = None

    try:
        df_gas_ok = preparar_datos(
            df_gas_raw, df_int_gas, "consumo_gas", "id_medidor_gas"
        )
    except Exception:
        df_gas_ok = None

    df_ocup_ok = (
        _preparar_ocupacion(df_ocup_raw)
        if df_ocup_raw is not None and not df_ocup_raw.empty
        else pd.DataFrame()
    )
    df_const_ok, _ = (
        _preparar_construcciones(df_const_raw)
        if df_const_raw is not None and not df_const_raw.empty
        else (pd.DataFrame(), pd.DataFrame())
    )
    df_sedes_cat = _obtener_catalogo_sedes(
        df_sedes_raw,
        df_hist_const_raw,
        df_const_raw,
        df_int_elec,
        df_int_gas,
    )
    cant_sedes = int(df_sedes_cat["Sede"].nunique()) if not df_sedes_cat.empty else 0

    sup_total = float(sum(SUPERFICIES_CUBIERTAS.values()))

    elec_2019 = (
        float(df_elec_ok[df_elec_ok["ano"] == 2019]["consumo_ajustado"].sum())
        if df_elec_ok is not None and not df_elec_ok.empty and 2019 in df_elec_ok["ano"].values
        else None
    )
    elec_2025 = (
        float(df_elec_ok[df_elec_ok["ano"] == 2025]["consumo_ajustado"].sum())
        if df_elec_ok is not None and not df_elec_ok.empty and 2025 in df_elec_ok["ano"].values
        else None
    )

    gas_2019 = (
        float(df_gas_ok[df_gas_ok["ano"] == 2019]["consumo_ajustado"].sum())
        if df_gas_ok is not None and not df_gas_ok.empty and 2019 in df_gas_ok["ano"].values
        else None
    )
    gas_2025 = (
        float(df_gas_ok[df_gas_ok["ano"] == 2025]["consumo_ajustado"].sum())
        if df_gas_ok is not None and not df_gas_ok.empty and 2025 in df_gas_ok["ano"].values
        else None
    )

    ocup_total_valor = None
    anios_ocup = sorted(df_ocup_ok["ano"].unique()) if not df_ocup_ok.empty else []
    anio_ocup_sel = None
    if anios_ocup:
        anio_ocup_sel = anios_ocup[-1]
        ocup_total_valor = float(
            df_ocup_ok[df_ocup_ok["ano"] == anio_ocup_sel]["ocupacion_total"].sum()
        )

    k1, k2, k3, k4 = st.columns(4)

    with k1:
        st.metric("Facultades Monitoreadas", "17", "Códigos 3001–3017")
        with st.expander("Ver listado de facultades", expanded=False):
            filas_fac = "".join(
                f"<tr><td style='padding:4px 8px;border-bottom:1px solid #262E3A;'>{cod}</td>"
                f"<td style='padding:4px 8px;border-bottom:1px solid #262E3A;'>{nombre}</td></tr>"
                for cod, nombre in NOMBRES_FACULTADES.items()
            )
            st.markdown(
                f"""
                <table style="width:100%;border-collapse:collapse;font-size:0.82rem;color:#F0F6FC;">
                    <thead>
                        <tr style="background-color:#1F2632;">
                            <th style="text-align:left;padding:6px 8px;">Código</th>
                            <th style="text-align:left;padding:6px 8px;">Facultad</th>
                        </tr>
                    </thead>
                    <tbody>{filas_fac}</tbody>
                </table>
                """,
                unsafe_allow_html=True,
            )

    with k2:
        st.metric(
            "Sedes",
            str(cant_sedes) if cant_sedes > 0 else "Sin datos",
            "Facultades 3001–3017" if cant_sedes > 0 else "Pendiente SEDES / Historial",
        )
        with st.expander("Ver sedes", expanded=False):
            if df_sedes_cat.empty:
                st.info("Subí SEDES.csv y 03.Historial Construcciones.csv para ver las sedes de las facultades.")
            else:
                filas_sedes = "".join(
                    f"<tr><td style='padding:4px 8px;border-bottom:1px solid #262E3A;'>{row['Sede']}</td>"
                    f"<td style='padding:4px 8px;border-bottom:1px solid #262E3A;'>{row['Facultad']}</td></tr>"
                    for _, row in df_sedes_cat.iterrows()
                )
                st.markdown(
                    f"""
                    <table style="width:100%;border-collapse:collapse;font-size:0.82rem;color:#F0F6FC;">
                        <thead>
                            <tr style="background-color:#1F2632;">
                                <th style="text-align:left;padding:6px 8px;">Sede</th>
                                <th style="text-align:left;padding:6px 8px;">Dependencia</th>
                            </tr>
                        </thead>
                        <tbody>{filas_sedes}</tbody>
                    </table>
                    """,
                    unsafe_allow_html=True,
                )

    with k3:
        st.metric("Superficie Cubierta Total", f"{sup_total:,.0f} m²", "Base institucional")
        with st.expander("Ver superficie por facultad", expanded=False):
            sup_ordenada = sorted(
                SUPERFICIES_CUBIERTAS.items(), key=lambda x: x[1], reverse=True
            )
            filas_sup = "".join(
                f"<tr><td style='padding:4px 8px;border-bottom:1px solid #262E3A;'>{NOMBRES_FACULTADES[cod]}</td>"
                f"<td style='padding:4px 8px;border-bottom:1px solid #262E3A;text-align:right;'>{sup:,.0f} m²</td></tr>"
                for cod, sup in sup_ordenada
            )
            st.markdown(
                f"""
                <table style="width:100%;border-collapse:collapse;font-size:0.82rem;color:#F0F6FC;">
                    <thead>
                        <tr style="background-color:#1F2632;">
                            <th style="text-align:left;padding:6px 8px;">Facultad</th>
                            <th style="text-align:right;padding:6px 8px;">Superficie</th>
                        </tr>
                    </thead>
                    <tbody>{filas_sup}</tbody>
                </table>
                """,
                unsafe_allow_html=True,
            )

    with k4:
        if ocup_total_valor is not None:
            st.metric(
                f"Ocupación ({anio_ocup_sel})",
                f"{ocup_total_valor:,.0f}",
                "Estudiantes + personal",
            )
        else:
            st.metric("Ocupación", "Sin datos", "00.Ocupacion.csv")

        with st.expander("Ver ocupación por dependencia", expanded=False):
            if df_ocup_ok.empty:
                st.info("Subí 00.Ocupacion.csv para ver la ocupación por dependencia.")
            else:
                anio_tabla_ocup = st.selectbox(
                    "Año de ocupación:",
                    options=anios_ocup,
                    index=len(anios_ocup) - 1,
                    key="global_ocup_anio",
                )
                df_ocup_tabla = df_ocup_ok[df_ocup_ok["ano"] == anio_tabla_ocup].copy()
                df_ocup_tabla["Facultad"] = df_ocup_tabla["id_dependencias"].map(NOMBRES_FACULTADES)
                df_ocup_tabla = df_ocup_tabla.sort_values(by="ocupacion_total", ascending=False)

                filas_ocup = "".join(
                    f"<tr><td style='padding:4px 8px;border-bottom:1px solid #262E3A;'>{row['Facultad']}</td>"
                    f"<td style='padding:4px 8px;border-bottom:1px solid #262E3A;text-align:right;'>{int(round(row['estudiantes_total'])):,}</td>"
                    f"<td style='padding:4px 8px;border-bottom:1px solid #262E3A;text-align:right;'>{int(round(row['trabajadores'])):,}</td>"
                    f"<td style='padding:4px 8px;border-bottom:1px solid #262E3A;text-align:right;font-weight:600;'>{int(round(row['ocupacion_total'])):,}</td></tr>"
                    for _, row in df_ocup_tabla.iterrows()
                )
                st.markdown(
                    f"""
                    <table style="width:100%;border-collapse:collapse;font-size:0.82rem;color:#F0F6FC;">
                        <thead>
                            <tr style="background-color:#1F2632;">
                                <th style="text-align:left;padding:6px 8px;">Facultad</th>
                                <th style="text-align:right;padding:6px 8px;">Estud.</th>
                                <th style="text-align:right;padding:6px 8px;">Trab.</th>
                                <th style="text-align:right;padding:6px 8px;">Total</th>
                            </tr>
                        </thead>
                        <tbody>{filas_ocup}</tbody>
                    </table>
                    """,
                    unsafe_allow_html=True,
                )

    st.write("")
    k5, k6 = st.columns(2)
    with k5:
        if elec_2025 is not None:
            st.metric(
                "Electricidad (2025)",
                f"{elec_2025:,.0f} kWh",
                _formatear_variacion(elec_2019, elec_2025),
            )
        elif elec_2019 is not None:
            st.metric("Electricidad (2019)", f"{elec_2019:,.0f} kWh")
        else:
            st.metric("Electricidad", "Sin datos")
    with k6:
        if gas_2025 is not None:
            st.metric(
                "Gas (2025)",
                f"{gas_2025:,.0f} m³",
                _formatear_variacion(gas_2019, gas_2025),
            )
        elif gas_2019 is not None:
            st.metric("Gas (2019)", f"{gas_2019:,.0f} m³")
        else:
            st.metric("Gas", "Sin datos")

    st.divider()
    st.subheader("Guías de Exploración")

    c_a, c_b = st.columns(2)
    with c_a:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-card-title">Consumo Eléctrico</div>
                <div class="kpi-card-desc">
                    Compará el consumo (kWh) por facultad y analizá la evolución mensual
                    seleccionando una o varias facultades y años.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c_b:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-card-title">Consumo de Gas</div>
                <div class="kpi-card-desc">
                    Evaluá el consumo (m³) entre 2019 y 2025 y explorá la serie mensual
                    disponible por dependencia.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    c_c, c_d = st.columns(2)
    with c_c:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-card-title">Indicadores Eficiencia (m²)</div>
                <div class="kpi-card-desc">
                    Consultá el consumo eléctrico por m² cubierto (kWh/m2) y por estudiante
                    por facultad.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c_d:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-card-title">Cantidad de Construcciones</div>
                <div class="kpi-card-desc">
                    Revisá cuántas construcciones registra cada dependencia (códigos 3001–3017),
                    el consumo por sede y el estado edilicio.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    estado_ocup = (
        f"Cargado ({', '.join(str(a) for a in sorted(df_ocup_ok['ano'].unique()))})"
        if not df_ocup_ok.empty
        else "Pendiente (00.Ocupacion.csv)"
    )
    estado_const = (
        f"Cargado ({int(df_const_ok['cantidad_construcciones'].sum())} construcciones)"
        if not df_const_ok.empty
        else "Pendiente (03.Construcciones.csv)"
    )
    estado_sedes = f"Cargado ({cant_sedes} sedes)" if cant_sedes > 0 else "Pendiente (SEDES.csv)"
    st.caption(
        f"Fuentes: Electricidad y Gas cargados · Ocupación: {estado_ocup} · Construcciones: {estado_const} · Sedes: {estado_sedes}."
    )

elif opcion == "Consumo Eléctrico":
    render_vista_consumo(
        df_raw=df_elec_raw,
        df_int=df_int_elec,
        col_consumo="consumo_electricidad",
        col_medidor="id_medidor_electricidad",
        titulo_seccion="Consumo Eléctrico",
        unidad="kWh",
        etiqueta_sin_datos="No se encontraron registros eléctricos para las facultades 3001–3017.",
        excluir_2019_en_lineas=False,
    )

elif opcion == "Consumo de Gas":
    render_vista_consumo(
        df_raw=df_gas_raw,
        df_int=df_int_gas,
        col_consumo="consumo_gas",
        col_medidor="id_medidor_gas",
        titulo_seccion="Consumo de Gas",
        unidad="m³",
        etiqueta_sin_datos="No se encontraron registros de gas para las facultades 3001–3017.",
        excluir_2019_en_lineas=True,
    )

elif opcion == "Indicadores Eficiencia (m²)":
    st.subheader("Consumo Eléctrico por m² Cubierto (kWh/m2)")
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

    anios_disponibles = sorted(a for a in df_elec["ano"].unique() if a in ANIOS_OBJETIVO)
    if not anios_disponibles:
        st.warning(
            f"No hay datos eléctricos para {ANIOS_OBJETIVO}. "
            f"Años hallados: {sorted(df_elec['ano'].unique())}"
        )
        st.stop()

    anios_ef_sel = st.multiselect(
        "Selecciona uno o ambos años para los indicadores de eficiencia:",
        options=anios_disponibles,
        default=anios_disponibles,
        key="eficiencia_anios",
    )

    if not anios_ef_sel:
        st.info("Seleccioná al menos un año para ver los indicadores de eficiencia.")
        st.stop()

    df_sel = df_elec[df_elec["ano"].isin(anios_ef_sel)]
    if df_sel.empty:
        st.warning("No hay datos eléctricos correspondientes a los años seleccionados.")
        st.stop()

    df_kwh = (
        df_sel.groupby(["id_dependencias", "ano"], as_index=False)["consumo_ajustado"]
        .sum()
    )
    df_kwh["facultad"] = df_kwh["id_dependencias"].map(NOMBRES_FACULTADES)
    df_kwh["superficie_m2"] = df_kwh["id_dependencias"].map(SUPERFICIES_CUBIERTAS)
    df_kwh = df_kwh.dropna(subset=["superficie_m2"])
    df_kwh = df_kwh[df_kwh["superficie_m2"] > 0].copy()
    df_kwh["kwh_m2"] = df_kwh["consumo_ajustado"] / df_kwh["superficie_m2"]
    df_kwh["ano_str"] = df_kwh["ano"].astype(str)

    orden_m2 = (
        df_kwh.groupby("facultad")["kwh_m2"]
        .mean()
        .sort_values(ascending=True)
        .index.tolist()
    )
    media_m2 = df_kwh["kwh_m2"].mean()
    anios_ef_txt = ", ".join(str(a) for a in sorted(anios_ef_sel))

    if len(anios_ef_sel) > 1:
        fig_eff = px.bar(
            df_kwh,
            x="kwh_m2",
            y="facultad",
            color="ano_str",
            barmode="group",
            orientation="h",
            category_orders={
                "facultad": orden_m2,
                "ano_str": [str(a) for a in sorted(anios_ef_sel)],
            },
            title=f"Consumo Eléctrico por m² Cubierto (kWh/m2) — {anios_ef_txt}",
            labels={
                "kwh_m2": "kWh / m² cubierto",
                "facultad": "Facultad",
                "ano_str": "Año",
            },
            color_discrete_sequence=[AZUL_MARINO, "#3B82C4"],
        )
        fig_eff.update_layout(showlegend=True)
    else:
        fig_eff = px.bar(
            df_kwh,
            x="kwh_m2",
            y="facultad",
            orientation="h",
            category_orders={"facultad": orden_m2},
            title=f"Consumo Eléctrico por m² Cubierto (kWh/m2) — {anios_ef_txt}",
            labels={"kwh_m2": "kWh / m² cubierto", "facultad": "Facultad"},
            color_discrete_sequence=[AZUL_MARINO],
        )
        fig_eff.update_layout(showlegend=False)

    fig_eff.add_vline(
        x=media_m2,
        line_dash="dash",
        line_color="#FF5555",
        annotation_text=f"Media: {media_m2:.2f} kWh/m²",
        annotation_font_color="#FFFFFF",
    )
    fig_eff = aplicar_estilo_grafico(fig_eff, es_barras_horizontales=True)
    st.plotly_chart(fig_eff, use_container_width=True)

    st.divider()
    st.subheader("Consumo Eléctrico Per Cápita (kWh / Estudiante)")

    if df_ocup_raw is None or df_ocup_raw.empty:
        st.info(
            f"Subí el archivo {ARCHIVOS_CSV['ocupacion']} al repositorio para calcular "
            "el consumo eléctrico por estudiante (kWh / Estudiante)."
        )
    else:
        df_ocup = _preparar_ocupacion(df_ocup_raw)
        df_per_cap = df_kwh.merge(df_ocup, on=["id_dependencias", "ano"], how="inner")
        df_per_cap = df_per_cap[df_per_cap["estudiantes_total"] > 0].copy()

        if df_per_cap.empty:
            st.warning(
                f"No se encontraron coincidencias válidas de estudiantes en {ARCHIVOS_CSV['ocupacion']} "
                f"para los años {anios_ef_txt} y facultades 3001–3017."
            )
        else:
            df_per_cap["kwh_estudiante"] = (
                df_per_cap["consumo_ajustado"] / df_per_cap["estudiantes_total"]
            )
            orden_est = (
                df_per_cap.groupby("facultad")["kwh_estudiante"]
                .mean()
                .sort_values(ascending=True)
                .index.tolist()
            )
            media_est = df_per_cap["kwh_estudiante"].mean()

            if len(anios_ef_sel) > 1:
                fig_cap = px.bar(
                    df_per_cap,
                    x="kwh_estudiante",
                    y="facultad",
                    color="ano_str",
                    barmode="group",
                    orientation="h",
                    category_orders={
                        "facultad": orden_est,
                        "ano_str": [str(a) for a in sorted(anios_ef_sel)],
                    },
                    title=f"Consumo Eléctrico Per Cápita (kWh / Estudiante) — {anios_ef_txt}",
                    labels={
                        "kwh_estudiante": "kWh / Estudiante",
                        "facultad": "Facultad",
                        "ano_str": "Año",
                    },
                    color_discrete_sequence=[AZUL_MARINO, "#3B82C4"],
                )
                fig_cap.update_layout(showlegend=True)
            else:
                fig_cap = px.bar(
                    df_per_cap,
                    x="kwh_estudiante",
                    y="facultad",
                    orientation="h",
                    category_orders={"facultad": orden_est},
                    title=f"Consumo Eléctrico Per Cápita (kWh / Estudiante) — {anios_ef_txt}",
                    labels={
                        "kwh_estudiante": "kWh / Estudiante",
                        "facultad": "Facultad",
                    },
                    color_discrete_sequence=[AZUL_MARINO],
                )
                fig_cap.update_layout(showlegend=False)

            fig_cap.add_vline(
                x=media_est,
                line_dash="dash",
                line_color="#FF5555",
                annotation_text=f"Media: {media_est:.2f} kWh/Estudiante",
                annotation_font_color="#FFFFFF",
            )
            fig_cap = aplicar_estilo_grafico(fig_cap, es_barras_horizontales=True)
            st.plotly_chart(fig_cap, use_container_width=True)

elif opcion == "Cantidad de Construcciones":
    st.subheader("Cantidad de Construcciones por Dependencia")

    if df_const_raw is None or df_const_raw.empty:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        archivos_detectados = sorted(
            os.path.relpath(p, base_dir)
            for p in glob.glob(os.path.join(base_dir, "**", "*"), recursive=True)
            if os.path.isfile(p)
        )
        st.info(
            f"No se encontró {ARCHIVOS_CSV['construcciones']} en el repositorio. "
            "Verificá que el nombre sea exactamente 03.Construcciones.csv."
        )
        st.caption(f"Archivos detectados en el directorio de la app: {archivos_detectados}")
    else:
        df_const, df_estados = _preparar_construcciones(df_const_raw)
        df_const = df_const.sort_values(by="cantidad_construcciones", ascending=True)

        if df_const.empty:
            st.warning(
                f"Se leyó {ARCHIVOS_CSV['construcciones']}, pero no hubo coincidencias válidas para las facultades 3001–3017."
            )
            st.caption(f"Columnas detectadas: {list(df_const_raw.columns)}")
        else:
            orden_const = df_const["facultad"].tolist()
            fig_const = px.bar(
                df_const,
                x="cantidad_construcciones",
                y="facultad",
                orientation="h",
                category_orders={"facultad": orden_const},
                title="Cantidad de Construcciones por Dependencia",
                labels={
                    "cantidad_construcciones": "Cantidad de Construcciones",
                    "facultad": "Facultad",
                },
                color_discrete_sequence=[AZUL_MARINO],
            )
            fig_const.update_layout(showlegend=False)
            fig_const = aplicar_estilo_grafico(fig_const, es_barras_horizontales=True)

            evento = st.plotly_chart(
                fig_const,
                use_container_width=True,
                on_select="rerun",
                selection_mode="points",
                key="grafico_construcciones",
            )

            facultad_seleccionada = orden_const[-1] if orden_const else None
            if evento and evento.selection and evento.selection.points:
                punto = evento.selection.points[0]
                if "y" in punto and punto["y"] in orden_const:
                    facultad_seleccionada = punto["y"]
                elif "pointIndex" in punto:
                    idx = int(punto["pointIndex"])
                    if 0 <= idx < len(orden_const):
                        facultad_seleccionada = orden_const[idx]

            st.divider()
            st.caption("Tocá una barra del diagrama para ver el consumo por sede y el estado edilicio:")

            if facultad_seleccionada:
                total_fac = float(
                    df_const[df_const["facultad"] == facultad_seleccionada][
                        "cantidad_construcciones"
                    ].sum()
                )
                st.markdown(
                    f"### {facultad_seleccionada} — Total: {int(round(total_fac))}"
                )

                col_e_sede, col_a_sede = st.columns([2, 1])
                with col_e_sede:
                    energia_sede = st.radio(
                        "Consumo por sede según energía:",
                        ["Electricidad (kWh)", "Gas (m³)"],
                        horizontal=True,
                        key=f"sede_energia_{facultad_seleccionada}",
                    )
                if energia_sede.startswith("Electricidad"):
                    df_sedes_cons = _preparar_consumo_sedes_dependencia(
                        df_elec_raw,
                        df_int_elec,
                        df_sedes_raw,
                        "consumo_electricidad",
                        "id_medidor_electricidad",
                        df_historial=df_hist_const_raw,
                    )
                    unidad_sede = "kWh"
                else:
                    df_sedes_cons = _preparar_consumo_sedes_dependencia(
                        df_gas_raw,
                        df_int_gas,
                        df_sedes_raw,
                        "consumo_gas",
                        "id_medidor_gas",
                        df_historial=df_hist_const_raw,
                    )
                    unidad_sede = "m³"

                if not df_sedes_cons.empty:
                    df_fac_sede = df_sedes_cons[df_sedes_cons["facultad"] == facultad_seleccionada].copy()
                    if "ano" in df_fac_sede.columns and not df_fac_sede["ano"].dropna().empty:
                        anios_s = sorted(a for a in df_fac_sede["ano"].unique() if a in ANIOS_OBJETIVO) or sorted(df_fac_sede["ano"].unique())
                        with col_a_sede:
                            anio_s = st.selectbox(
                                "Año:",
                                options=anios_s,
                                index=len(anios_s) - 1,
                                key=f"sede_anio_{facultad_seleccionada}_{energia_sede}",
                            )
                        df_fac_sede = df_fac_sede[df_fac_sede["ano"] == anio_s]

                    df_grp_sede = (
                        df_fac_sede.groupby("sede", as_index=False)["consumo_ajustado"]
                        .sum()
                        .sort_values(by="consumo_ajustado", ascending=True)
                    )
                    if not df_grp_sede.empty:
                        fig_sede = px.bar(
                            df_grp_sede,
                            x="consumo_ajustado",
                            y="sede",
                            orientation="h",
                            category_orders={"sede": df_grp_sede["sede"].tolist()},
                            title=f"Consumo por Sede — {facultad_seleccionada}",
                            labels={
                                "consumo_ajustado": f"Consumo ({unidad_sede})",
                                "sede": "Sede",
                            },
                            color_discrete_sequence=["#3B82C4"],
                        )
                        fig_sede.update_layout(showlegend=False)
                        fig_sede = aplicar_estilo_grafico(
                            fig_sede,
                            es_barras_horizontales=True,
                            altura=max(260, len(df_grp_sede) * 58 + 110),
                        )
                        st.plotly_chart(fig_sede, use_container_width=True)
                    else:
                        st.caption("Sin datos de consumo desagregado por sede para la selección actual.")
                else:
                    st.caption(
                        "Para graficar el consumo por sede, verificá que exista columna de sede en las tablas intermedias o en el CSV de sedes."
                    )

                df_fac_est = df_estados[df_estados["facultad"] == facultad_seleccionada]
                cols_est = st.columns(4)
                for col_ui, nombre_estado in zip(cols_est, ESTADOS_ORDEN):
                    cant_est = float(
                        df_fac_est[df_fac_est["estado_norm"] == nombre_estado][
                            "cantidad"
                        ].sum()
                    )
                    with col_ui:
                        st.markdown(
                            f"""
                            <div class="estado-box">
                                <div class="estado-label">{nombre_estado}</div>
                                <div class="estado-num">{int(round(cant_est))}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
