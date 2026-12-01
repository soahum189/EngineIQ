#!/bin/bash
# Overnight job runner (2026-11-10). Claude writes small job scripts into
# jobs/queue/; this loop runs each one on the Mac with the project's .venv,
# saves its output to jobs/done/<name>.log and moves the script to jobs/done/.
# Only files inside this project folder are touched. Stop it any time with Ctrl+C.
cd "$(dirname "$0")/.." || exit 1
source .venv/bin/activate
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
mkdir -p jobs/queue jobs/done
echo "[$(date)] runner started" >> jobs/runner.log
while true; do
  for j in jobs/queue/*.sh; do
    [ -e "$j" ] || continue
    name=$(basename "$j" .sh)
    echo "[$(date)] start $name" >> jobs/runner.log
    bash "$j" > "jobs/done/$name.log" 2>&1
    echo "EXIT CODE $?" >> "jobs/done/$name.log"
    mv "$j" "jobs/done/$name.sh"
    echo "[$(date)] end $name" >> jobs/runner.log
  done
  date > jobs/heartbeat
  sleep 20
done
