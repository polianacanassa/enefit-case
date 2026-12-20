#!/usr/bin/env python3
"""Auditoria determinística de um PR (ver .claude/agents/auditor.md e agentes/processo.md).

Uso: python scripts/auditar_pr.py PR-NN [--base main] [--raiz .] [--comando-testes "..."]

Checagens (todas rodam, mesmo que uma falhe, para o relatório listar tudo o que faltou):
  1. tarefa.md, verificacao.md e qa.md existem em agentes/registro/PR-NN/;
  2. verificacao.md e qa.md têm um veredito válido (e nenhum é REPROVADO);
  3. as etapas foram feitas na ordem do processo: tarefa, código do PR, verificação, QA, cada
     uma num commit posterior ao da anterior (código alterado, ou apagado, depois da
     verificação reprova; etapa ou código não commitado também, pois a ordem não se prova;
     tests/funcionais/ só pode mudar até o commit do qa.md);
  4. os testes passam no estado atual da branch;
  5. o diff contra a base não traz data/ nem .env;
  6. as hipóteses citadas na tarefa existem e estão com status "aprovada";
  7. cada agente que rodou no PR tem linha em uso_ia_execucoes.csv com frente = PR-NN.

Saída: relatório em texto. Código de saída 0 (aprovado) ou 1 (reprovado pelo processo).
O script só lê e relata: não corrige nem completa etapas.
"""
from __future__ import annotations

import argparse
import csv
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ETAPAS = ("tarefa.md", "verificacao.md", "qa.md")  # ordem do processo.md
ETAPAS_COM_VEREDITO = ("verificacao.md", "qa.md")
# arquivo de etapa -> agente que o produz. O programador roda em todo PR.
AGENTE_DA_ETAPA = {"tarefa.md": "programador", "verificacao.md": "verificador", "qa.md": "qa"}

PADRAO_PR = re.compile(r"PR-\d{2,}")
PADRAO_VEREDITO = re.compile(
    r"^Veredito:[ \t]*(APROVADO COM RESSALVAS|APROVADO|REPROVADO)[ \t]*$", re.MULTILINE
)
PADRAO_HIPOTESE = re.compile(r"\bH\d{2,}\b")
PADRAO_STATUS = re.compile(r"^Status:[ \t]*(\S+)", re.MULTILINE)

# Fora do "código do PR" para a ordem das etapas: o registro do processo, os testes do QA e
# os documentos do processo (agentes/*.md) podem vir depois da verificação.
PREFIXO_TESTES_QA = "tests/funcionais/"
PREFIXOS_FORA_DO_CODIGO = ("agentes/registro/", PREFIXO_TESTES_QA)


def fora_do_codigo(caminho: str) -> bool:
    """Registro do processo, testes do QA e documentação do processo (agentes/*.md)."""
    return caminho.startswith(PREFIXOS_FORA_DO_CODIGO) or (
        caminho.startswith("agentes/") and caminho.endswith(".md")
    )

COMANDO_TESTES_PADRAO = [sys.executable, "-m", "pytest", "-q"]


@dataclass
class Checagem:
    nome: str
    ok: bool
    detalhes: list[str] = field(default_factory=list)


def _git(raiz: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=raiz, capture_output=True, text=True, check=False
    )


# --- 1. arquivos ---------------------------------------------------------------------


def checar_arquivos(pasta: Path) -> Checagem:
    faltando = [f for f in ETAPAS if not (pasta / f).is_file()]
    return Checagem(
        "Arquivos de etapa (tarefa.md, verificacao.md, qa.md)",
        not faltando,
        [f"faltando: {f}" for f in faltando],
    )


# --- 2. vereditos --------------------------------------------------------------------


def ler_veredito(arquivo: Path) -> str | None:
    if not arquivo.is_file():
        return None
    # Dois vereditos diferentes no mesmo arquivo é ambiguidade: vale como inválido.
    achados = set(PADRAO_VEREDITO.findall(arquivo.read_text(encoding="utf-8")))
    return achados.pop() if len(achados) == 1 else None


def checar_vereditos(pasta: Path) -> Checagem:
    detalhes = []
    for nome in ETAPAS_COM_VEREDITO:
        if not (pasta / nome).is_file():
            detalhes.append(f"{nome}: arquivo ausente, sem veredito")
            continue
        v = ler_veredito(pasta / nome)
        if v is None:
            detalhes.append(f"{nome}: veredito ausente, inválido ou conflitante")
        elif v == "REPROVADO":
            detalhes.append(f"{nome}: veredito REPROVADO (o PR volta para o programador)")
    return Checagem("Vereditos válidos e sem reprovação", not detalhes, detalhes)


# --- 3. ordem ------------------------------------------------------------------------


def posicoes_dos_commits(raiz: Path, base: str) -> dict[str, int] | None:
    """Posição (1, 2, ...) de cada commit da branch, do mais antigo ao mais novo."""
    r = _git(raiz, "rev-list", "--reverse", "--topo-order", f"{base}..HEAD", "--")
    if r.returncode != 0:
        return None
    return {h: i for i, h in enumerate(r.stdout.split(), start=1)}


def posicao_do_arquivo(raiz: Path, caminho: str, pos: dict[str, int]) -> int | None:
    """Posição do último commit que alterou o arquivo (0 = igual à base).

    None quando não dá para provar a ordem: alteração não commitada (inclusive remoção)
    ou arquivo novo fora do Git.
    """
    sujo = _git(raiz, "status", "--porcelain", "--", caminho)
    if sujo.returncode != 0 or sujo.stdout.strip():
        return None
    ultimo = _git(raiz, "log", "-1", "--format=%H", "--", caminho).stdout.strip()
    return pos.get(ultimo, 0) if ultimo else None


def checar_ordem(raiz: Path, pasta: Path, base: str) -> Checagem:
    nome = "Etapas e código na ordem do processo"
    if base.startswith("-"):
        return Checagem(nome, False, [f"base inválida: {base!r}"])
    pos = posicoes_dos_commits(raiz, base)
    if pos is None:
        return Checagem(nome, False, [f"não consegui listar os commits de {base}..HEAD"])
    # Com apagados: remover código depois da verificação também é alterar o código.
    alterados, erro = arquivos_alterados(raiz, base, incluir_apagados=True)
    if erro:
        return Checagem(nome, False, [erro])

    # Grupos na ordem esperada; a posição de um grupo é a do seu commit mais recente.
    grupos: list[tuple[str, list[str]]] = []
    if (pasta / "tarefa.md").is_file():
        grupos.append(("tarefa.md", [str((pasta / "tarefa.md").relative_to(raiz))]))
    codigo = sorted(a for a in alterados if not fora_do_codigo(a))
    if codigo:
        grupos.append(("código do PR", codigo))
    for f in ("verificacao.md", "qa.md"):
        if (pasta / f).is_file():
            grupos.append((f, [str((pasta / f).relative_to(raiz))]))

    detalhes: list[str] = []
    ordem: list[tuple[str, int]] = []
    for rotulo, caminhos in grupos:
        posicoes = [(c, posicao_do_arquivo(raiz, c, pos)) for c in caminhos]
        soltos = [c for c, p in posicoes if p is None]
        # Etapa ou código não commitado: a ordem só vale para o histórico, então não aprova.
        detalhes += [f"{c}: alteração não commitada, ordem não comprovada" for c in soltos]
        validas = [p for _, p in posicoes if p is not None]
        if validas and not soltos:
            ordem.append((rotulo, max(validas)))

    # Testes do QA: valem até o commit do qa.md. Alterá-los (ou apagá-los) depois do QA
    # tira o respaldo do veredito, então reprova.
    p_qa = dict(ordem).get("qa.md")
    if p_qa is not None:
        for caminho in sorted(a for a in alterados if a.startswith(PREFIXO_TESTES_QA)):
            p = posicao_do_arquivo(raiz, caminho, pos)
            if p is None:
                detalhes.append(f"{caminho}: alteração não commitada, ordem não comprovada")
            elif p > p_qa:
                detalhes.append(f"{caminho} foi alterado depois do qa.md")

    detalhes += [
        f"{depois} não vem depois de {antes} (mesmo commit ou ordem invertida)"
        for (antes, p_antes), (depois, p_depois) in zip(ordem, ordem[1:])
        # A tarefa pode nascer junto com o código; daí em diante, cada etapa num commit novo.
        if p_depois < p_antes or (p_depois == p_antes and antes != "tarefa.md")
    ]
    return Checagem(nome, not detalhes, detalhes)


# --- 4. testes -----------------------------------------------------------------------


def checar_testes(raiz: Path, comando: list[str]) -> Checagem:
    try:
        r = subprocess.run(
            comando, cwd=raiz, capture_output=True, text=True, check=False, timeout=900
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return Checagem("Testes passando", False, [f"não consegui rodar {comando}: {e}"])
    if r.returncode == 0:
        return Checagem("Testes passando", True)
    cauda = (r.stdout + r.stderr).strip().splitlines()[-10:]
    return Checagem(
        "Testes passando", False, [f"{' '.join(comando)} saiu com código {r.returncode}", *cauda]
    )


# --- 5. diff -------------------------------------------------------------------------


def proibido(caminho: str) -> bool:
    """data/ na raiz (a regra do .gitignore e do CLAUDE.md) ou qualquer .env, menos o exemplo."""
    partes = Path(caminho).parts
    nome = partes[-1] if partes else ""
    na_pasta_data = len(partes) > 1 and partes[0] == "data"
    return na_pasta_data or nome == ".env" or (nome.startswith(".env.") and nome != ".env.example")


def arquivos_alterados(
    raiz: Path, base: str, incluir_apagados: bool = False
) -> tuple[set[str], str | None]:
    """Arquivos alterados em relação à base: diff, alterações não commitadas, novos e histórico.

    Por padrão os apagados ficam de fora (apagar dado versionado é a limpeza desejada);
    a checagem de ordem os inclui. Retorna (arquivos, mensagem de erro).
    """
    if base.startswith("-"):  # viraria opção do git
        return set(), f"base inválida: {base!r}"
    filtro = [] if incluir_apagados else ["--diff-filter=d"]
    comandos = (
        ("diff", "--name-only", "-z", *filtro, f"{base}...HEAD", "--"),  # commits
        ("diff", "--name-only", "-z", *filtro, "HEAD", "--"),  # não commitado
        ("ls-files", "--others", "--exclude-standard", "-z"),  # novos, fora do Git
        # Tudo que algum commit da branch tocou, mesmo o que foi criado e depois apagado:
        # o histórico do PR vai junto no merge (dado commitado e removido continua nele).
        ("log", "--name-only", "-z", "--format=", *filtro, f"{base}..HEAD", "--"),
    )
    arquivos: set[str] = set()
    for cmd in comandos:
        # -z: caminhos crus, separados por NUL (sem aspas nem escapes em nomes com acento).
        r = _git(raiz, *cmd)
        if r.returncode != 0:
            return set(), f"git {' '.join(cmd[:2])} falhou: {r.stderr.strip()}"
        arquivos.update(a for a in r.stdout.split("\0") if a)
    return arquivos, None


def checar_diff(raiz: Path, base: str) -> Checagem:
    nome = "Diff sem data/ nem .env"
    arquivos, erro = arquivos_alterados(raiz, base)
    if erro:
        return Checagem(nome, False, [erro])
    achados = sorted(a for a in arquivos if proibido(a))
    return Checagem(nome, not achados, [f"no diff: {a}" for a in achados])


# --- 6. hipóteses --------------------------------------------------------------------


def checar_hipoteses(raiz: Path, pasta: Path) -> Checagem:
    nome = "Hipóteses citadas existem e estão aprovadas"
    tarefa = pasta / "tarefa.md"
    if not tarefa.is_file():
        return Checagem(nome, False, ["tarefa.md ausente, não há como saber as hipóteses citadas"])
    citadas = sorted(set(PADRAO_HIPOTESE.findall(tarefa.read_text(encoding="utf-8"))))
    detalhes = []
    for h in citadas:
        arquivos = sorted((raiz / "hipoteses").glob(f"{h}-*.md"))
        if not arquivos:
            detalhes.append(f"{h}: arquivo não encontrado em hipoteses/")
            continue
        m = PADRAO_STATUS.search(arquivos[0].read_text(encoding="utf-8"))
        status = m.group(1) if m else "(sem status)"
        if status != "aprovada":
            detalhes.append(f"{h}: status {status}, esperado aprovada")
    return Checagem(nome, not detalhes, detalhes)


# --- 7. uso de IA --------------------------------------------------------------------


def agentes_que_rodaram(pasta: Path) -> list[str]:
    return [AGENTE_DA_ETAPA[f] for f in ETAPAS if (pasta / f).is_file()]


def checar_uso_ia(raiz: Path, pr: str, pasta: Path) -> Checagem:
    nome = "Linha de uso de IA para cada agente do PR"
    csv_path = raiz / "agentes" / "registro" / "uso_ia_execucoes.csv"
    if not csv_path.is_file():
        return Checagem(nome, False, [f"{csv_path.relative_to(raiz)} não existe"])
    with csv_path.open(encoding="utf-8", newline="") as f:
        linhas = [l for l in csv.DictReader(f) if (l.get("frente") or "").strip() == pr]
    registrados = {(l.get("agente") or "").strip().lower() for l in linhas}
    # Nome exato, ou nome seguido de espaço ("programador (sonnet)"); "programador-revisor" não vale.
    faltando = [
        a
        for a in agentes_que_rodaram(pasta)
        if not any(r == a or r.startswith(a + " ") for r in registrados)
    ]
    return Checagem(nome, not faltando, [f"sem linha para o agente {a}" for a in faltando])


# --- orquestração --------------------------------------------------------------------


def auditar(
    pr: str,
    raiz: Path,
    base: str = "main",
    comando_testes: list[str] | None = None,
) -> list[Checagem]:
    raiz = raiz.resolve()  # caminho relativo quebraria os caminhos passados ao git
    pasta = raiz / "agentes" / "registro" / pr
    return [
        checar_arquivos(pasta),
        checar_vereditos(pasta),
        checar_ordem(raiz, pasta, base),
        checar_testes(raiz, comando_testes or COMANDO_TESTES_PADRAO),
        checar_diff(raiz, base),
        checar_hipoteses(raiz, pasta),
        checar_uso_ia(raiz, pr, pasta),
    ]


def montar_relatorio(pr: str, checagens: list[Checagem]) -> tuple[str, bool]:
    aprovado = all(c.ok for c in checagens)
    linhas = [
        f"Auditoria — {pr}",
        f"Status: {'APROVADO' if aprovado else 'REPROVADO'} PELO PROCESSO",
        "",
    ]
    for c in checagens:
        linhas.append(f"[{'OK' if c.ok else 'FALHA'}] {c.nome}")
        linhas.extend(f"    - {d}" for d in c.detalhes)
    falhas = [c.nome for c in checagens if not c.ok]
    if falhas:
        linhas += ["", "O que faltou:", *[f"  * {n}" for n in falhas]]
    return "\n".join(linhas) + "\n", aprovado


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Audita se um PR seguiu o processo padrão.")
    p.add_argument("pr", help="identificador do PR, no formato PR-NN")
    p.add_argument("--base", default="main", help="branch base do diff (padrão: main)")
    p.add_argument("--raiz", default=None, help="raiz do repositório (padrão: pasta acima de scripts/)")
    p.add_argument(
        "--comando-testes",
        default=None,
        help='comando que roda os testes (padrão: "python -m pytest -q")',
    )
    args = p.parse_args(argv)

    # O nome vira caminho de pasta: só o formato PR-NN, sem "../".
    if not PADRAO_PR.fullmatch(args.pr):
        print(f"PR inválido: {args.pr!r}. Use o formato PR-NN.", file=sys.stderr)
        return 1
    raiz = Path(args.raiz) if args.raiz else Path(__file__).resolve().parent.parent
    comando = shlex.split(args.comando_testes) if args.comando_testes else None

    relatorio, aprovado = montar_relatorio(args.pr, auditar(args.pr, raiz, args.base, comando))
    sys.stdout.write(relatorio)
    return 0 if aprovado else 1


if __name__ == "__main__":
    sys.exit(main())
