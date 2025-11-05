"""
SGJP Data Pipeline - Import Incremental (v1.2)
Autor: Fernando Caravana
Data: 2025-11-05

Descrição:
- Lê o CSV diretamente do link público do Google Sheets
- Converte para Parquet incremental
- Gera versão baseada em hash do conteúdo
- Atualiza metadata.json com a versão ativa
- StudentId tratado como string (pode conter letras)

Diferença da v1.1:
- Adicionada leitura online via URL (sem necessidade de arquivo local)
- Adicionado log de execução com data/hora
"""

import pandas as pd
import hashlib
import json
from datetime import datetime
from pathlib import Path

# ==============================
# 1️⃣ Configurações iniciais
# ==============================
DATASET_NAME = "Alunos"
CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSaoGwUnTkS9U7miFzCz1E4dhLHatckJtuD9trmM0lc00TwW7swNzymZny5S_8Nwo-Pnpn0IikfUrPP/pub?gid=0&single=true&output=csv"
PARQUET_PATH = Path("data/parquet") / DATASET_NAME
LOG_FILE = Path("data/logs/import_log.txt")

PARQUET_PATH.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# ==============================
# 2️⃣ Função de log
# ==============================
def log(message: str):
    """Registra mensagens no arquivo de log"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {message}\n")
    print(message)

# ==============================
# 3️⃣ Gera hash do DataFrame
# ==============================
def generate_hash(df: pd.DataFrame) -> str:
    df_bytes = df.to_csv(index=False).encode("utf-8")
    return hashlib.md5(df_bytes).hexdigest()

# ==============================
# 4️⃣ Carrega metadata existente
# ==============================
def load_metadata():
    meta_file = PARQUET_PATH / "metadata.json"
    if meta_file.exists():
        with open(meta_file, "r") as f:
            return json.load(f)
    return {"active_version": None, "versions": []}

# ==============================
# 5️⃣ Importação incremental via URL
# ==============================
def import_incremental():
    log(f"🚀 Iniciando importação do dataset '{DATASET_NAME}'...")

    # Lê CSV direto do Google Sheets
    df = pd.read_csv(CSV_URL, dtype={"StudentId": "string"})
    log(f"📦 {len(df)} registros carregados a partir do link público.")

    # Gera hash para identificar mudanças
    df_hash = generate_hash(df)
    metadata = load_metadata()
    previous_hash = metadata["versions"][-1]["hash"] if metadata["versions"] else None

    if df_hash == previous_hash:
        log("⚙️ Nenhuma alteração detectada. Versão mantida.")
        return

    version_tag = "v" + datetime.now().strftime("%Y%m%d_%H%M")
    parquet_file = PARQUET_PATH / f"{version_tag}.parquet"
    df.to_parquet(parquet_file, index=False)

    metadata["active_version"] = version_tag
    metadata["versions"].append({
        "version": version_tag,
        "timestamp": datetime.now().isoformat(),
        "hash": df_hash
    })

    with open(PARQUET_PATH / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=4)

    log(f"✅ Nova versão criada: {version_tag}")

# ==============================
# 6️⃣ Execução direta
# ==============================
if __name__ == "__main__":
    import_incremental()