# Spec: bonestack-core — Tasks

- [ ] 1. Scaffold repo + `.kiro` steering docs (product/tech/structure)
  - _Req: REQ-CORE-5_
- [ ] 2. Implement `skeleton/bones.py`: Store (SQLite CRUD per config)
  - _Req: REQ-CORE-1_
- [ ] 3. Implement workflow engine (closed transition table + history)
  - _Req: REQ-CORE-2_
- [ ] 4. Implement outbox (queue on transition, list, mark-sent)
  - _Req: REQ-CORE-3_
- [ ] 5. Implement dashboard aggregate + static shell (index.html + bones.css)
  - _Req: REQ-CORE-4_
- [ ] 6. Implement `skeleton/create_app.py` generator (spec -> app folder)
  - _Req: REQ-CORE-6_
- [ ] 7. Write `tests/test_bones.py` (CRUD, transitions, outbox, dashboard)
  - _Req: REQ-CORE-1, REQ-CORE-2, REQ-CORE-3, REQ-CORE-4_
- [ ] 8. Run full suite + smoke-run both apps; fix failures
  - _Req: REQ-CORE-5_
