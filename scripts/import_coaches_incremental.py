"""
SGJP Data Pipeline - Import Incremental COACHES (v1.0)
Autor: Fernando Caravana
Data: 2025-11-05

Descrição:
- Lê o CSV online dos coaches ativos via link Palms Sports
- Converte para Parquet incremental
- Gera versão baseada em hash do conteúdo
- Detecta coaches inativos (presentes na versão anterior, ausentes na nova)
"""

import pandas as pd
import hashlib
import json
from datetime import datetime
from pathlib import Path

# ==============================
# 1️⃣ Configurações gerais
# ==============================
DATASET_NAME = "Coaches"
CSV_URL = "http://srv.palmssports.org/SERVICEsystem.asmX/GetActiveCoaches?code=DYEGOACCESS&.csv"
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
# 3️⃣ Função para hash de DataFrame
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
    df_new = pd.read_csv(CSV_URL, dtype={"PSNUMBER": "string"})
    log(f"📦 {len(df_new)} registros carregados do link Palms Sports.")

    metadata = load_metadata()
    previous_version = metadata["active_version"]
    previous_hash = metadata["versions"][-1]["hash"] if metadata["versions"] else None

    df_hash = generate_hash(df_new)
    if df_hash == previous_hash:
        log("⚙️ Nenhuma alteração detectada. Versão mantida.")
        return

    # Verifica coaches inativos se existir versão anterior
    if previous_version:
        prev_file = PARQUET_PATH / f"{previous_version}.parquet"
        if prev_file.exists():
            df_old = pd.read_parquet(prev_file)
            old_ids = set(df_old["PSNUMBER"])
            new_ids = set(df_new["PSNUMBER"])
            inativos = old_ids - new_ids

            if inativos:
                log(f"⚠️ {len(inativos)} coaches ficaram inativos.")
                df_inativos = df_old[df_old["PSNUMBER"].isin(inativos)].copy()
                df_inativos["Status"] = "Inativo"
                df_new["Status"] = "Ativo"
                df_new = pd.concat([df_new, df_inativos], ignore_index=True)
            else:
                df_new["Status"] = "Ativo"
        else:
            df_new["Status"] = "Ativo"
    else:
        df_new["Status"] = "Ativo"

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