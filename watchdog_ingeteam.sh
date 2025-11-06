#!/bin/bash

SCRIPT_DIR="/home/oscar/sw/elorri/consulta_periodica_a_ingeteam"
SCRIPT_NAME="ingeteam_consulta_dia_v10.py"

# Comprueba si está corriendo
if ! pgrep -f "$SCRIPT_NAME" > /dev/null; then
    echo "$(date): Script ingeteam no está corriendo. Lanzando de nuevo..." >> /home/oscar/sw/elorri/consulta_periodica_a_ingeteam/logs/watchdog.log
    cd "$SCRIPT_DIR"
    nohup sudo python3 "$SCRIPT_NAME" > /dev/null 2>&1 &
fi
