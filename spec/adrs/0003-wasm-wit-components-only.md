# 0003 — WebAssembly WIT Components as the Only Compilation Target

- **Status:** `accepted-compacted`
- **Date:** 2026-12-30
- **Scope:** `spec/`

## One Decision

Every Castle program compiles exclusively to a WebAssembly WIT component;
Castle does not emit unsandboxed native binaries, define a custom bytecode VM,
or expose raw pointers, `unsafe` blocks, or direct OS syscalls in guest code.

## Context & Motivation

Castle's security model relies on **host-enforced sandboxing** — claims tagged
`run-host` must survive even if `castlec` or the build environment is
compromised (without write access to the `run-host` TCB, `NG3`). Emitting
unsandboxed native binaries puts guest code directly on the OS syscall surface
and forces Castle to maintain platform-specific OS sandboxes per target.

Targeting WebAssembly components with typed WIT interfaces provides a single
portable, polyglot, capability-based artifact format across CLI, web, embedded
hook, and simulation hosts without inventing a custom VM.

## Decision

1. **Single target:** `castlec` compiles every Castle program — CLI tool,
   script, web handler, workflow, embedded hook, agent tool, or test — to a
   WebAssembly Component Model `.wasm` binary with a typed WIT world.
2. **No systems escape hatches in guest code:** Guest Castle code has no raw
   pointers, `unsafe` blocks, or direct OS syscalls. Systems work lives in the
   host behind a typed WIT interface.
3. **Host-enforced grant boundary:** Castle-shipped hosts allow only imports
   independently authorized by operator grant config in a deny-by-default
   linker. A component's declared world is a request, never a grant.
4. **Host-mediated polyglot interop:** Existing Rust, C++, Python, JavaScript,
   and Go hosts embed or invoke Castle components through typed WIT worlds.
5. **Compatible-world reuse:** One component artifact format serves every host;
   a compiled component targets any host implementing its compatible WIT world
   (security guarantees hold on hosts meeting Castle's Custom Host Contract).
   Runtime configuration, artifact loading, and caching belong in
   `design/hosts/`.

## Against (Alternatives Considered)

- **Native binaries (LLVM / Cranelift directly):** removes runtime overhead and
  matches systems languages, but independently sandboxing native output
  requires platform-specific OS mechanisms (seccomp/pledge/containers) with
  high maintenance and portability cost, and unsandboxed output voids
  `run-host` isolation.
- **Core WebAssembly with a Castle-specific ABI:** avoids Component Model
  overhead and tooling churn, but forfeits standardized polyglot WIT bindings,
  typed resource tables, and ecosystem host compatibility, forcing Castle to
  invent and maintain its own cross-language ABI.
- **Custom bytecode VM (Lua / BEAM style):** gives full control over metering
  and hooks, but forces Castle to build, optimize, audit, and maintain a new
  VM, JIT, and FFI layer instead of building on standardized WebAssembly
  memory and control-flow isolation engines.
- **OS containers / microVMs as the primary unit:** strong outer isolation,
  but heavy for embedded hooks, agent tools, and single-file scripts, and
  still exposes ambient OS interfaces inside the container. (Containers remain
  welcome as defense in depth around a WebAssembly host.)

## 6-Question Decision Gate

1. **One decision:** compile exclusively to WebAssembly WIT components with no
   unsandboxed native target or custom VM.
2. **Affected surfaces:** `spec/00-charter.md`, `spec/THREAT_MODEL.md`,
   `spec/threat-model/no-ambient-authority.md`,
   `spec/threat-model/memory-and-cfi-isolation.md`,
   `spec/threat-model/fresh-invocation-isolation.md`, and future
   `design/hosts/` docs.
3. **Status & dependencies:** settled and compacted into `spec/00-charter.md`
   and `spec/THREAT_MODEL.md`.
4. **Failure modes:** ungranted or unresolved imports fail instantiation in the
   deny-by-default linker; memory bounds violations, invalid indirect calls,
   and host resource limits terminate the invocation without corrupting the
   host.
5. **Executable falsifier:** pass hand-written hostile `.wasm` binaries
   (filesystem import under clock-only grant with granted-filesystem control,
   out-of-bounds memory read/write with in-bounds control, indirect-call
   signature mismatch and out-of-bounds table target with valid control, and
   forged cross-instance handle index with own-resource control) to shipped
   hosts and assert the specific denial or trap.
6. **Surface visibility:** the sole deployable artifact is a `.wasm` component;
   zero native executables or custom bytecode archives exist.

## Threat Check

```text
Claims affected: no-ambient-authority, memory-and-cfi-isolation, fresh-invocation-isolation
New authority or data exposure: none (establishes the host-enforced isolation and deny-by-default import boundary)
Who could exploit it, and what they control: malicious guest or subverted castlec emitting hostile .wasm bytes
Change to trusted code (TCB): places the WebAssembly runtime, deny-by-default host linker, and host adapters in the run-host TCB, removing castlec from it (assuming build code lacks write access to the run-host TCB)
Disposition and owner: eliminate structurally via WebAssembly runtime isolation and deny-by-default linking against independent host grants in shipped hosts
Falsifier (Specified | Executable | Verified): Specified
```

## Consequences & Deletions

- No native backend, no `unsafe` FFI in guest code, and no custom bytecode VM.
- One component artifact format serves CLI, web, embedded hook, and simulation
  hosts (specific host runtime profiles live in `design/hosts/`).
- Accepted costs: systems programming (engines, kernels, drivers) stays in
  host languages; WebAssembly runtime escapes break all `run-host` claims at
  once; Component Model ecosystem maturity and Canonical ABI copy overhead.

## Compaction Checklist

- [x] `spec/00-charter.md` establishes WebAssembly WIT components as the sole build target
- [x] `spec/THREAT_MODEL.md` defines the minimal vendor-neutral WebAssembly runtime TCB
- [x] Applicable existing companion surfaces updated (`spec/glossary.md`, `spec/diagnostics.md`, `spec/grammar/` — N/A, not yet created)
- [x] `uv run --no-sync python scripts/conformance_matrix.py write && ./scripts/check.sh` passed

## Implementation Follow-Ups

- [ ] `design/hosts/` concrete runtime configurations, artifact-loading tactics, and CI binary-import checks
- [ ] End-to-end hostile `.wasm` linker, OOB, CFI, and handle-isolation probes
