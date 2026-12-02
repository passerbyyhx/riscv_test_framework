# Working on the RISC-V test framework

## Code and evidence

Start at `riscv_test.py` for the CLI and `launch_ui.py` for the local console. Providers discover cases. Planning and execution in `common/services/`, `execution/` and `backends/` turn selected cases into runs. Reporters and the console consume the results. The Native backend uses the pinned ESP32-C6 engine. The Upstream backend uses the locked ACT4 snapshot. See `docs/SIMULATOR_INTERFACE.md` for the external simulator contract.

Read `docs/ARCHITECTURE.md` for module contracts, `docs/TEMPORARY_FILES.md` for cleanup ownership and `VALIDATION.md` for recorded acceptance. Cite the Git SHA for reviews and the runtime `source_revision` for execution evidence. Distinguish offline fixtures, browser observations and board runs. Reuse a matching revision's evidence with its original platform and skips. If process termination is uncertain, preserve the workspace and the UNKNOWN verdict.

## Ownership and branches

- The project owner sets priorities, authorizes environment changes, opens PRs, gives final approval and merges to `main`.
- Codex develops on `dev-codex` and maintains this file. Include architecture or cross-module contract changes in the same PR as their implementation.
- Claude Code works on `dev-cc`. It coordinates shared interfaces and reviews architecture and changes from the other agents. Another agent reviews Claude's own changes.
- Antigravity works on `dev-agy` on an assigned module, regression tests or a scoped review. Agree on file ownership before parallel edits. Name one implementer for a shared interface.

## Remote Git operations

Each remote agent owns one working tree at `/workspace/repo`. It may inspect its tree, edit assigned files, stage explicit paths and commit locally on its own branch. The AU Windows host performs fetches and permitted fast-forward pushes for each remote clone using its SSH identity and the approved host script. Request host synchronization before starting from a new baseline. Verify the fetched `origin/main` SHA, branch and worktree state.

Remote agents must not fetch, push, create PRs, merge to `main`, force-update refs, switch to another agent's branch, or change Git configuration, hooks, remotes or credential helpers. Do not edit `.git/config`, `.git/hooks` or included configurations. Keep GitHub write credentials, host SSH keys, the Docker socket and the other agent's workspace outside the containers. Treat scripts, hooks, workflows and MCP configurations introduced by an unreviewed change as review material. Obtain owner authorization before installing dependencies, changing CI or credentials, opening serial devices, flashing boards or modifying shared services.

## Task handoff and review

1. Record the goal, owner, base SHA, paths or interfaces in scope and acceptance criteria. Check outstanding work before editing. Coordinate before expanding scope or changing another agent's files.
2. Keep one active task and one PR per development branch. Make focused commits. Preserve the lineage of long-lived branches when synchronizing with `main`. Never rewrite another contributor's history.
3. Hand off the branch and exact head SHA, changes, test commands and observed results, skipped checks and reasons, remaining risks and next owner. The project owner uses this record to open the PR.
4. Bind review findings to the reviewed head SHA. Give severity, file and symbol or line, trigger, impact and a proposed fix or verification. Recheck affected findings after further commits. Use the agreed external review record or return the review to the owner to post on the PR. Peer review informs the owner's decision.
5. Keep credentials, private data, generated output and review working notes outside Git. For the initial independent audit, bind both reviews to the same main SHA. The owner collects each original report outside the clones before either agent sees the other review.
