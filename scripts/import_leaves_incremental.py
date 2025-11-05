"""
SGJP Data Pipeline - Import Incremental LEAVES (v1.0)
Autor: Fernando Caravana
Data: 2025-11-05

Descrição:
- Lê o CSV online das folhas de ausência (Leaves) via Google Sheets
- Converte para Parquet incremental
- Gera versão baseada em hash do conteúdo
- Atualiza metadata.json com a versão ativa
"""

import pandas as pd
import hashlib
import json
from datetime import datetime
from pathlib import Path

# ==============================
# 1️⃣ Configurações gerais
# ==============================
DATASET_NAME = "Leaves"
CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQONakObEyEHzt82rwDepoYTqlD9xv2XaMv25-6Ot9qXcgu30LqQMki_mF3RfcyMc1cnZvw5tfkY8qJ/pub?gid=0&single=true&output=csv"
PARQUET_PATH = Path("data/parquet") / DATASET_NAME
LOG_FILE = Path("data/logs/import_log.txt")

PARQUET_PATH.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# ==============================
# 2️⃣ Função de log
# ==============================
def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {message}\n")
    print(message)

# ==============================
# 3️⃣ Função de hash
# ==============================
def generate_hash(df):
    df_bytes = df.to_csv(index=False).encode("utf-8")
    return hashlib.md5(df_bytes).hexdigest()

# ==============================
# 4️⃣ Carrega metadados
# ==============================
def load_metadata():
    meta_file = PARQUET_PATH / "metadata.json"
    if meta_file.exists():
        with open(meta_file, "r") as f:
            return json.load(f)
    return {"active_version": None, "versions": []}

# ==============================
# 5️⃣ Importação incremental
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
# 6️⃣ Execução direta
# ==============================
if __name__ == "__main__":
    import_incremental()