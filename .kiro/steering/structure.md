# BoneStack — Structure Steering

## Repo layout
```
bonestack/
├── .kiro/                  # Kiro usage evidence — NEVER gitignore this
│   ├── steering/           # product.md, tech.md, structure.md (this file)
│   ├── specs/              # one folder per spec: requirements/design/tasks
│   │   ├── bonestack-core/
│   │   ├── antrianku/
│   │   └── stokku/
│   ├── hooks/              # agent hooks (run tests on save, etc.)
│   └── settings/mcp.json   # no MCP servers required for this project
├── skeleton/               # the template: bones.py + create_app.py + spec template
│   ├── bones.py            # THE skeleton core (CRUD + workflow + outbox + dashboard)
│   ├── create_app.py       # generator: skeleton + app spec -> new app folder
│   ├── spec-template.md
│   └── README.md
├── apps/
│   ├── antrianku/          # App A — queue board (server.py + static/ + seed)
│   └── stokku/             # App B — inventory (server.py + static/ + seed)
├── tests/                  # unittest suite for the bones + both apps
├── README.md               # project readme + run instructions
├── KIRO-WRITEUP.md         # Devpost write-up: how Kiro was used
└── LICENSE                 # MIT
```

## Skeleton → app rules
1. An app is **born from the skeleton**, never by copying another app.
   `python3 skeleton/create_app.py --spec .kiro/specs/<app>` scaffolds it.
2. `bones.py` is vendored **identical** into every app (same skeleton version,
   noted in a header comment). App-specific behaviour lives in the app's
   `config.py` (entities, workflow table, outbox templates) — never by editing
   the vendored bones.
3. A spec folder is complete only when it has `requirements.md`, `design.md`
   and `tasks.md`, and every task maps to a requirement ID.
4. The `/.kiro` directory is committed in full. It is the on-record evidence
   of spec-driven development; gitignoring it can disqualify the entry.
