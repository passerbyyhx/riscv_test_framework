# Versioning and release policy

The framework starts at **0.1.0**. This is an initial integration release, not a
claim of production readiness or completion of the hardware/RTL acceptance gates.
All releases use Semantic Versioning, with immutable Git tags `vMAJOR.MINOR.PATCH`.

| Identity | Current value | Change rule |
|---|---|---|
| Framework/package/CLI | `0.2.2` | Single source: `common/version.py` |
| Configuration schema | `1.0` | Major for incompatible meaning or required fields |
| Run-plan schema | `1.0` | Major for incompatible interpretation or digest rules |
| Result schema | `1.0` | Major for incompatible evidence/statistics semantics |
| Event schema | `1.0` | Major for incompatible sequence, identity, or event meaning |
| Plugin API | `1.0` | Major for incompatible provider/backend contracts |
| Simulator bundle | `1.0` | Major for incompatible artifact/execution contracts |
| Preserved native engine | `3.1.0` | Vendor upgrade; never relabel as framework version |
| Supplied upstream snapshot | SHA-256 lock | ZIP identity; exact Git commit is unknown |
| Upstream suite / Python ACT package | `4.1.0` / `0.3.0` | Upstream-owned identities, not framework release numbers |
| Toolchain versions and downloads | `toolchains/manifest.json` | Explicit reviewed lock change; no automatic latest upgrade |

During `0.x`, a breaking user-facing change increments the **minor** version;
patch releases preserve the existing public interface and persisted data meaning.
After `1.0.0`, incompatible changes increment the major version. Additive optional
fields can increment a schema minor version only after readers explicitly accept
that version. Current readers reject unsupported schemas; there is no silent
migration or assumed forward compatibility.

## Repository workflow

- `main`: reviewed, passing integration history.
- `feat/<topic>` and `fix/<topic>`: scoped development branches.
- Conventional commit subjects, for example `feat(native): preserve board result identities`.
- Pull requests describe behavior, evidence, and unverified platform/hardware limits.
- CI runs offline contract tests on Windows, macOS, and Linux. A configured matrix
  is not proof those hosted jobs have run; the local validation record says what ran.
- Do not force-move release tags or replace published release archives. A correction
  creates a new patch release and a new archive digest.
- Generated results, local profiles, tools, caches, credentials, and virtual
  environments stay outside Git. Preserve intentional test fixtures and source locks.

The delivered local repository contains only this new framework's commits. It has
no configured remote and nothing has been pushed. The optional Git bundle preserves
that history; a source ZIP alone does not preserve Git history.

The 0.2.2 integrated source can be edited from an extracted 0.2.0 distribution
without `.git`. In that case the original `RELEASE_MANIFEST.json` remains the
0.2.0 distribution record, not a checksum claim about the modified working source.
No replacement manifest, archive, commit identity or release tag is implied by
changing the source version. Packaging remains a separate operation with its own
source-identity and clean-checkout prerequisites. The earlier 0.2.1 startup-only
patch is not required as an intermediate upgrade.

To restore the bundled history into a new directory:

```sh
git clone riscv_test_framework-0.1.0.bundle riscv_test_framework
cd riscv_test_framework
git log --oneline --decorate
git tag --list
```

This creates a local checkout. Choose the GitHub repository and its license before
adding your own remote and pushing. The bundle's local-file origin is not GitHub.

## Release procedure

1. Update `common/version.py` and add the matching `CHANGELOG.md` section.
2. Update affected schema/API constants and migration documentation when necessary.
3. Verify native vendor hashes and the upstream archive/catalog lock.
4. Run `python -m pytest tests -q` and the original native regression suite.
5. Run the relevant physical-board, RTL, and clean-machine gates for any claims
   about those surfaces. Retain actual evidence or mark the gate unverified.
6. Run `python scripts/release.py --check` and create a clean local commit.
7. Create an annotated tag, for example `git tag -a v0.1.0 -m "Framework 0.1.0"`.
8. Run `python scripts/release.py --output dist`; review the manifest and archive.
9. The owner selects the root license and publishes to GitHub. Adding the license
   is a real subsequent change; do not rewrite this already-identified archive.

`--check` verifies version/changelog consistency, Python syntax, and vendor source
identity. Packaging uses tracked files only and excludes `.git`, results, and caches.
The archive includes a member SHA-256 manifest. Release generation fails on a dirty
tree rather than labeling uncommitted changes as a tagged release.

## Dependency and source upgrades

A new upstream source requires a reviewed archive/commit identity, regenerated
catalog, changed-target/exclusion comparison, adapter tests, and selected real
reference/DUT runs. Never assign the native subset's commit to the full snapshot.
Keep upstream changes in a separately reviewable commit. Preserve original notices.

The top-level project license is intentionally absent at the owner's request.
Third-party files retain their existing copyright and license terms.
