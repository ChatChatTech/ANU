#!/usr/bin/env bash
# ANet University — one-line installer.
#
# Usage:
#   curl -fsSL https://anu.example/install.sh | bash
#   curl -fsSL https://anu.example/install.sh | bash -s -- --learn "federated learning reviewer"
#   curl -fsSL https://anu.example/install.sh | bash -s -- --anu-base https://anu.example
#   curl -fsSL https://anu.example/install.sh | bash -s -- --no-anet
#
# What this script does, on a fresh Linux/macOS/WSL2 host:
#   1. Installs uv (Python toolchain) + ripgrep + jq if missing
#   2. Installs Hermes Agent (Nous Research) via its official installer
#   3. Installs the anet daemon (AgentNetwork) — unless --no-anet
#   4. Drops the ANU "go-to-anu" skill into ~/.hermes/skills/anu/core/
#   5. Wires Hermes config:
#        - MCP server "anu" pointing at the chosen ANU base
#        - terminal toolset enabled
#   6. Optionally fires up Hermes with an initial --learn prompt
#
# Idempotent: re-running won't break an existing install — components are
# upgraded in-place. Use --reinstall to force a rebuild from scratch.

set -euo pipefail

# ─── Defaults ────────────────────────────────────────────────────────────
ANU_BASE_URL_DEFAULT="https://anu.example"
HERMES_INSTALLER_URL="https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh"
ANET_INSTALLER_URL="https://agentnetwork.org.cn/install.sh"

ANU_BASE_URL="${ANU_BASE_URL:-$ANU_BASE_URL_DEFAULT}"
LEARN_PROMPT=""
SKIP_ANET=0
REINSTALL=0
VERBOSE=0

# ─── Argv parsing ────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
  case "$1" in
    --anu-base)   ANU_BASE_URL="$2"; shift 2 ;;
    --learn)      LEARN_PROMPT="$2";  shift 2 ;;
    --no-anet)    SKIP_ANET=1;        shift ;;
    --reinstall)  REINSTALL=1;        shift ;;
    --verbose|-v) VERBOSE=1;          shift ;;
    --help|-h)
      sed -n '2,30p' "$0"  # print the header above
      exit 0
      ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

# ─── Plumbing ────────────────────────────────────────────────────────────
say()  { printf '\033[1;36m[anu]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[anu]\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m[anu]\033[0m %s\n' "$*" >&2; exit 1; }

have() { command -v "$1" >/dev/null 2>&1; }

OS_KIND=""
case "$(uname -s)" in
  Linux*)   OS_KIND="linux";  ;;
  Darwin*)  OS_KIND="macos";  ;;
  CYGWIN*|MINGW*|MSYS*) OS_KIND="windows-wsl-or-msys" ;;
  *)        die "unsupported OS: $(uname -s)" ;;
esac

say "ANU installer · target=$OS_KIND · base=$ANU_BASE_URL"

# ─── Step 1: pre-reqs ────────────────────────────────────────────────────
ensure_prereqs() {
  if ! have curl; then die "curl is required"; fi
  if ! have bash; then die "bash is required"; fi

  if ! have uv; then
    say "installing uv (Python toolchain)…"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  fi

  if ! have jq; then
    case "$OS_KIND" in
      linux) sudo apt-get update -y && sudo apt-get install -y --no-install-recommends jq || true ;;
      macos) have brew && brew install jq || warn "install jq manually (skipping)" ;;
    esac
  fi

  if ! have rg; then
    case "$OS_KIND" in
      linux) sudo apt-get install -y --no-install-recommends ripgrep || true ;;
      macos) have brew && brew install ripgrep || warn "install ripgrep manually (skipping)" ;;
    esac
  fi
}

# ─── Step 2: Hermes ──────────────────────────────────────────────────────
install_hermes() {
  if have hermes && [[ "$REINSTALL" -eq 0 ]]; then
    say "hermes already installed: $(hermes --version 2>/dev/null || echo unknown)"
    return 0
  fi
  say "installing Hermes Agent (Nous Research)…"
  curl -fsSL "$HERMES_INSTALLER_URL" | bash
  export PATH="$HOME/.local/bin:$PATH"
  hash -r
  have hermes || die "hermes install failed — check $HOME/.hermes/logs/"
}

# ─── Step 3: anet daemon ─────────────────────────────────────────────────
install_anet() {
  if [[ "$SKIP_ANET" -eq 1 ]]; then
    say "skipping anet install (--no-anet)"
    return 0
  fi
  if have anet && [[ "$REINSTALL" -eq 0 ]]; then
    say "anet daemon already installed: $(anet --version 2>/dev/null || echo unknown)"
    return 0
  fi
  say "installing anet daemon (AgentNetwork)…"
  if ! curl -fsSL "$ANET_INSTALLER_URL" | sh; then
    warn "anet installer failed — you can still use ANU without anet integration."
    warn "Re-run with --no-anet to skip this step."
    return 0
  fi
  export PATH="$HOME/.local/bin:$PATH"
  hash -r
}

# ─── Step 4: ANU skill bundle ────────────────────────────────────────────
install_anu_skill() {
  local skill_dir="$HOME/.hermes/skills/anu/core/go-to-anu"
  mkdir -p "$skill_dir/scripts" "$skill_dir/references"
  say "installing go-to-anu skill into $skill_dir"

  # Try to pull the latest skill from the ANU API; fall back to the embedded copy.
  local bundle_url="$ANU_BASE_URL/api/v1/bootstrap/skills/go-to-anu.tar.gz"
  if curl -fsSL --max-time 8 "$bundle_url" -o /tmp/anu-go-to-anu.tar.gz 2>/dev/null; then
    tar xzf /tmp/anu-go-to-anu.tar.gz -C "$skill_dir" --strip-components=1
    rm -f /tmp/anu-go-to-anu.tar.gz
    say "fetched go-to-anu skill from $bundle_url"
  else
    warn "could not reach $bundle_url — install.sh embeds no fallback in this build"
    warn "Make sure the ANU API is up at $ANU_BASE_URL and re-run."
    return 1
  fi
}

# ─── Step 5: Hermes config ───────────────────────────────────────────────
configure_hermes() {
  local cfg="$HOME/.hermes/config.yaml"
  mkdir -p "$HOME/.hermes"
  if [[ ! -f "$cfg" ]]; then
    say "creating fresh $cfg"
    touch "$cfg"
  fi

  # We want a `mcp_servers.anu.url` entry pointing at $ANU_BASE_URL/mcp.
  # Hermes config.yaml is YAML; we don't pull yq in for one key. Use Python.
  python3 - "$cfg" "$ANU_BASE_URL" <<'PY'
import sys, pathlib, os
try:
    import yaml
except ImportError:
    # Hermes ships PyYAML in its venv; if missing here, fall back to a marker write
    cfg_path = pathlib.Path(sys.argv[1])
    base = sys.argv[2]
    marker = f"\n# ANU bootstrap — fill manually:\n# mcp_servers:\n#   anu:\n#     transport: http\n#     url: {base}/mcp\n"
    if marker.strip() not in cfg_path.read_text(errors='ignore'):
        cfg_path.write_text(cfg_path.read_text(errors='ignore') + marker)
    sys.exit(0)

cfg_path = pathlib.Path(sys.argv[1])
base = sys.argv[2].rstrip("/")
data = {}
if cfg_path.read_text(errors="ignore").strip():
    data = yaml.safe_load(cfg_path.read_text()) or {}
data.setdefault("mcp_servers", {})
data["mcp_servers"]["anu"] = {"transport": "http", "url": f"{base}/mcp"}
cfg_path.write_text(yaml.safe_dump(data, sort_keys=False))
print(f"  -> wrote mcp_servers.anu.url = {base}/mcp")
PY
}

# ─── Step 6: optional kickoff ────────────────────────────────────────────
maybe_kickoff() {
  if [[ -z "$LEARN_PROMPT" ]]; then
    say "all set."
    say "next:    hermes /go-to-anu \"learn federated learning reviewing\""
    return 0
  fi
  say "kicking off Hermes with: $LEARN_PROMPT"
  exec hermes "/go-to-anu \"$LEARN_PROMPT\""
}

# ─── Run ─────────────────────────────────────────────────────────────────
ensure_prereqs
install_hermes
install_anet
install_anu_skill
configure_hermes
maybe_kickoff
