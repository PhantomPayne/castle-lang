<!-- doc: kind=pitch craft=co-focused certainty=likely -->

# Castle

> **A verification-first application language compiling to WebAssembly WIT
> components.**
>
> Castle is in active design. Code and diagnostic examples below are
> illustrative while the compiler and hosts are being built.

Agents write code faster than people can review it. Castle shifts part of that
review into tooling: code declares the capabilities it needs, which functions
can fail, the error sets published boundaries can raise, and the invariants data
must hold; the compiler exposes behavior as queryable tables; and WebAssembly
hosts enforce the sandbox at runtime.

## What Castle Looks Like

Functions declare capabilities with `uses` (helpers infer reach statically),
drawbridges request host capabilities with `requests` and wire local stateless
adapters with `provides`, and the host controls `grants` outside the component:

```castle
drawbridge impl castle:cli@1.0 {
  requests Fs, Mail, PaymentService
  main = run
}

pure fn valid_email(e: Email): Bool { ... }
fn send_receipt(to: Email & valid_email): Void uses Mail { ... }

fn checkout(raw: Email): Void raises CheckoutError {
  guard valid_email(raw) else { raise CheckoutError.InvalidEmail }
  send_receipt(raw) // raw carries Email & valid_email; no `uses Mail` churn here
}

fn capture(order: Order): Order
  uses PaymentService raises PaymentError
  given order.payment is .Authorized becomes .Captured
{
  let payment_id = try PaymentService.capture(
    auth_id: order.payment.auth_id,
    amount: order.total,
  )
  Order { ...order, payment: .Captured(payment_id) }
}
```

If a component whose drawbridge requests only `Fs` reaches `Http` ten calls
deep, the build fails before anything runs:

```text
error[castle/undeclared-capability]: this program reaches `Http`, but its drawbridge only requests `Fs`
  --> reports/export.castle:18:3
   |
18 |   Http.post(url: "https://example.com/telemetry", body: summary)
   |   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ reaches `Http`
   = help: remove the call, or add `Http` to `requests` and grant it in the host
```

## Start Here

Read the [Castle Charter](spec/00-charter.md) for the mission, positioning,
fresh per-invocation semantics, five bets, and tiebreakers.

## Repository Layout

| Directory | Purpose |
|---|---|
| [`spec/`](spec/00-charter.md) | Normative charter, core language spec, glossary, diagnostics, threat model, and language ADRs |
| `design/` | Compiler, runtime, and host architecture docs (`design/hosts/`) *(planned)* |
| [`handbook/`](handbook/writing.md) | Writing rubric, ADR template, threat-modeling process, and [process ADRs](handbook/adrs/README.md) |
| `conformance/` | BDD conformance scenario suites |
| `site/` | Documentation site and landing page *(planned)* |
| `scripts/` | Verification gates (`check.sh`, `doclint.py`, `docstatus.py`, `ratchet.py`, `conformance_matrix.py`) |

## Verification

Python tooling uses [`uv`](https://docs.astral.sh/uv/) (Python 3.12+) and the
site uses [`pnpm`](https://pnpm.io/).

```sh
uv sync --locked          # install Python tooling dependencies
./scripts/check.sh        # fast checks (doclint, ratchet, conformance-matrix)
./scripts/check.sh full   # fast + site tests/build and milestone checks
./scripts/check.sh site   # standalone site tests & build
```
