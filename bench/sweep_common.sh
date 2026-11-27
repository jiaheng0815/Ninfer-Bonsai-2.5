#!/usr/bin/env bash
# Shared portable setup for the tuning sweep helpers.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOGDIR="${NINFER_TUNE_LOGDIR:-$ROOT/logs/tune}"
ARTIFACT="${NINFER_ARTIFACT:-$ROOT/artifacts/bonsai2.5-27b-pruned.ninfer}"
ORIGINAL_ARTIFACT="${NINFER_ORIGINAL_ARTIFACT:-$ROOT/artifacts/bonsai2.5-27b.ninfer}"

export NINFER_TUNE_LOGDIR="$LOGDIR"
export PYTHONPATH="$ROOT/bench${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p "$LOGDIR"
cd "$LOGDIR" || exit 1
