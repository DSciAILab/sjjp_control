"""
SGJP Data Dashboard - Streamlit (v1.8)
Autor: Fernando Caravana
Data: 2025-11-05

Descrição:
- Lê automaticamente a versão mais recente dos datasets 'Alunos', 'Coaches', 'Classes', 'Leaves' e 'Escolas' em formato Parquet
- Exibe os dados em uma interface Streamlit
- Permite ao usuário selecionar colunas para visualizar
- Mostra a versão ativa e o total de registros
- Adiciona indicadores dinâmicos de total de alunos, meninos e meninas (Alunos)
- Adiciona indicadores de total de coaches, ativos e inativos (Coaches)
- Adiciona indicadores dinâmicos de total de classes, total de escolas únicas e total de ciclos (Classes)
- Adiciona indicadores dinâmicos de total de leaves, leaves ativas e leaves concluídas (Leaves)
- Adiciona indicadores dinâmicos de total de escolas, total de regiões e total de ciclos/clusters (Escolas)
- Adiciona barra de busca global para filtrar dados dinamicamente

Novidades v1.8:
- Inclusão do novo dataset 'Escolas' com indicadores específicos
- Busca global aprimorada com suporte a múltiplos parâmetros separados por vírgula (AND lógico sequencial)
- Indicadores e filtros reagem dinamicamente à busca aprimorada
- Exibe no rodapé a quantidade de registros filtrados em relação ao total
"""

import streamlit as st
import pandas as pd
import json
from pathlib import Path

# ==============================
# 1️⃣ Configurações gerais
# ==============================
st.set_page_config(
    page_title="SGJP Data Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_PATH = Path(__file__).resolve().parents[1]
DATASETS = {
    "Alunos": {
        "name": "Alunos",
        "parquet_path": BASE_PATH / "data" / "parquet" / "Alunos",
    },
    "Coaches": {
        "name": "Coaches",
        "parquet_path": BASE_PATH / "data" / "parquet" / "Coaches",
    },
    "Classes": {
        "name": "Classes",
        "parquet_path": BASE_PATH / "data" / "parquet" / "Classes",
    },
    "Leaves": {
        "name": "Leaves",
        "parquet_path": BASE_PATH / "data" / "parquet" / "Leaves",
    },
    "Escolas": {
        "name": "Escolas",
        "parquet_path": BASE_PATH / "data" / "parquet" / "Escolas",
    },
}

# ==============================
# 2️⃣ Funções utilitárias
# ==============================
def load_metadata(parquet_path):
    """Carrega o arquivo metadata.json do caminho especificado e retorna o dicionário"""
    meta_file = parquet_path / "metadata.json"
    if not meta_file.exists():
        st.error(f"❌ Arquivo metadata.json não encontrado em {parquet_path}.")
        st.stop()
    with open(meta_file, "r") as f:
        return json.load(f)

def load_latest_version(dataset_key):
    """Lê a versão ativa do dataset especificado ('Alunos', 'Coaches', 'Classes', 'Leaves' ou 'Escolas')"""
    parquet_path = DATASETS[dataset_key]["parquet_path"]
    metadata = load_metadata(parquet_path)
    active_version = metadata.get("active_version")
    if not active_version:
        st.warning("Nenhuma versão ativa encontrada.")
        st.stop()
    parquet_file = parquet_path / f"{active_version}.parquet"
    if not parquet_file.exists():
        st.error(f"Arquivo Parquet {active_version} não encontrado em {parquet_path}.")
        st.stop()
    df = pd.read_parquet(parquet_file)
    return df, active_version

def multi_term_search(df, search_input):
    """
    Realiza busca global com múltiplos termos separados por vírgula (AND lógico sequencial).
    Retorna dataframe filtrado contendo todos os termos em qualquer coluna, aplicando refinamento da esquerda para a direita.
    """
    terms = [term.strip() for term in search_input.split(",") if term.strip()]
    if not terms:
        return df
    filtered_df = df
    for term in terms:
        # Converte todas as colunas para string para evitar erros de dtype
        str_df = filtered_df.astype(str)
        mask = str_df.apply(lambda row: row.str.contains(term, case=False, na=False)).any(axis=1)
        filtered_df = filtered_df[mask]
    return filtered_df

# ==============================
# 3️⃣ Sidebar
# ==============================
st.sidebar.title("📊 SGJP Data Dashboard")
st.sidebar.markdown("---")
st.sidebar.write("Versão: **v1.8**")
dataset_option = st.sidebar.radio(
    "Selecione o dataset:",
    options=["Alunos", "Coaches", "Classes", "Leaves", "🏫 Escolas"],
    index=0,
    format_func=lambda x: x if x != "🏫 Escolas" else "Escolas"
)
st.sidebar.markdown("---")
if dataset_option == "Alunos":
    st.sidebar.info("Visualização da versão mais recente disponível do dataset de alunos.")
elif dataset_option == "Coaches":
    st.sidebar.info("Visualização da versão mais recente disponível do dataset de coaches.")
elif dataset_option == "Classes":
    st.sidebar.info("Visualização da versão mais recente disponível do dataset de classes.")
elif dataset_option == "Leaves":
    st.sidebar.info("Visualização da versão mais recente disponível do dataset de leaves.")
else:
    st.sidebar.info("Visualização da versão mais recente disponível do dataset de escolas.")

# ==============================
# 4️⃣ Corpo principal
# ==============================
if dataset_option == "Alunos":
    st.title("🎓 Alunos - Base de Dados Mais Recente")
    st.caption("Visualizando os dados incrementais mais recentes (Parquet).")

    # Carrega o dataset
    df, version = load_latest_version("Alunos")

    # Seletor de colunas
    columns_selected = st.multiselect(
        "🧩 Selecione as colunas para visualizar:",
        options=df.columns.tolist(),
        default=df.columns.tolist(),
        key="alunos_cols"
    )

    # Filtra dataframe conforme colunas selecionadas para indicadores
    df_selected = df[columns_selected]

    # Barra de busca global
    search_query = st.text_input("🔍 Busca global (múltiplos termos separados por vírgula):").strip()

    if search_query:
        df_filtered = multi_term_search(df_selected, search_query)
    else:
        df_filtered = df_selected

    # Indicadores dinâmicos no topo, baseados no dataframe filtrado
    total_alunos = len(df_filtered)
    total_meninos = 0
    total_meninas = 0

    if 'Gender' in df_filtered.columns:
        total_meninos = df_filtered['Gender'].str.lower().eq('male').sum()
        total_meninas = df_filtered['Gender'].str.lower().eq('female').sum()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Alunos", f"{total_alunos:,}")
    col2.metric("Meninos", f"{total_meninos:,}")
    col3.metric("Meninas", f"{total_meninas:,}")

    # Exibe informações gerais
    st.success(f"✅ Versão ativa: **{version}**")
    st.write(f"**Total de registros:** {len(df):,}")

    # Exibe dataframe filtrado
    st.dataframe(df_filtered, use_container_width=True)

elif dataset_option == "Coaches":
    st.title("🥋 Coaches - Base de Dados Mais Recente")
    st.caption("Visualizando os dados incrementais mais recentes (Parquet).")

    # Carrega o dataset
    df, version = load_latest_version("Coaches")

    # Seletor de colunas
    columns_selected = st.multiselect(
        "🧩 Selecione as colunas para visualizar:",
        options=df.columns.tolist(),
        default=df.columns.tolist(),
        key="coaches_cols"
    )

    # Filtra dataframe conforme colunas selecionadas para indicadores
    df_selected = df[columns_selected]

    # Barra de busca global
    search_query = st.text_input("🔍 Busca global (múltiplos termos separados por vírgula):").strip()

    if search_query:
        df_filtered = multi_term_search(df_selected, search_query)
    else:
        df_filtered = df_selected

    # Indicadores dinâmicos para Coaches baseados no dataframe filtrado
    total_coaches = len(df_filtered)
    total_ativos = 0
    total_inativos = 0
    if 'Status' in df_filtered.columns:
        total_ativos = df_filtered['Status'].str.lower().eq('ativo').sum()
        total_inativos = df_filtered['Status'].str.lower().eq('inativo').sum()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Coaches", f"{total_coaches:,}")
    col2.metric("Ativos", f"{total_ativos:,}")
    col3.metric("Inativos", f"{total_inativos:,}")

    # Exibe informações gerais
    st.success(f"✅ Versão ativa: **{version}**")
    st.write(f"**Total de registros:** {len(df):,}")

    # Exibe dataframe filtrado
    st.dataframe(df_filtered, use_container_width=True)

elif dataset_option == "Classes":
    st.title("📚 Classes - Base de Dados Mais Recente")
    st.caption("Visualizando os dados incrementais mais recentes (Parquet).")

    # Carrega o dataset
    df, version = load_latest_version("Classes")

    # Seletor de colunas
    columns_selected = st.multiselect(
        "🧩 Selecione as colunas para visualizar:",
        options=df.columns.tolist(),
        default=df.columns.tolist(),
        key="classes_cols"
    )

    # Filtra dataframe conforme colunas selecionadas para indicadores
    df_selected = df[columns_selected]

    # Barra de busca global
    search_query = st.text_input("🔍 Busca global (múltiplos termos separados por vírgula):").strip()

    if search_query:
        df_filtered = multi_term_search(df_selected, search_query)
    else:
        df_filtered = df_selected

    # Indicadores dinâmicos para Classes baseados no dataframe filtrado
    total_classes = len(df_filtered)
    total_escolas_unicas = 0
    total_ciclos = 0

    if 'SchoolName' in df_filtered.columns:
        total_escolas_unicas = df_filtered['SchoolName'].nunique()
    if 'Cycle' in df_filtered.columns:
        total_ciclos = df_filtered['Cycle'].nunique()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Classes", f"{total_classes:,}")
    col2.metric("Escolas Únicas", f"{total_escolas_unicas:,}")
    col3.metric("Ciclos", f"{total_ciclos:,}")

    # Exibe informações gerais
    st.success(f"✅ Versão ativa: **{version}**")
    st.write(f"**Total de registros:** {len(df):,}")

    # Exibe dataframe filtrado
    st.dataframe(df_filtered, use_container_width=True)

elif dataset_option == "Leaves":
    st.title("🗓️ Leaves - Base de Dados Mais Recente")
    st.caption("Visualizando os dados incrementais mais recentes (Parquet).")

    # Carrega o dataset
    df, version = load_latest_version("Leaves")

    # Seletor de colunas
    columns_selected = st.multiselect(
        "🧩 Selecione as colunas para visualizar:",
        options=df.columns.tolist(),
        default=df.columns.tolist(),
        key="leaves_cols"
    )

    # Filtra dataframe conforme colunas selecionadas para indicadores
    df_selected = df[columns_selected]

    # Barra de busca global
    search_query = st.text_input("🔍 Busca global (múltiplos termos separados por vírgula):").strip()

    if search_query:
        df_filtered = multi_term_search(df_selected, search_query)
    else:
        df_filtered = df_selected

    # Indicadores dinâmicos para Leaves baseados no dataframe filtrado
    total_leaves = len(df_filtered)
    total_pendentes = 0
    total_aprovadas_concluidas = 0

    if 'Status' in df_filtered.columns:
        status_lower = df_filtered['Status'].str.lower()
        total_pendentes = status_lower.str.contains('pending').sum()
        total_aprovadas_concluidas = status_lower.str.contains('approved|completed|concluída').sum()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Leaves", f"{total_leaves:,}")
    col2.metric("Leaves Pendentes", f"{total_pendentes:,}")
    col3.metric("Leaves Aprovadas/Concluídas", f"{total_aprovadas_concluidas:,}")

    # Exibe informações gerais
    st.success(f"✅ Versão ativa: **{version}**")
    st.write(f"**Total de registros:** {len(df):,}")

    # Exibe dataframe filtrado
    st.dataframe(df_filtered, use_container_width=True)

elif dataset_option == "🏫 Escolas":
    st.title("🏫 Escolas - Base de Dados Mais Recente")
    st.caption("Visualizando os dados incrementais mais recentes (Parquet).")

    # Carrega o dataset
    df, version = load_latest_version("Escolas")

    # Seletor de colunas
    columns_selected = st.multiselect(
        "🧩 Selecione as colunas para visualizar:",
        options=df.columns.tolist(),
        default=df.columns.tolist(),
        key="escolas_cols"
    )

    # Filtra dataframe conforme colunas selecionadas para indicadores
    df_selected = df[columns_selected]

    # Barra de busca global
    search_query = st.text_input("🔍 Busca global (múltiplos termos separados por vírgula):").strip()

    if search_query:
        df_filtered = multi_term_search(df_selected, search_query)
    else:
        df_filtered = df_selected

    # Indicadores dinâmicos para Escolas baseados no dataframe filtrado
    total_escolas = len(df_filtered)
    total_regioes = 0
    total_ciclos_clusters = 0

    if 'Region' in df_filtered.columns:
        total_regioes = df_filtered['Region'].nunique()
    if 'Cycle' in df_filtered.columns:
        total_ciclos_clusters = df_filtered['Cycle'].nunique()
    elif 'Cluster' in df_filtered.columns:
        total_ciclos_clusters = df_filtered['Cluster'].nunique()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Escolas", f"{total_escolas:,}")
    col2.metric("Total de Regiões", f"{total_regioes:,}")
    col3.metric("Total de Ciclos/Clusters", f"{total_ciclos_clusters:,}")

    # Exibe informações gerais
    st.success(f"✅ Versão ativa: **{version}**")
    st.write(f"**Total de registros:** {len(df):,}")

    # Exibe dataframe filtrado
    st.dataframe(df_filtered, use_container_width=True)

# Rodapé
st.markdown("---")
if dataset_option in ["Alunos", "Coaches", "Classes", "Leaves", "🏫 Escolas"]:
    total_records = len(df)
    filtered_records = len(df_filtered)
else:
    total_records = 0
    filtered_records = 0

st.caption(f"Exibindo {filtered_records:,} de {total_records:,} registros filtrados.")
st.caption("SGJP Data Pipeline © 2025 - Desenvolvido por Fernando Caravana")