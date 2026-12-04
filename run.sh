#!/bin/bash
# Rodar localmente (Linux/Mac). No Windows, use run.bat
set -e
cd "$(dirname "$0")"
if [ -f .env ]; then set -a; . ./.env; set +a; fi
python3 -m backend.app
