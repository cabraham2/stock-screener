#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$DIR/.env"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m'

echo ""
echo -e "${BOLD}📊  Stock Screener — CAC40 / DAX40 / NASDAQ100${NC}"
echo "────────────────────────────────────────────────"

# ── Python
if ! command -v python3 &> /dev/null; then
  echo -e "${RED}❌ Python 3 introuvable. Installe-le depuis https://python.org${NC}"
  exit 1
fi
echo -e "${GREEN}✓ Python $(python3 --version | cut -d' ' -f2)${NC}"

# ── Dépendances
echo -e "${BLUE}→ Vérification des dépendances...${NC}"
python3 -c "import flask, requests, yfinance, dotenv" 2>/dev/null || {
  echo -e "${YELLOW}→ Installation des dépendances...${NC}"
  pip3 install -q flask requests yfinance python-dotenv
}
echo -e "${GREEN}✓ Dépendances OK${NC}"

# ── Fichier .env
[ -f "$ENV_FILE" ] || touch "$ENV_FILE"

# ── Clé API
CURRENT_KEY=$(grep "^MARKETSTACK_API_KEY=" "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 | tr -d '[:space:]')

if [ -n "$CURRENT_KEY" ]; then
  echo -e "${GREEN}✓ Clé API Marketstack détectée${NC}"
else
  echo ""
  echo -e "${YELLOW}⚠  Clé API Marketstack manquante${NC}"
  echo "   Obtiens une clé gratuite sur https://marketstack.com/signup/free"
  echo "   (tu pourras aussi la saisir directement dans l'interface web)"
  echo ""
  read -r -p "   Entre ta clé API (Entrée pour ignorer) : " api_key
  if [ -n "$api_key" ]; then
    grep -v "^MARKETSTACK_API_KEY=" "$ENV_FILE" > "$ENV_FILE.tmp" && mv "$ENV_FILE.tmp" "$ENV_FILE"
    echo "MARKETSTACK_API_KEY=$api_key" >> "$ENV_FILE"
    echo -e "${GREEN}✓ Clé enregistrée dans .env${NC}"
  else
    echo -e "${YELLOW}  Ignoré — une fenêtre s'ouvrira dans le navigateur pour la saisir${NC}"
  fi
fi

# ── Lancement
echo ""
echo -e "${BOLD}🚀  Démarrage → ${BLUE}http://localhost:5001${NC}"
echo ""

cd "$DIR" && python3 app.py
