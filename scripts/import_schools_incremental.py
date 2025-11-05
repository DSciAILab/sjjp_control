"""
SGJP Data Pipeline - Import Incremental ESCOLAS (v1.0)
Autor: Fernando Caravana
Data: 2025-11-05

Descrição:
- Lê o CSV online de escolas via Google Sheets
- Converte para Parquet incremental
- Gera hash de conteúdo para controle de versões
- Atualiza metadata.json com a versão ativa
"""

import pandas as pd
import hashlib
import json
from datetime import datetime
from pathlib import Path

# ==============================
# 1️⃣ Configurações
# ==============================
DATASET_NAME = "Escolas"
CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRAHhcNiBhJcGidwEw3xd3FT4nphX29_4Rl3mVrT8DbewyqFcNOHlI07DLDjF7hXPJT7hXWv5b94fXh/pub?gid=0&single=true&output=csv"
PARQUET_PATH = Path("data/parquet") / DATASET_NAME
LOG_FILE = Path("data/logs/import_log.txt")

PARQUET_PATH.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# ==============================
# 2️⃣ Funções utilitárias
# ==============================
def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {message}\n")
    print(message)

def generate_hash(df):
    df_bytes = df.to_csv(index=False).encode("utf-8")
    return hashlib.md5(df_bytes).hexdigest()

def load_metadata():
    meta_file = PARQUET_PATH / "metadata.json"
    if meta_file.exists():
        with open(meta_file, "r") as f:
            return json.load(f)
    return {"active_version": None, "versions": []}

# ==============================
# 3️⃣ Importação incremental
# ==============================
def import_incremental():
    log(f"🚀 Iniciando importação do dataset '{DATASET_NAME}'...")
    df_new = pd.read_csv(CSV_URL)
    log(f"📦 {len(df_new)} registros carregados do link público.")

    metadata = load_metadata()
    previous_version = metadata["active_version"]
    previous_hash = metadata["versions"][-1]["hash"] if metadata["versions"] else None

    df_hash = generate_hash(df_new)
    if df_hash == previous_hash:
        log("⚙️ Nenhuma alteração detectada. Versão mantida.")
        return

    version_tag = "v" + datetime.now().strftime("%Y%m%d_%H%M")
    parquet_file = PARQUET_PATH / f"{version_tag}.parquet"
    df_new.to_parquet(parquet_file, index=False)

    metadata["active_version"] = version_tag
    metadata["versions"].append({
        "version": version_tag,
        "timestamp": datetime.now().isoformat(),
        "hash": df_hash
    })

    with open(PARQUET_PATH / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=4)

    log(f"✅ Nova versão criada: {version_tag} ({len(df_new)} registros totais)")

# ==============================
# 4️⃣ Execução direta
# ==============================
if __name__ == "__main__":
    import_incremental()