# Project structure

```
01_BB10/
├── README.md, AGENTS.md, PROJECT-STATE.md   # 根目录仅保留这 3 个 Markdown 入口
├── build.sh, Makefile, .gitignore, .gitattributes
├── docs/                     unified documentation + operations + validation + research archive
│   ├── INDEX.md              文档总索引
│   ├── operations/           Q10-DEVICE-OPERATIONS.md, AGENT-POLICY.md
│   ├── architecture/, validation/
│   └── archive/              management/ (含 PROJECT-STATE/TASK_STATE 历史、维护报告), releases/, agents/, adaptation/, research/
├── projects/
│   ├── README.md, repositories.json
│   ├── retroarch/            independent Git (BB10 RetroArch source + bb10-adapt)
│   ├── java/                 independent Git (nano_j2me source + bb10-adapt)
│   ├── mrp/                  independent Git (VMRP source + bb10-adapt/tools/docs)
│   └── nanocoat/             independent Git (SquirrelJME NanoCoat BB10 reference adaptation; README/UPSTREAM/LICENSE/NOTICE)
├── modules/midi-synth/       shared MIDI module (no separate .git)
├── tools/
│   ├── build/                build orchestration, env manifests/checks, BAR repack
│   ├── deploy/               deploy-136.sh, q10ctl, README-q10ctl.md, selfcheck, legacy BAR install helper
│   └── recovery/             clone-projects.sh
├── config/                   RetroArch cfg, per-core cfg, extra info, core info
├── artifacts/
│   ├── cores/                M11 validated cores + info + manifest (artifacts/manifests/cores.json)
│   ├── baselines/            frozen baseline-20261207 / baseline-20261207-rc1 (incl. font)
│   ├── validation/           M8–M11 validation evidence, release evidence
│   ├── archive/              research archive + toolchain-comparison evidence
│   └── manifests/            research-archive, integration, cores manifests
├── out/                      LOCAL ONLY (git-ignored): cores releases manifests logs tmp archive
├── toolchain/                LOCAL ONLY (git-ignored): bbndk, gradle
├── .venv/freetype/           LOCAL ONLY (git-ignored): pinned Python FreeType env
└── protected (not managed):  q10-root/ Games/ .upstream-git/ .opencode/ ra136-adapt/docs/research/java-font-display/stage-d/ (+ retained protected evidence dirs)
```

Boundary rules:
- Root repo does not track any path under `projects/*`, does not track gitlinks and has no `.gitmodules`.
- Root repo tracks only project registry files (`projects/README.md`, `projects/repositories.json`).
- Independent projects `projects/retroarch`, `projects/java`, `projects/mrp` contain thin `AGENTS.md` entries pointing to root `AGENTS.md`/`docs/operations/AGENT-POLICY.md` and preserve their own technical rules; `projects/nanocoat` retains its upstream `.noai` clean-room constraint and has no AI-generated `AGENTS.md` (see root `AGENTS.md`).
- Root `main` is the orphan initial import (no parent) plus documentation commits; RetroArch `bb10-adapt`, Java/MRP `bb10-clean` and NanoCoat `main` are the published primary development branches (Java/MRP GitHub default remains `main`; old `origin/bb10` branches deleted); NanoCoat `main` is published and verified at `https://github.com/biglorange/nanocoat-bb10` (local `origin` SSH) with `README.md`/`UPSTREAM.md`/`LICENSE`/`NOTICE`.

Old directories `bb10-mrp/`, `bb10-nanocoat/`, `SquirrelJME/` and unprotected `ra136-adapt/` content were migrated; remaining original working copies are archived locally under `out/archive/legacy/` (and in the external backup). Only protected `ra136-adapt/` subtrees remain in place untouched and ignored.
- `modules/midi-synth/` is shared source tracked by the root repo; its build outputs are ignored.
