#!/usr/bin/env bash
# Baixa os dados da competição Enefit (Kaggle) e descompacta em data/extraido/.
#
# Autenticação (nenhuma credencial fica no código):
#   - na nuvem, o proxy da sessão autentica a chamada;
#   - localmente, se KAGGLE_API_TOKEN existir no ambiente (ou no .env da raiz), ele vai como
#     "Authorization: Bearer". O token é passado ao curl por stdin (--config -),
#     para não aparecer na lista de processos.
#
# Os dados não entram no Git (data/ está no .gitignore).
set -euo pipefail

URL="https://api.kaggle.com/v1/competitions/data/download-all/predict-energy-behavior-of-prosumers"

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ZIP="$RAIZ/data/raw/enefit.zip"
DESTINO="$RAIZ/data/extraido"

mkdir -p "$(dirname "$ZIP")" "$DESTINO"

# Se o token não veio do ambiente, procura no .env da raiz. O arquivo NÃO é executado
# (nada de "source"): só a linha KAGGLE_API_TOKEN=... é lida, sem aspas nem CR.
if [[ -z "${KAGGLE_API_TOKEN:-}" && -f "$RAIZ/.env" ]]; then
  KAGGLE_API_TOKEN="$(grep -m1 -E '^KAGGLE_API_TOKEN=' "$RAIZ/.env" | cut -d= -f2- | tr -d '\r"'"'" || true)"
fi

echo "Baixando para $ZIP ..."
# Baixa para um arquivo temporário e só renomeia no sucesso: um download
# interrompido não deixa um zip truncado no lugar do bom.
TMP="$ZIP.parcial"
trap 'rm -f "$TMP"' EXIT

curl_args=(--fail --silent --show-error --location --proto '=https' --output "$TMP")
if [[ -n "${KAGGLE_API_TOKEN:-}" ]]; then
  printf 'header = "Authorization: Bearer %s"\n' "$KAGGLE_API_TOKEN" \
    | curl --config - "${curl_args[@]}" "$URL"
else
  echo "KAGGLE_API_TOKEN não definido: seguindo sem cabeçalho (o proxy da nuvem autentica)." >&2
  curl "${curl_args[@]}" "$URL"
fi
mv "$TMP" "$ZIP"

echo "Descompactando em $DESTINO ..."
if command -v unzip >/dev/null 2>&1; then
  unzip -tq "$ZIP" >/dev/null
  unzip -oq "$ZIP" -d "$DESTINO"
else
  # -I: não carrega código da pasta atual.
  python3 -I -c '
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    ruim = z.testzip()
    if ruim:
        sys.exit("arquivo corrompido no zip: " + ruim)
    z.extractall(sys.argv[2])
' "$ZIP" "$DESTINO"
fi

echo "Pronto. Arquivos em $DESTINO:"
find "$DESTINO" -maxdepth 1 -type f | sort
