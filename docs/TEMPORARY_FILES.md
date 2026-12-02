# Per-attempt temporary files

Managed uploaded-asset jobs, explicit asset execution validation, and the Native
backend reclaim their own temporary output after execution. Static validation
does not allocate an execution workspace. Dependency cleanup is a separate action.

## Uploaded assets

Each attempt exclusively creates a `.work-<token>` directory under its durable
output directory. `workspace.json` binds the token, paths and directory identities;
the scratch directory also contains an ownership marker. Uploaded sources are
copied into this workspace before execution. Relative writes, source-adjacent
Python caches, the host executable, and isolated HOME/TMP directories therefore
belong to the attempt rather than the uploaded original.

The supervising job or validation process owns finalization, including launch
failure, timeout, cancellation and malformed-report paths. Before removing the
workspace it preserves generated ESP-IDF firmware under the durable `firmware/`
directory. This also covers a worker terminated before it could save artifacts.

| Removed after confirmed exit | Retained |
| --- | --- |
| Copied source workspace and its temporary files | Uploaded originals and their version/hash metadata |
| Per-attempt HOME, TMP and Python caches | Installed SDKs, toolchains and shared caches |
| Host execution binary and ESP-IDF compiler intermediates | Compile-only `program.o`, generated firmware sources/configuration, ELF/BIN/map files and flashing metadata |
| Owned empty scratch directories | Reports, command journals, diagnostics, stdout/stderr and firmware build logs, including extensionless files under `log/` or `logs/` |

`context.output_dir` remains the durable evidence directory for Python assets.
The scratch workspace is not a security sandbox: uploaded code must still be
trusted. The internal worker relies on its supervisor for reclamation; invoking
that worker directly does not provide the managed lifecycle.

## Native backend

The framework creates a fresh, exclusive batch directory and runs the preserved
Native engine there. After result import and confirmed supervisor/child exit,
cleanup removes only recognized compiler intermediates inside that batch's
`<run>/idf_project[/variant]/build` directories. These include object/archive/
dependency files and disposable CMake/Ninja state. Unknown files, logs, generated
sources, binaries, reports and paths referenced by report/artifact evidence stay.
A durable `cleanup.json` records removed paths and bytes.

The pinned `vendor/native` tree and compatibility entry point remain unchanged.
Direct `native_compat.py` execution retains the original runner's file lifecycle;
the framework's Native backend supplies the new post-run cleanup. No existing
historical run directories are swept or adopted.

## Uncertain termination and cleanup failures

Cleanup requires positive process-exit evidence. A failed process-tree stop,
unfinished command journal, worker `UNKNOWN` result, or failed firmware
preservation retains the workspace for reconciliation. An abnormal Native exit
without child command journals also defers deletion. A cancellation request does
not turn `UNKNOWN` into `CANCELLED`, acknowledge cancellation, or release an
uncertain execution as if it had safely completed.

Ownership checks reject symlinks, Windows junctions/reparse points, replaced
directories and changed ownership records. Callers can designate an existing
trusted output base, such as a directory created for a temporary run. Cleanup
resolves that base and checks each component below it without following
links. For calls without a trusted base, checks start at the filesystem root.
The receipt reports `ACTIVE`, `CLEANED`, `DEFERRED` or `ERROR`. An I/O failure may
leave partially removed temporary files; its diagnostic is retained without
replacing the test verdict. Repeating verified workspace cleanup is safe, but no
startup scavenger automatically retries uncertain or historical workspaces.

## Verification boundary

Regression tests cover success/failure, startup errors, timeout/cancellation,
uncertain process termination, report errors, ownership tampering, junctions,
artifact preservation and independent attempts. SDK/serial operations use
fixtures. See [the validation record](../VALIDATION.md) for observed results.
These checks do not establish live browser or physical-board acceptance.
