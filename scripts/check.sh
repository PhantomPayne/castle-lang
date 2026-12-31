#!/usr/bin/env bash
# Tiered verification gate for Castle.
#
# Modes:
#   fast (default)  doclint, ratchet, conformance-matrix, and Rust workspace checks (once Cargo.toml exists)
#   full            fast + site tests/build, grammar doc-check, fuzz compile check, wasm-smoke execution (as milestones land)
#   deep            full + mutate, eval, bench (explicit heavy verification)
#   site            standalone Astro Starlight site unit tests & static build
#   mutate          standalone mutation testing tier (once Rust compiler exists)
#   eval            standalone Harbor agent eval suite (once eval tasks exist)
#   bench           standalone paired Castle vs. strict TS benchmark (once bench harness exists)
#   help            show this help text
#
# No silent skips: within the selected mode, any missing required tool without
# an explicit CASTLE_SKIP_<STEP>=1 opt-out fails the run. Steps belonging to
# future milestones whose sentinel files do not yet exist are reported as
# DEFERRED rather than silently omitted.

set -uo pipefail
cd "$(git rev-parse --show-toplevel)"

MODE="${1:-fast}"
PASS=()
FAIL=()
SKIP=()
DEFERRED=()

log() { printf '\n\033[1m==> %s\033[0m\n' "$1"; }

run() {
  local name="$1"; shift
  log "$name"
  if "$@"; then PASS+=("$name"); else FAIL+=("$name"); fi
}

skip() {
  SKIP+=("$1 — $2")
  printf '\n\033[2m==> %s — SKIPPED: %s\033[0m\n' "$1" "$2"
}

defer() {
  DEFERRED+=("$1 — $2")
  printf '\n\033[2m==> %s — DEFERRED: %s\033[0m\n' "$1" "$2"
}

opted_out() {
  local var="CASTLE_SKIP_$1"
  [ -n "${!var:-}" ]
}

py_run() {
  if ! command -v uv >/dev/null 2>&1; then
    echo "uv not installed; install uv and run: uv sync --locked" >&2
    return 1
  fi
  uv run --no-sync python "$@"
}

ensure_py_env() {
  if ! command -v uv >/dev/null 2>&1; then
    echo "uv not installed; install uv and run: uv sync --locked" >&2
    return 1
  fi
  if ! py_run -c "import markdown_it" >/dev/null 2>&1; then
    echo "Python tooling dependencies missing or outdated; run: uv sync --locked" >&2
    return 1
  fi
}

doclint_step() {
  ensure_py_env || return 1
  py_run -m unittest scripts/test_doclint.py scripts/test_docstatus.py && py_run scripts/doclint.py check
}

ratchet_step() {
  py_run -m unittest scripts/test_ratchet.py && py_run scripts/ratchet.py check
}

conformance_matrix_step() {
  ensure_py_env || return 1
  py_run -m unittest scripts/test_conformance_matrix.py && py_run scripts/conformance_matrix.py check
}

clippy_clean() {
  local out n
  out="$(CARGO_INCREMENTAL=0 cargo clippy --workspace --all-targets 2>&1)" || return 1
  n="$(printf '%s\n' "$out" | grep -cE '^(warning|error)' || true)"
  [ "$n" -eq 0 ] && return 0
  printf '%s\n' "$out" | grep -E '^(warning|error)' -A4 | head -40
  echo "clippy reported $n warning/error lines; this workspace requires zero"
  return 1
}

run_fast_tier() {
  run "doclint" doclint_step
  run "ratchet" ratchet_step
  run "conformance-matrix" conformance_matrix_step

  if [ -f Cargo.toml ]; then
    if opted_out RUST; then
      skip "rust-workspace" "CASTLE_SKIP_RUST set"
    elif ! command -v cargo >/dev/null 2>&1; then
      skip "rust-workspace" "cargo not installed"
    else
      run "fmt" cargo fmt --check
      run "clippy" clippy_clean
      run "tests" cargo test --workspace --no-fail-fast
    fi
  else
    defer "rust-workspace" "M0 not started (no Cargo.toml yet)"
  fi
}

run_site_tier() {
  if [ -f site/package.json ]; then
    if opted_out SITE; then
      skip "site" "CASTLE_SKIP_SITE set"
    elif ! command -v node >/dev/null 2>&1 || ! command -v pnpm >/dev/null 2>&1; then
      skip "site" "node/pnpm not installed"
    elif [ ! -d site/node_modules ]; then
      skip "site" "site/node_modules missing (run: pnpm --dir site install)"
    else
      run "site" bash -c "pnpm --dir site test && ASTRO_TELEMETRY_DISABLED=1 pnpm --dir site build"
    fi
  else
    defer "site" "no site/package.json yet"
  fi
}

run_full_tier() {
  run_fast_tier
  run_site_tier

  if [ -f spec/grammar/check.sh ]; then
    run "grammar-check" bash spec/grammar/check.sh
  else
    defer "grammar-check" "P1 not complete (no spec/grammar/check.sh yet)"
  fi

  if [ -f fuzz/Cargo.toml ]; then
    if opted_out FUZZ; then
      skip "fuzz" "CASTLE_SKIP_FUZZ set"
    elif ! command -v cargo >/dev/null 2>&1; then
      skip "fuzz" "cargo not installed"
    else
      run "fuzz" cargo check --manifest-path fuzz/Cargo.toml --all-targets
    fi
  else
    defer "fuzz" "M0/M2 not started (no fuzz/Cargo.toml yet)"
  fi

  if [ -f wasm-smoke/run.sh ]; then
    if opted_out WASM_SMOKE; then
      skip "wasm-smoke" "CASTLE_SKIP_WASM_SMOKE set"
    elif ! command -v wasmtime >/dev/null 2>&1; then
      skip "wasm-smoke" "wasmtime CLI not installed"
    else
      run "wasm-smoke" bash wasm-smoke/run.sh
    fi
  else
    defer "wasm-smoke" "M2 not started (no wasm-smoke/run.sh yet)"
  fi
}

run_mutate_tier() {
  if [ -f scripts/mutate.sh ]; then
    if opted_out MUTATE; then skip "mutate" "CASTLE_SKIP_MUTATE set"
    else run "mutate" bash scripts/mutate.sh
    fi
  else
    defer "mutate" "no scripts/mutate.sh yet"
  fi
}

run_eval_tier() {
  if [ -f evals/run.sh ]; then
    if opted_out EVAL; then skip "eval" "CASTLE_SKIP_EVAL set"
    else run "eval" bash evals/run.sh
    fi
  else
    defer "eval" "no evals/run.sh yet"
  fi
}

run_bench_tier() {
  if [ -f evals/bench/run.sh ]; then
    if opted_out BENCH; then skip "bench" "CASTLE_SKIP_BENCH set"
    else run "bench" bash evals/bench/run.sh
    fi
  else
    defer "bench" "no evals/bench/run.sh yet"
  fi
}

echo "mode: $MODE   (fast | full | deep | site | mutate | eval | bench | help)"
case "$MODE" in
  help|-h|--help)
    sed -n '/^# Tiered verification/,/^# DEFERRED/p' "$0" | sed 's/^# \{0,1\}//'
    exit 0 ;;
  fast)   run_fast_tier ;;
  full)   run_full_tier ;;
  deep)   run_full_tier; run_mutate_tier; run_eval_tier; run_bench_tier ;;
  site)   run_site_tier ;;
  mutate) run_mutate_tier ;;
  eval)   run_eval_tier ;;
  bench)  run_bench_tier ;;
  *)
    echo "unknown mode '$MODE' — try: ./scripts/check.sh help" >&2
    exit 2 ;;
esac

echo
printf '\033[1m==> summary (%s)\033[0m\n' "$MODE"
for s in "${PASS[@]:-}";     do [ -n "$s" ] && printf '  \033[32mPASS\033[0m      %s\n' "$s"; done
for s in "${DEFERRED[@]:-}"; do [ -n "$s" ] && printf '  \033[36mDEFERRED\033[0m  %s\n' "$s"; done
for s in "${SKIP[@]:-}";     do [ -n "$s" ] && printf '  \033[33mSKIP\033[0m      %s\n' "$s"; done
for s in "${FAIL[@]:-}";     do [ -n "$s" ] && printf '  \033[31mFAIL\033[0m      %s\n' "$s"; done

unplanned=0
for s in "${SKIP[@]:-}"; do
  case "$s" in
    *"CASTLE_SKIP_"*) ;;
    "") ;;
    *) unplanned=$((unplanned + 1)) ;;
  esac
done

if [ "${#FAIL[@]}" -gt 0 ] && [ -n "${FAIL[0]:-}" ]; then
  echo
  echo "FAILED: ${#FAIL[@]} step(s)"
  exit 1
fi
if [ "$unplanned" -gt 0 ]; then
  echo
  echo "INCOMPLETE: $unplanned unplanned skip(s). Install the missing tool or set CASTLE_SKIP_* explicitly."
  exit 1
fi
echo
echo "OK: everything this mode covers ran and passed"
