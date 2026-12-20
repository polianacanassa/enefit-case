"""Job do dia D: baixa os dados (se faltarem), roda o pipeline e grava `resultados/previsoes_*.parquet`.

Etapas:
  1. `scripts/baixar_dados.sh`, se `data/extraido/train.csv` não existir.
  2. Tratamento de `src/dados/`, se o pacote existir (PR-02). A linha de base lê o `train.csv` por conta própria.
  3. Se `src/modelo/` existir, `treinar()` e `prever(D)`; senão, só a linha de base de `src/validacao/`.
     Contrato do modelo: `modelo.treinar(dados_dir) -> objeto`; `modelo.prever(objeto, dia) -> DataFrame` no
     formato de `resultados/FORMATO.md`, gravado em `previsoes_modelo.parquet`.

Variáveis: DADOS_DIR (padrão `data/extraido`), RESULTADOS_DIR (padrão `resultados`), DIA_D (AAAA-MM-DD, só com modelo).
"""
from __future__ import annotations

import importlib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))


def log(msg: str) -> None:
    print(f"[job] {msg}", flush=True)


def dados_presentes(dados_dir: Path) -> bool:
    return (dados_dir / "train.csv").is_file()


def baixar(dados_dir: Path) -> None:
    log("data/ sem train.csv: baixando com scripts/baixar_dados.sh")
    subprocess.run(["bash", str(RAIZ / "scripts" / "baixar_dados.sh")], check=True)
    if not dados_presentes(dados_dir):
        raise RuntimeError(f"download terminou, mas {dados_dir / 'train.csv'} não existe")


def modulo_existe(nome: str) -> bool:
    return importlib.util.find_spec(nome) is not None


def rodar_baseline(dados_dir: Path, saida: Path) -> None:
    from validacao.executar import main as executar

    log("linha de base (src/validacao)")
    codigo = executar(["--dados", str(dados_dir), "--saida", str(saida)])
    if codigo != 0:
        raise RuntimeError(f"validacao.executar saiu com código {codigo}")


def rodar_modelo(dados_dir: Path, saida: Path, dia: str | None) -> None:
    import pandas as pd

    from validacao.formato import gravar, validar_formato

    modelo = importlib.import_module("modelo")
    log("treinando o modelo (src/modelo)")
    treinado = modelo.treinar(str(dados_dir))
    d = pd.Timestamp(dia) if dia else None
    log(f"prevendo {dia or 'o período de validação'}")
    previsoes = modelo.prever(treinado, d)
    validar_formato(previsoes)
    gravar(previsoes, str(saida / "previsoes_modelo.parquet"))


def main() -> int:
    dados_dir = Path(os.environ.get("DADOS_DIR", RAIZ / "data" / "extraido"))
    saida = Path(os.environ.get("RESULTADOS_DIR", RAIZ / "resultados"))
    saida.mkdir(parents=True, exist_ok=True)

    if not dados_presentes(dados_dir):
        baixar(dados_dir)
    else:
        log(f"dados já presentes em {dados_dir}")

    if modulo_existe("dados"):
        log("src/dados/ encontrado (o tratamento é aplicado por quem consome os dados tratados)")
    else:
        log("src/dados/ ainda não existe (PR-02): a linha de base usa a leitura própria de src/validacao")

    rodar_baseline(dados_dir, saida)
    if modulo_existe("modelo"):
        rodar_modelo(dados_dir, saida, os.environ.get("DIA_D"))
    else:
        log("src/modelo/ ainda não existe: só a linha de base foi gerada")
    log(f"pronto: {sorted(p.name for p in saida.glob('previsoes_*.parquet'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
