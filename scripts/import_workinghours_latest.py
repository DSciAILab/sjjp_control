"""
SGJP Data Pipeline - Import Latest WORKING HOURS (v1.0)
Autor: Fernando Caravana
Data: 2025-11-05

Descrição:
- Lê o CSV público de horas trabalhadas dos coaches via Google Sheets
- Substitui o arquivo Parquet existente (sem versionamento incremental)
- Atualiza metadata.json apenas com a data da última atualização
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path

# ==============================
# 1️⃣ Configurações
# ==============================
DATASET_NAME = "WorkingHours"
CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vSLhj6JfODIanHWN95rFb3geuUwyYfsMi87dFLy5IGcgFRuMSzVNyCRKx9FuV5fmWc5OXwADgVb2eP3/pub?gid=632604229&single=true&output=csv"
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

# ==============================
# 3️⃣ Importação simples
# ==============================
def import_latest():
    log(f"🚀 Iniciando atualização do dataset '{DATASET_NAME}'...")
    df = pd.read_csv(CSV_URL)
    log(f"📦 {len(df)} registros carregados do link público.")

    parquet_file = PARQUET_PATH / "latest.parquet"
    df.to_parquet(parquet_file, index=False)

    metadata = {
        "last_update": datetime.now().isoformat(),
        "total_records": len(df),
        "source": CSV_URL
    }
    with open(PARQUET_PATH / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=4)

    log(f"✅ Dataset atualizado com sucesso ({len(df)} registros salvos em {parquet_file})")

# ==============================
# 4️⃣ Execução direta
# ==============================
if __name__ == "__main__":
    import_latest()