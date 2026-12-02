# All dependencies

All dependencies combines readiness checks for Core framework, Native board
execution, Upstream ACT4 and Console environment. It is a console profile, not
a separate Python environment. Each operation creates one Activity job; results
retain their individual profile, readiness, action outcome and diagnostic evidence.

Check readiness inspects every profile. A missing component or failed check is
reported for that profile without hiding the remaining results. Overall READY
requires actual READY results for every included profile. Task completion and
environment readiness remain separate facts.

Install managed dependencies checks each profile before proceeding. READY
profiles are skipped. Only missing components with permission for framework
installation are eligible. Each attempted installation is followed by another
readiness check; an installation failure remains visible even if a later check
finds usable components. External SDKs, tools and Python environments remain
read-only. Console environment is checked but maintained by the launcher.

Upstream ACT4 requires an available Linux container engine. The framework does
not install Docker Desktop or WSL. Readiness probes do not pull missing images;
image acquisition belongs to an explicit installation operation.

Operations run sequentially within the parent job. Cancellation takes effect at
a safe profile boundary; unprocessed entries are marked NOT_RUN. Installations
retain the existing admission, ownership and operation-lock checks. Single-profile
readiness is refreshed from its actual aggregate result, with the parent job as
the source; old pre-install permissions are not reused as current evidence.

Clear installed dependencies is unavailable for All dependencies. Select an
individual profile, inspect its current readiness and confirm its exact removal
target. The API also rejects aggregate cleanup before creating a task.

The option requires a service advertising the All dependencies capability.
Older services keep the option hidden and reject the unsupported action in the
browser rather than submitting a request they cannot handle.

Software verification uses fixtures for aggregate installation, failures,
ownership restrictions, cancellation and cleanup rejection. Live acceptance is
limited to readiness checks and cancellation of cleanup dialogs. It does not
install or remove dependencies, open a serial port or validate hardware.
