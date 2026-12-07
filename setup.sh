#!/usr/bin/env bash

set -e

INSTALL_DIR="$HOME/.local/bin"
NIRI_CONFIG="$HOME/.config/niri/config.d/90-user-extra.kdl"

echo "=== Configurando o screen-search ==="

# 1. Garante que o diretório ~/.local/bin existe
mkdir -p "$INSTALL_DIR"

# 2. Cria o ambiente virtual e instala as dependências
echo "[1/3] Criando ambiente virtual e instalando dependências..."
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pyinstaller --quiet

# 3. Compila o executável silenciosamente
echo "[2/3] Gerando o executável estático..."
pyinstaller --onefile --noconsole --log-level ERROR main.py --name "screen-search"

# 4. Move o executável gerado
echo "Movendo o binário para $INSTALL_DIR..."
mv dist/screen-search "$INSTALL_DIR/screen-search"
chmod +x "$INSTALL_DIR/screen-search"

# 5. Limpa arquivos temporários da compilação
deactivate
rm -rf .venv build dist screen-search.spec

echo "✔ Executável instalado com sucesso em: $INSTALL_DIR/screen-search"

# 6. Configura o atalho no Niri (arquivo próprio: config.d/90-user-extra.kdl)
echo "[3/3] Configurando o atalho no Niri..."

# Garante que o diretório de configs existe (para quem clona o repo do zero)
mkdir -p "$(dirname "$NIRI_CONFIG")"

NIRI_BIND="    Mod+Shift+G { spawn \"$INSTALL_DIR/screen-search\"; }"

if [ -f "$NIRI_CONFIG" ] && grep -q "screen-search" "$NIRI_CONFIG"; then
    echo "➜ Atalho já configurado em $NIRI_CONFIG"
elif [ -f "$NIRI_CONFIG" ] && grep -qE 'binds[[:space:]]*\{' "$NIRI_CONFIG"; then
    # Arquivo já existe e já tem um bloco binds {} — insere só na PRIMEIRA
    # ocorrência (evita duplicar caso existam blocos "binds {" aninhados,
    # como acontece dentro de recent-windows { binds { ... } } no Niri).
    TMP_FILE="$(mktemp)"
    awk -v line="$NIRI_BIND" '
        !inserted && /binds[[:space:]]*\{/ { print; print line; inserted=1; next }
        { print }
    ' "$NIRI_CONFIG" > "$TMP_FILE"
    mv "$TMP_FILE" "$NIRI_CONFIG"
    echo "✔ Atalho (Mod+Shift+G) adicionado com sucesso em $NIRI_CONFIG!"
else
    # Arquivo não existe (ou existe mas está vazio/sem bloco binds {}):
    # cria/anexa um bloco binds {} novo, só com o atalho do screen-search.
    printf '\nbinds {\n%s\n}\n' "$NIRI_BIND" >> "$NIRI_CONFIG"
    echo "✔ Arquivo $NIRI_CONFIG configurado com o atalho (Mod+Shift+G)."
fi