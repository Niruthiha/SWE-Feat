---
name: offline-cargo-env
description: Building/testing oxvg in this sandbox — network blocked; how to still run oxvg_optimiser tests via raw rustc
metadata:
  node_type: memory
  type: reference
  originSessionId: c7229436-842a-417c-a37e-46ef62678d4f
  modified: 2026-11-23T02:47:15.441Z
---

In the /app (oxvg) sandbox, crates.io is unreachable (proxy 403) and /root/.cargo/registry/src only has
oxvg_ast's deps. `CARGO_HOME=/root/.cargo cargo test --offline -p oxvg_ast --features selectors,visitor` works;
`cargo` cannot build `oxvg_optimiser`.

But /app/target/release/deps holds prebuilt rlibs for every optimiser dependency (insta, regex, roxmltree, ...).
Compile with raw `rustc` against them: first `oxvg_ast` (`--crate-type lib`, features default/visitor/serialize/
selectors/parse/roxmltree, `--extern` each dep rlib by exact hash), then `oxvg_optimiser --test` with
`--cfg feature="serde"`, CARGO_MANIFEST_DIR set, `-L dependency=target/release/deps`. Pick the right version
when a crate has several rlibs by reading `deps/<crate>-<hash>.d`. Run the binary from crates/oxvg_optimiser with
`INSTA_WORKSPACE_ROOT=$PWD` (otherwise insta writes `.snap.new` files under /app/src). Swap `rustc` for
`clippy-driver -W clippy::pedantic` to lint.

**How to apply:** rebuild these scripts in /tmp when you need real optimiser test runs; don't hand-write snapshots.
