"""Job do dia D: baixa os dados (se faltarem), trata, roda a linha de base e grava `resultados/previsoes_*.parquet`.

Etapas:
  1. `scripts/baixar_dados.sh`, se `data/extraido/train.csv` não existir (precisa de KAGGLE_API_TOKEN fora da nuvem).
  2. Tratamento: `python -m dados.pipeline` (src/dados/, PR-02), de `data/extraido` para `data/processado`.
  3. Linha de base de `src/validacao/`.
  4. Modelo, só se `src/modelo/` existir **e** DIA_D estiver definido. Contrato, com o relógio dos dados:
         modelo.treinar(processado_dir, ate) -> objeto     # saída de dados.pipeline; `ate` = D-2, último alvo visível
         modelo.prever(dia, objeto)          -> DataFrame  # formato de resultados/FORMATO.md, vira previsoes_modelo.parquet
     O corte `ate` é calculado aqui (D-2, `validacao.janelas.ultimo_alvo_disponivel`), nunca pelo modelo. Sem DIA_D
     o modelo não roda, porque treinar com todo o histórico e prever dentro dele seria vazamento.

Variáveis: DADOS_DIR (padrão `data/extraido`), PROCESSADO_DIR (padrão `data/processado`), RESULTADOS_DIR (padrão
`resultados`), DIA_D (AAAA-MM-DD, só para o modelo). Erros esperados saem como mensagem e código 1, sem traceback.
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


class ErroJob(Exception):
    """Falha esperada do job: sai como mensagem clara e código 1, sem traceback."""


def log(msg: str) -> None:
    print(f"[job] {msg}", flush=True)


def dados_presentes(dados_dir: Path) -> bool:
    return (dados_dir / "train.csv").is_file()


def baixar(dados_dir: Path) -> None:
    log("data/ sem train.csv: baixando com scripts/baixar_dados.sh")
    if dados_dir.resolve() != (RAIZ / "data" / "extraido").resolve():
        raise ErroJob(f"o download grava sempre em {RAIZ / 'data' / 'extraido'}; coloque os dados em {dados_dir} à mão ou use o padrão de DADOS_DIR")
    try:
        subprocess.run(["bash", str(RAIZ / "scripts" / "baixar_dados.sh")], check=True)
    except subprocess.CalledProcessError as e:
        if not os.environ.get("KAGGLE_API_TOKEN"):
            raise ErroJob(
                "o download dos dados falhou e KAGGLE_API_TOKEN não está definido. Defina o token no .env "
                "(veja .env.example) ou no ambiente e rode de novo; fora da nuvem a API do Kaggle exige o token."
            ) from e
        raise ErroJob("o download dos dados falhou mesmo com KAGGLE_API_TOKEN definido: confira se o token é válido e a rede") from e
    if not dados_presentes(dados_dir):
        raise ErroJob(f"o download terminou, mas {dados_dir / 'train.csv'} não existe")


def modulo_existe(nome: str) -> bool:
    return importlib.util.find_spec(nome) is not None


def tratar(dados_dir: Path, processado: Path) -> None:
    log("tratamento (python -m dados.pipeline)")
    env = {**os.environ, "PYTHONPATH": str(RAIZ / "src")}
    cmd = [sys.executable, "-m", "dados.pipeline", "--entrada", str(dados_dir), "--saida", str(processado)]
    if subprocess.run(cmd, env=env).returncode != 0:
        raise ErroJob("o tratamento (dados.pipeline) falhou; veja a saída acima")


def rodar_baseline(dados_dir: Path, saida: Path) -> None:
    from validacao.executar import main as executar

    log("linha de base (src/validacao)")
    codigo = executar(["--dados", str(dados_dir), "--saida", str(saida)])
    if codigo != 0:
        raise RuntimeError(f"validacao.executar saiu com código {codigo}")


def rodar_modelo(processado: Path, saida: Path, dia: str) -> None:
    import pandas as pd

    from validacao.formato import gravar, validar_formato
    from validacao.janelas import ultimo_alvo_disponivel

    try:
        d = pd.Timestamp(dia)
    except ValueError as e:
        raise ErroJob(f"DIA_D inválido: {dia!r} (use AAAA-MM-DD)") from e
    ate = ultimo_alvo_disponivel(d)  # D-2: o relógio dos dados
    modelo = importlib.import_module("modelo")
    periodo = getattr(modelo, "periodo_previsivel", None)
    if periodo:  # antes de treinar: fora do período o erro só apareceria depois de minutos, e com traceback
        primeiro, ultimo = periodo(str(processado))
        if not primeiro <= d.normalize() <= ultimo:
            raise ErroJob(f"DIA_D={dia} fora do período dos dados: o modelo prevê de {primeiro.date()} a {ultimo.date()}")
    log(f"treinando o modelo com alvo até {ate.date()} (D-2 de {d.date()})")
    treinado = modelo.treinar(str(processado), ate)
    log(f"prevendo {d.date()}")
    previsoes = modelo.prever(d, treinado)
    validar_formato(previsoes)
    gravar(previsoes, str(saida / "previsoes_modelo.parquet"))


def executar() -> int:
    dados_dir = Path(os.environ.get("DADOS_DIR", RAIZ / "data" / "extraido"))
    processado = Path(os.environ.get("PROCESSADO_DIR", RAIZ / "data" / "processado"))
    saida = Path(os.environ.get("RESULTADOS_DIR", RAIZ / "resultados"))
    saida.mkdir(parents=True, exist_ok=True)

    if not dados_presentes(dados_dir):
        baixar(dados_dir)
    else:
        log(f"dados já presentes em {dados_dir}")

    if modulo_existe("dados"):
        tratar(dados_dir, processado)
    else:
        log("src/dados/ não existe: pulando o tratamento")

    rodar_baseline(dados_dir, saida)
    (saida / "previsoes_modelo.parquet").unlink(missing_ok=True)  # o de uma rodada anterior não pode passar por atual
    if not modulo_existe("modelo"):
        log("src/modelo/ ainda não existe: só a linha de base foi gerada")
    elif not os.environ.get("DIA_D"):
        log("src/modelo/ existe, mas DIA_D não está definido: o modelo não roda (sem o dia D não há corte D-2)")
    else:
        rodar_modelo(processado, saida, os.environ["DIA_D"])
    log(f"pronto: {sorted(p.name for p in saida.glob('previsoes_*.parquet'))}")
    return 0


def main() -> int:
    try:
        return executar()
    except ErroJob as e:
        print(f"[job] ERRO: {e}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
