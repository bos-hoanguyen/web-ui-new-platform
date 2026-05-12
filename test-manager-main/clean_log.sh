#!/bin/bash

set -e

echo "===== Start Backup & Cleanup ====="
date

BACKUP_DIR="../logs_backup"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

# Configure path - can be overridden by environment variable POLLUX_LOGS_PATH
POLLUX_LOGS="${POLLUX_LOGS_PATH:-$HOME/Test_Manager/Codebeamer/sync_up_ethan/test-manager/PolluxTestManager/pollux/logs}"

mkdir -p "$BACKUP_DIR"

# Backup logs
if [ -d "logs" ]; then
    echo "[INFO] Backup logs/"
    cp -r logs "${BACKUP_DIR}/logs_${TIMESTAMP}"
fi

# Backup Pollux logs
if [ -d "$POLLUX_LOGS" ]; then
    echo "[INFO] Backup pollux logs"
    cp -r "$POLLUX_LOGS" "${BACKUP_DIR}/pollux_logs_${TIMESTAMP}"
fi

# Clean after backup
echo "[INFO] Cleaning..."

rm -rf web_ui_output/*
rm -rf logs/*
rm -rf "$POLLUX_LOGS"/*

echo "===== Done ====="
date
