#!/usr/bin/env bash
# =============================================================================
# setup.sh — Prepara el entorno del agente roni-the-analyst.
#
# Uso:
#   bash scripts/setup.sh                  # solo valida
#   bash scripts/setup.sh --install-deps   # valida e instala dependencias Python
# =============================================================================
set -euo pipefail

AGENT_NAME="roni-the-analyst"
INSTALL_DEPS=0
[[ "${1:-}" == "--install-deps" ]] && INSTALL_DEPS=1

PYTHON_BIN="${PYTHON_BIN:-python3}"
REQUIRED_PACKAGES=(pandas openpyxl matplotlib seaborn nbformat nbclient)
MISSING=0

echo "========================================="
echo "  Setup — ${AGENT_NAME}"
echo "========================================="
echo

# --- 1. Herramientas base ----------------------------------------------------
echo "→ Verificando herramientas base..."
for tool in "${PYTHON_BIN}" git; do
  if ! command -v "${tool}" &>/dev/null; then
    echo "  ❌ ${tool} no está instalado."
    MISSING=1
  else
    echo "  ✅ ${tool} ($("${tool}" --version 2>&1 | head -n1))"
  fi
done

if ! "${PYTHON_BIN}" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
  echo "  ❌ Se requiere Python 3.10 o superior."
  MISSING=1
fi

if [[ "${MISSING}" -eq 1 ]]; then
  echo
  echo "Instala las herramientas faltantes y vuelve a ejecutar este script."
  exit 1
fi

# --- 2. Dependencias Python --------------------------------------------------
echo
echo "→ Verificando dependencias Python..."
MISSING_PKGS=()
for pkg in "${REQUIRED_PACKAGES[@]}"; do
  if "${PYTHON_BIN}" -c "import ${pkg}" &>/dev/null; then
    echo "  ✅ ${pkg}"
  else
    echo "  ⚠️  ${pkg} no encontrado"
    MISSING_PKGS+=("${pkg}")
  fi
done

if [[ ${#MISSING_PKGS[@]} -gt 0 ]]; then
  if [[ "${INSTALL_DEPS}" -eq 1 ]]; then
    echo
    echo "→ Instalando: ${MISSING_PKGS[*]}"
    "${PYTHON_BIN}" -m pip install --upgrade pip
    "${PYTHON_BIN}" -m pip install "${MISSING_PKGS[@]}"
  else
    echo
    echo "  Ejecuta: ${PYTHON_BIN} -m pip install ${MISSING_PKGS[*]}"
    echo "  o vuelve a lanzar este script con --install-deps"
    MISSING=1
  fi
fi

# --- 3. Estructura del proyecto ---------------------------------------------
echo
echo "→ Verificando estructura del proyecto..."
for dir in .opencode/agents .opencode/skills .github/workflows scripts EDA_results; do
  mkdir -p "${dir}"
  echo "  ✅ ${dir}/"
done

# --- 4. Definición del agente -----------------------------------------------
AGENT_FILE=".opencode/agents/${AGENT_NAME}.md"
if [[ -f "${AGENT_FILE}" ]]; then
  echo "  ✅ ${AGENT_FILE}"
else
  echo "  ❌ Falta ${AGENT_FILE}"
  MISSING=1
fi

# --- 5. Validación del workflow ---------------------------------------------
if command -v python3 &>/dev/null && [[ -f .github/workflows/opencode.yml ]]; then
  if python3 -c 'import yaml,sys; yaml.safe_load(open(".github/workflows/opencode.yml"))' &>/dev/null; then
    echo "  ✅ .github/workflows/opencode.yml (YAML válido)"
  else
    echo "  ⚠️  No se pudo validar el YAML (¿falta PyYAML?)."
  fi
fi

# --- 6. Secretos -------------------------------------------------------------
cat <<'EOF'

→ Configuración de secretos en GitHub
  1. Ve a Settings > Secrets and variables > Actions.
  2. Añade al menos una clave de proveedor:
       ANTHROPIC_API_KEY  |  OPENAI_API_KEY  |  OPENCODE_API_KEY
  3. (Opcional) Crea la variable OPENCODE_MODEL con el modelo a usar,
     por ejemplo: anthropic/claude-sonnet-4-20250514
  4. Instala la GitHub App de OpenCode en el repositorio:
       https://github.com/apps/opencode-agent
  5. En local, ejecuta `opencode` y usa /connect para enlazar tu proveedor.

→ Invocación
  Local:   "Usa el subagente roni-the-analyst para analizar data/mi_archivo.csv"
  GitHub:  /opencode analiza data/mi_archivo.csv y muéstrame el plan
           (tras revisar el plan) /opencode CONFIRMO el plan
EOF

echo
if [[ "${MISSING}" -eq 1 ]]; then
  echo "⚠️  Setup incompleto: revisa los puntos marcados arriba."
  exit 1
fi

echo "========================================="
echo "  Setup completo ✅"
echo "========================================="
