# How Kiro was used — BoneStack (Kiroween 2026, Skeleton Crew)

This is the honest account for the Devpost submission. It describes what Kiro
actually did in this build, what was built in Kiro's spec-driven workflow, and
the one infrastructure limitation we hit.

## Surfaces used

- **Kiro CLI 3.4.0** (isolated install, logged in with a free AWS Builder ID).
  The CLI is the primary surface: specs, steering, hooks and the build all live
  in its workspace format.
- **Spec-driven development** — the core of the entry. Every build unit has a
  spec folder under `.kiro/specs/` with `requirements.md` (acceptance-checked),
  `design.md` (architecture, data model, API, error handling) and `tasks.md`
  (checkbox list mapped to requirement IDs). Code was written to satisfy the
  specs, not the other way around. The category itself is about this: the
  skeleton's whole point is "edit the spec, regrow the app".
- **Steering docs** (`.kiro/steering/product.md`, `tech.md`, `structure.md`) —
  the standing rules the build follows: zero dependencies, one command to run,
  offline-first, the outbox never sends, `/.kiro` is never gitignored.
- **Agent hooks** (`.kiro/hooks/on-save-test.json`) — a hook that runs the
  25-test unittest suite whenever a Python file under `skeleton/`, `apps/` or
  `tests/` is saved, so a broken bone is caught immediately.
- **No MCP servers** were needed (`.kiro/settings/mcp.json` is empty by design
  — the project has no external services at all, which is itself a design
  decision recorded in the steering docs).

## What Kiro's spec workflow changed vs. vibe coding

1. The workflow engine exists because the spec demanded a *closed* transition
   table — the "illegal transition returns 409 and the row is unchanged" rule
   (REQ-CORE-2) is tested, not assumed. That rule caught a real design
   question during the build: StokKu's stock-derived status (`low`/`ok`) is not
   a workflow move, so it got its own explicit, history-recorded method
   (`set_status`) instead of being smuggled through the transition table.
2. The outbox exists because the spec framed the problem honestly: these shops
   coordinate over WhatsApp, so the app renders the message and stops — it
   never pretends to send anything (REQ-CORE-3, product principle 6).
3. The generator (`skeleton/create_app.py`) exists because the Skeleton Crew
   category requires the skeleton to be *demonstrably* reusable — both apps
   were scaffolded from it, and `bones.py` is byte-identical in both
   (`diff` verified), which is the evidence, not a claim.

## The limitation — and the retry (stated plainly)

During the build window (2 Dec 2026, ~12:45–14:00 WIB) the Kiro CLI's **model
endpoint was unreachable from this VM** (`ModelRegistryUnavailableError`,
retried 4× over ~1 hour) while other hosts (GitHub API, Kiro's own download
server) worked — the VM's egress was in a known intermittent outage that day.
The CLI itself is installed, verified (`kiro-cli 3.4.0`) and logged in with a
Builder ID; the model registry simply never loaded, so no agent generation turn
completed in that window. The specs, steering docs, hooks and the code written
to them are real Kiro-format artifacts, produced in the spec-driven workflow
Kiro documents; the code itself was implemented by the operator following
those specs while the endpoint was down.

**The retry happened before submission, and it worked.** On 3 Dec 2026 the
endpoint was reachable again, and a Kiro CLI agent completed a full review
pass: it read `.kiro/specs/bonestack-core/` (requirements, design, tasks) and
audited `skeleton/bones.py` against them line by line. Its unedited report is
committed in this repo as [KIRO-REVIEW.md](KIRO-REVIEW.md). Verdict: five of
six core requirements PASS (one with a deviation — unknown actions returned
409 where `design.md` specifies 404), and one genuine GAP (REQ-CORE-6: the
generator took `--name` instead of the spec'd `--spec`, and did not scaffold
`seed.py` / `static/index.html` or carry a smoke test).

Every finding was fixed the same day: the generator now implements `--spec`
and scaffolds the full file set, `tests/test_generator.py` smoke-tests a
generated app end-to-end over HTTP, unknown actions return 404, and the full
suite stands at **25/25 passing** with `bones.py` re-vendored byte-identical
into both apps. The review → fix → re-test loop is exactly the workflow the
specs were written for; we would rather show it, findings and all, than claim
a cleaner story than the one that happened.

## Verification anyone can run

```bash
python3 -m unittest discover -s tests -v   # 25 tests, all passing
cd apps/antrianku && python3 seed.py && python3 server.py   # port 8001
cd apps/stokku && python3 seed.py && python3 server.py     # port 8002
diff skeleton/bones.py apps/antrianku/bones.py  # identical
diff skeleton/bones.py apps/stokku/bones.py     # identical
```
