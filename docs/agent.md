# Coding agent

Selected profile: **both**.
All enabled profiles share one rootless Podman sandbox, clone and Git recovery workflow.
`both` installs Codex and Claude Code; `custom` installs no coding harness. See [security](agent-security.md) and
[Podman setup](podman.md) for the common boundary and host prerequisites.

## First launch and authentication

```bash
make init
make agent-check

make agent-login
make agent

```

The agent stack explicitly uses the installed `podman-compose` provider;
no per-session export is necessary. Install it on the host if check reports
it missing. Development Compose selection remains independent.
Check validates the rootless engine, selected provider/config, independent Git
repository/base and CLI when the image exists. Before the first build, it
reports CLI verification as pending; start builds and verifies it.


Codex is launched with `--no-daemon` inside the Podman sandbox. The Codex
background app-server is unnecessary for this workflow and would otherwise
require additional process-management utilities in the minimal agent image.
Its internal sandbox is bypassed with `--dangerously-bypass-approvals-and-sandbox`;
the rootless, non-root Podman sandbox is the security boundary. Never run this
command directly on the host checkout outside that sandbox.

`make agent-login-codex` runs `codex login --device-auth` inside the container.
Open the displayed URL in your host browser, sign in with ChatGPT, and enter
the one-time code. Enable device-code login in your ChatGPT security/workspace
settings if required. No OAuth port forwarding is added. The pinned CLI's
`codex login --help` supports this flag. From `make agent-shell`, check your
session with `codex login status`; do not print or copy auth files.

Configuration and file-based authentication live in `/home/agent/.codex`
(`CODEX_HOME`), persisted by `pdf-editor-agent-codex-home`.
The host's real Codex directory is never mounted.

Official references: [Codex CLI](https://learn.chatgpt.com/docs/cli),
[ChatGPT/Codex authentication](https://learn.chatgpt.com/docs/auth).



`make agent-login-claude` runs `claude auth login` inside the container. For an
individual claude.ai subscription, follow the standard subscription sign-in.
In WSL2, SSH or containers the browser may not reach the local callback:
copy the displayed login URL (press `c` when offered), open it in the host
browser, complete sign-in, then paste the returned code at Claude's terminal
prompt when requested. No host networking or OAuth port range is needed.
From `make agent-shell`, use `claude auth status --text` to check the session.

`CLAUDE_CONFIG_DIR=/home/agent/.claude` is persisted by
`pdf-editor-agent-claude-home`. On Linux the standard
claude.ai credential file is `.credentials.json` under this directory.
Other authentication modes (cloud providers, API helpers, federation profiles)
can use different stores and are not configured by this template. No host
credential directories are copied or mounted. Never run `claude /init` over the
provided `CLAUDE.md`; it already contains the shared repository conventions.
CLI auto-update is disabled in the image; update the Containerfile pin and rebuild.

Official references: [Claude Code setup](https://code.claude.com/docs/en/setup),
[authentication](https://code.claude.com/docs/en/authentication).


## Sequential feature work

For migration and feature tickets, follow the [role handoff protocol](agent-workflow.md)
and the [official register](migration-native/TICKET_REGISTRY.md). DEV, independent
QA and FIX use the same mounted checkout and runtime in sequence. Leave the
runtime running between phases. Record the candidate SHA, phase, report paths
and next action on disk before any later stop or restart.

The [retention policy](artifact-retention.md) governs evidence, caches and
private files. The current `agent-archive` command retires the whole clone by
moving it on the host. A selective archive needs an explicit inventory and
filtered evidence.

## Lifecycle and persistence


### Both: one clone, two harnesses

```bash
make agent-login-codex
make agent-login-claude
make agent-codex
# Exit Codex before switching:
make agent-claude
```

`make agent` and `make agent-login` use `AGENT_DEFAULT_PROVIDER=codex` from
`.env`; set it to `claude` to change the default. Switching commands never
creates another clone, Python environment or container. The two credential
volumes remain independent; reconnecting one provider does not delete the other.

The template does not launch both automatically or serialize interactive work.
Running two interactive agents concurrently in the shared clone can cause
overlapping edits, Git conflicts and concurrent commits. Prefer sequential use.
Both instruction files are generated from one common source and have identical rules.



### Ports across projects

`AGENT_APP_PORT`, `AGENT_JUPYTER_PORT` and `AGENT_DOCS_PORT` in `.env` are
preferred localhost ports. Start keeps free preferences and automatically
selects available alternatives for collisions, without changing `.env` or
stopping another project. Use `make agent-status` for the actual service URLs;
do not assume the values in `.env` are currently published.

Effective ports are recorded under `ports` in `.agent/state.json` (`app`,
`jupyter`, `docs` for enabled services). Restart prefers the previous mapping
when it is available. Changing a preferred value in `.env` takes priority at
the next stopped-agent startup. A running agent keeps its current mapping
until stopped; status reads live Podman publications, including legacy sessions.
All bindings remain `127.0.0.1`. `agent-stop` releases the ports, while
`agent-clean` removes only this project's stack and preserves credentials.

Port reservations must be released before Podman binds them. A competing start
in that handoff window triggers up to three allocation/start attempts;
unrelated startup errors are reported immediately.

For a manual multi-project smoke test, initialize two projects with different
slugs and the same default preferences. Run `make agent-start` in each without
stopping the first, then `make agent-status` in both. Confirm distinct localhost
URLs. Stop the first and confirm the second still responds. No account login
is needed for this noninteractive lifecycle check.

### Commands and retained state

Use `agent-start`, `agent-shell`, `agent-status`, `agent-logs`, `agent-test`,
`agent-stop` and `agent-clean` through Make. Stop/clean preserve the workspace
and configuration volume. Clean removes the Compose stack, not authentication.
Profile metadata is stored outside the clone in `.agent/state.json`, with
`default_provider` for both. Legacy `provider` metadata is recognized for
single-provider sessions (a missing provider means Codex). A different profile
is rejected. To change profiles, run `make agent-archive` (also supported for an
old-profile session), then rebuild/start. The archived clone retains all work.
Credential volumes are never removed; existing
Codex/Claude volume names stay unchanged when switching to both.

Before recovery, commit in the clone, run `make agent-diff` and
`make agent-test`, stop the sandbox and run `make agent-apply`.
The primary checkout must be clean and compatible with the saved base.
No hard reset or push is performed.

## Agent session lifecycle

The primary checkout belongs to the user. The independent agent workspace has
a saved base commit (`base` in `.agent/state.json`) and an `agent/<timestamp>`
branch. A session is stale when primary HEAD differs from that base.
Refresh/rebase/archive never change primary HEAD. Status/check report stale
state and whether refresh is safe, without refreshing it.

Normal workflow: `make agent`, local agent commits, review/test, stop, then
`make agent-apply`. If primary advances with no remaining agent work, simply
run `make agent` / `make agent-start` again for automatic refresh. Dirty/untracked
files, unfinished Git operations and unapplied commits block replacement.
Git patch comparison recognizes ordinary cherry-picks already in primary;
empty commits, unintegrated merges and rewritten histories are retained conservatively.

| Command | Behavior |
| --- | --- |
| `make agent-clean` | Clean runtime resources only; retain workspace/state/volumes. |
| `make agent-refresh` | Explicit safe recreation on current primary HEAD. |
| `make agent-rebase` | Rebase clean linear agent commits onto current primary HEAD. |
| `make agent-archive` | Preserve and retire even dirty/divergent work for a new session. |

The host removes the old runtime before replacement and checks the stopped
workspace again. It never passes `--volumes`: authentication/custom volumes stay.
Old workspace and state move to `.agent/archive/<timestamp>/` without copying
large trees; ignored local files remain available too. Archives are not pruned
automatically and may consume disk; review before manual deletion. A failed new
clone does not delete the archived predecessor. Previous ports are reused when
available, with localhost fallback otherwise. All profiles share this lifecycle.
No redundant reset-session or credential-cleaning command is introduced.

Rebase requires clean primary/agent trees and no pending operation. The host
temporarily disables clone-configured hooks, filters, merge drivers and editors.
Host inspections also disable clean/process filters; filter-dependent repositories
may require manual review rather than automatic refresh.
Conflicts remain visible, with the runtime stopped:

```bash
git -C .agent/workspace status
# Resolve/stage files and explicitly choose:
git -C .agent/workspace rebase --continue
# Or:
git -C .agent/workspace rebase --abort
make agent-rebase  # reconcile metadata after completion/abort
```

No automatic abort, reset or push occurs. After rebase, test/review before
`make agent-apply`; its unchanged-base and clean-tree guards remain mandatory.
Host Podman is required to stop/remove the runtime before session changes.
Grafts and replace objects are disabled for inspections. The former
`GIT_GRAFT_FILE=/dev/null` caused a deprecation warning itself; the empty setting
disables grafts without creating a file or suppressing warning advice.


## Manual account persistence validation

Real authentication is deliberately not automated by pytest. On the host:

1. Run `make agent-login`, then `make agent`; confirm authentication works.
2. Exit, run `make agent-stop`, `make agent-start`, then `make agent` again.
3. Run `make agent-clean`, `make agent-start`, then `make agent` again. Confirm
   login remains present after container recreation without deleting volumes.
4. Verify no credential files appeared in `git status` or the project directory.

Do not include codes, auth-file contents or tokens in logs/issues. Automated
runtime tests use a non-secret volume sentinel, never a real account.



## Updating coding harnesses

Harness updates are managed by the Podman image lifecycle rather than by
modifying the running container. Harness binaries are image-managed,
credentials are volume-managed, and the workspace is Git-managed.

`containers/harness-versions.env` records explicit stable npm versions. Commit
its changes to reproduce the environment later. Host `CODEX_VERSION` /
`CLAUDE_CODE_VERSION` variables and `.env` cannot override these pins.
`agent-start` builds a missing image using the pins; it never resolves `latest`.
An existing image is updated only through an explicit update or rebuild.

On the host:

```bash
make agent-versions       # Configured and installed versions; no Internet lookup
make agent-update-check   # Read-only npm registry lookup; network required
make agent-stop           # Exit the interactive session first
make agent-update         # Resolve and update all harnesses in this profile
make agent-start
make agent-versions
```

Provider targets are available only when included in the profile:

```bash
make agent-update-codex
make agent-update-claude
# Controlled upgrade, downgrade, or rollback:
make agent-update-codex VERSION=0.165.0
make agent-update-claude VERSION=2.1.311
```

Without `VERSION`, the registry's stable `latest` tag is resolved to an explicit
`X.Y.Z` pin. Only stable numeric versions are accepted. `VERSION` applies to a
single provider target; omit it for `agent-update`. `agent-update-check` compares
the configured pins to the registry; use `agent-versions` to inspect an older
installed image. Network failures leave the pins and runtime untouched.

Updates and `agent-rebuild` require a stopped container, conservatively treating
any running agent container as in use. Under the host lifecycle lock they build
a separately tagged candidate, then run each installed CLI's `--version` as UID
1000 without a network or credentials. The build itself also asserts the exact
version. Only after all probes pass are the image tag and pins activated.
If activation fails, the old pins and image tag are restored and the old
container is recreated when one existed. If host/engine failure also prevents
recovery, inspect the reported error, restore the recorded pin from Git, then
retry `make agent-rebuild`; do not delete the workspace or credential volumes.

An existing stopped agent container is recreated, verified and disposed;
if none exists, creation waits for `agent-start`. No clone, reset, checkout,
rebase, or Python synchronization runs during a harness rebuild. Workspace,
`.agent/state.json`, named credential volumes and saved ports are retained.
Port collisions during recreation can fail activation safely; free the saved
port before retrying. Normal startup retains its existing port fallback.
A later commit of the pins uses the normal HEAD/session refresh rules:
unapplied work continues to block automatic workspace refresh.

`agent-check` warns when configured and installed versions differ and suggests
`make agent-rebuild`. A configuration-only report remains available with no
container/image or Podman engine. Custom profiles expose `agent-rebuild`, with
no automatic management of unknown harnesses. The `none` profile has no agent
update targets.

Codex retains `--no-daemon`. Its launcher passes the officially supported
[`check_for_update_on_startup=false`](https://developers.openai.com/codex/config-reference)
configuration so existing credential volumes also avoid startup update prompts.
Claude Code retains the official
[`DISABLE_AUTOUPDATER=1`](https://code.claude.com/docs/en/env-vars)
setting because deployment manages its updates. Direct manual self-update
commands are unnecessary and may fail against the immutable system install.
Neither harness gains root, sudo, capabilities, host HOME, an engine socket,
or write access to `/usr/local/bin` or `/usr/local/lib/node_modules`.

Node/npm also belong to the image. Ignore npm self-update notifications inside
the agent; update Node/npm by changing the Containerfile and rebuilding.
Old image layers are retained. Optional host maintenance: `podman image prune`
after reviewing unused images. No automatic system-wide prune runs.

### Codex update fails with EACCES under /usr/local/lib/node_modules

The npm global install is owned by root at image build time. The runtime runs
as non-root `agent`, so an in-session `npm install -g @openai/codex` cannot
replace it. This permission boundary is intentional. From the host, use:

```bash
exit                      # Leave Codex
make agent-stop
make agent-update-codex
make agent-codex           # Or make agent for a Codex-only generated project
```

Do not use `sudo npm install -g @openai/codex` or make system npm directories
writable. Apply the same image lifecycle to Claude Code updates.

### Manual WSL update and persistence validation

On a rootless Podman WSL/Linux host, run `make agent-versions` and
`make agent-update-check`. If an update exists, exit the harness, stop the
container, update the provider, then start and check the installed versions.
Reopen Codex and Claude sequentially and confirm both existing logins survive
without a new authentication flow. For repeatable rollback testing use an
explicit older `VERSION`, then restore the desired pin. Runtime pytest tests
use non-secret sentinels in both credential volumes, preserve a workspace file
and state across rebuild/recreation, and verify CLI versions and non-root
permissions. They skip when a usable rootless engine is unavailable; real
account persistence requires this manual validation.


## Disk usage and cleanup

Successful pytest temporary data is deleted. Failed-test data from setup, call
and teardown remains available for diagnosis, with `tmp_path_retention_policy =
"failed"` and `tmp_path_retention_count = "1"` in `pyproject.toml`. The count is a
string for compatibility with the master's locked pytest 9.1.x; no automatic `--basetemp` is added. A small
shared `tests/conftest.py` fixture defers per-test cleanup until the teardown
report, using public pytest APIs: pytest 9.1's builtin fixture otherwise removes
some setup/teardown error diagnostics. Pytest's factory still manages numbered
sessions, locks and historical retention. Session-scoped factory data, including
the shared default generated project, is removed when the whole suite succeeds.

`make test-disk-report` is a read-only, optional report of the current user's
pytest temp root, largest retained fixtures and their generated `.venv` sizes.
It respects `PYTEST_DEBUG_TEMPROOT` for diagnostics; it never deletes that path.
`.pytest_cache` contains small pytest metadata and is separate from the large
`/tmp/pytest-of-agent` trees. Failed generations may remain large on purpose.
Inspect and save required diagnostics before explicitly cleaning them or
removing the disposable container: failed temporaries do not survive agent-stop.

The expensive generator tests build separate `.venv` environments to exercise
Cookiecutter, Cruft, agent profiles, Git isolation, builds and documentation.
These projects are modified by the tests, so sharing them further would risk
cross-test contamination. Their coverage and isolation are retained. Retention
removes their successful environments together with the temporary projects;
there is no second automatic `.venv` deletion routine.

The container is a disposable runtime. `make agent-stop` now performs Compose
`down`, scoped to this project's manifest, without deleting named volumes.
`agent-clean` remains a compatibility command for the same runtime removal.
Both preserve `.agent/workspace`, `.agent/state.json`, commits, profile, saved
ports, credentials, the uv cache and venv volumes, and custom harness volumes.
A later start creates a fresh container, reuses saved ports or the existing
localhost fallback, and applies the normal HEAD/session rules. Agent harness
updates also retain these data and dispose their verification runtime.

| Command | Scope |
| --- | --- |
| `make agent-disk` | Workspace, container writable layer, image, runtime `/tmp`, pytest, uv/npm caches, mounted volumes and read-only Podman totals. |
| `make agent-stop` | Remove this runtime/network and its writable layer; preserve volumes and Git session. |
| `make agent-clean-temp` | Explicitly delete only `/tmp/pytest-of-agent` inside a running non-root Podman agent. |
| `make agent-clean-cache` | Explicitly clean only `/home/agent/.cache/uv` and `/home/agent/.npm` with uv/npm commands. |
| `make agent-clean` | Same project runtime disposal as `agent-stop`; never credentials. |
| `make clean` (generated project) | Explicitly remove its listed build/lint/test outputs; preserve data, artifacts and agent session. |

Cleanup prints its scope and sizes first, refuses symlinked cleanup paths, and
refuses when a live pytest lock is present. Exit running tests before cleanup.
The cache command preserves the venv, workspace, state, all credentials, and
custom harness volumes. Neither cache nor temp cleanup removes build products
from the Git workspace. Existing project `clean` handles `dist/`, `build/`,
`site/`, `.pytest_cache/`, `.mypy_cache/`, and `.ruff_cache/` when explicitly
requested; these generated outputs are ignored by Git. The master ignores its
corresponding outputs too.

Caches are not purged at stop. The dedicated uv cache speeds repeated syncs;
npm cache, pre-commit, pip and other non-mounted runtime data disappear with
the writable layer. No persistent `/tmp` volume or tmpfs is added: large
generations need disk space during the suite, while tmpfs could consume GiB
of RAM. Retention bounds persistence, not peak space during an individual test.

### Podman agent uses several GB after running tests

Start with read-only diagnostics from the host:

```bash
make agent-disk
podman ps -a --size
podman system df
podman system df -v
podman volume ls
```

Inside `make agent-shell`, inspect actual paths and mounts:

```bash
du -xhd1 /tmp 2>/dev/null | sort -h
du -xhd1 /home/agent 2>/dev/null | sort -h
du -xhd1 /workspace 2>/dev/null | sort -h
du -sh /home/agent/.cache/uv /home/agent/.npm /opt/venv 2>/dev/null
make test-disk-report
```

`du -x` deliberately excludes nested filesystems: measure mounted caches,
venv and credential homes separately. File reports use allocated bytes and
don't follow symlinks; independent path totals can share hardlinked files.
Podman's writable-layer size excludes named volumes and images. Images/layers,
credential histories, caches and the bound workspace also consume space; do
not attribute all Podman usage to pytest or sum shared layers naively.
With no engine/container, `agent-disk` reports what is available rather than
creating a runtime just to measure it. Podman totals can include other projects;
all cleanup remains project-scoped.

An older accumulation can survive the new pytest configuration. Review retained
failures with `make test-disk-report`, then explicitly run `make agent-clean-temp`
inside the project's running runtime through the host target, or simply exit
and `make agent-stop` to discard its writable layer. For older unrelated or
obsolete containers, identify the exact IDs using `podman ps -a --size`, verify
ownership and recovery needs, then remove only those reviewed IDs explicitly.
Do not prune volumes or run global `podman system prune`, `podman image prune -a`
or `podman volume prune`: other projects and credential volumes may share the
engine. No destructive credential-cleanup target is introduced.

### Host WSL validation

Record `make agent-disk` and `podman system df -v` before and after `make check`
inside `make agent-shell`. Successful pytest data should be removed; failed
fixtures intentionally remain. Create `/tmp/template-disposable-test/blob`
with `dd if=/dev/zero bs=1M count=100`, record a workspace file/commit and place
non-secret sentinels in each credential directory. Exit the shell and run:

```bash
make agent-stop
podman ps -a --size
podman system df -v
make agent-start
make agent-shell
# Inside: test ! -e /tmp/template-disposable-test/blob
# Inspect workspace/state and credential sentinels, then exit.
```

Confirm the old container/writable layer disappeared and volumes survived.
Reopen installed harnesses (Codex/Claude when included) sequentially and
confirm existing logins remain.
Automated host runtime tests perform the 100 MiB stop/start and sentinel checks;
they skip when rootless Podman is unavailable. Actual account authentication is
always a manual check. No engine socket is mounted to bypass this boundary.

## Selective final export

`make agent-archive` remains the full local recovery archive: it stops the runtime
and moves the entire clone, including ignored files and potentially private data.
Stopping, resuming, applying, or completing a DEV/QA phase does not finalize it.

From the host checkout, with a session and a promoted, tracked evidence file:

```bash
AGENT_FINAL_EVIDENCE=docs/example-report.md make agent-finalize-dry-run
AGENT_FINAL_EVIDENCE=docs/example-report.md AGENT_FINAL_EVIDENCE_REVIEWED=1 make agent-finalize
```

Replace the example with the actual tracked report. The first command inventories
the checkout and is non-destructive, including when the runtime is active. The
second requires the runtime to be stopped and refuses dirty or unclassified work,
Git operations, missing evidence, tracked excluded paths, links, mounts, special
files and an existing destination. It also checks the session base is an ancestor.
Inspect and promote every required ignored proof before proceeding: a selected
report does not prove that other ignored evidence is dispensable. The count of
commits is relative to the session base, not proof of central integration.
Set `AGENT_FINAL_EVIDENCE_REVIEWED=1` only after that review and promotion. The
local inventory may show incidental cache or unclassified paths; filter it before
including any output in a report. Output and private input names are not listed.

The archive is `.agent/final-archives/<candidate-sha>.zip`, published exclusively
after verification. It contains a single-branch Git bundle and a manifest with
identity, file inventory, sizes and hashes. Recovery is verified in a separate
bare repository; the selected evidence is read from the recovered commit. To
recover later, extract `session.bundle` into a trusted empty directory and run
`git clone session.bundle recovered`. Verify the desired branch and SHA against
`manifest.json`. The bundle carries reachable history, which is checked for
excluded path categories. This cannot detect a secret or private data committed
under an innocuous name: inspect provenance before sharing. A local archive is
not automatically shareable.

Logical sizes cover regular files scanned within the workspace; `.git`, private
input directories and external mounts are not measured. The archive size is
printed on publication. Private directories are neither traversed nor included.
The classifier intentionally refuses unknown ignored files and historical paths
that conflict with exclusions. It cannot certify which ignored proofs matter.
The export itself always retains the original clone, state and caches. A separate
manual procedure for individually reviewed rebuildable files follows below; it
requires explicit maintainer authorization and does not remove the checkout.

### Optional private PDF corpus mount

In the host repository's ignored `.env` file, add one unquoted line
`QA_PRIVATE_SOURCE=/absolute/path/to/dedicated-directory` before
`make agent-start`. Use a directory outside the repository. This persistent
host-side choice is not copied into the session clone or recorded in Git or
session state. The launcher reads the line literally (no shell expansion or
quotes). An environment variable of the same name overrides the file, including
an empty value: use `QA_PRIVATE_SOURCE= make agent-start` to opt out for one
start, or remove the line to opt out persistently. The path must be normalized
and cannot contain `$`, colon or newline. The directory must contain exactly the three
regular files `C01.pdf`, `C02.pdf`, `C03.pdf` and the regular authorization
marker described below. The launcher rejects links in the source path, broad or
repository-overlapping sources, extra entries, ambiguous paths and unsafe or
nonempty destinations. It mounts the directory at
`/workspace/data/input/qa-private` read-only, without relabeling or extra
privileges. Access still depends on host permissions and SELinux policy; do not
relax them to make the mount work. Write outputs elsewhere.

The host `.env` setting is reused on restart and after apply and a new clone. To change or remove it, run `make agent-stop` first and then start with
the desired setting. A running container with a different mount is refused.
Stop and apply do not require a valid source. The start overlay is temporary;
the mounted source is not part of the checkout or selective export. Actual
Podman behavior on the target host still requires USER qualification.

For USER qualification, use only a newly prepared dedicated synthetic directory
containing the three named synthetic PDFs and the marker below. Keep its absolute
path in the ignored host `.env` as described above; do not use real documents.
The host `.env` must not be tracked. With an authorized test session:

1. Run `make agent-start`, then `make agent-shell`. In the shell run:

   ```sh
   d=/workspace/data/input/qa-private
   for f in C01.pdf C02.pdf C03.pdf; do test -r "$d/$f" || exit 1; done
   test ! -e "$d/INFRA-002-write-probe"
   if (set -C; : > "$d/INFRA-002-write-probe") 2>/dev/null; then
     echo 'FAIL: mount accepted a write'; exit 1
   fi
   git check-ignore -q data/input/qa-private/C01.pdf || exit 1
   test -z "$(git ls-files -- data/input/qa-private)" || exit 1
   ```

   Exit the shell. Run `make agent-codex` if the authorized test session needs a
   synthetic committed change for apply; inspect the commit and its diff to ensure
   neither `.env` nor corpus files or source path are included. Exit Codex.
2. Run `make agent-stop`, then `make agent-start` and repeat the shell checks.
   Stop again, then run `make agent-apply` only for the reviewed synthetic commit.
   Start the next session and repeat the checks. Verify the selective export
   contains no corpus files using the established finalization procedure.
3. Run `make agent-stop`, then `QA_PRIVATE_SOURCE= make agent-start`; in
   `make agent-shell`, confirm `/workspace/data/input/qa-private/C01.pdf` is
   absent, then exit and stop. No real files are deleted by this recipe. If any
   check fails, stop and retain the synthetic evidence for investigation.

### Private PDF corpus by controlled local copy

The maintainer may alternatively use a dedicated host directory containing only the three supplied files
and an authorization marker, and copy them into the existing stopped session.
The marker is an explicit local authorization by the maintainer, not proof of the
documents' provenance. Set `QA_PRIVATE_SOURCE` to the chosen dedicated directory
and create the marker there after placing the three files:

```bash
(
  set -eu
  set -o noclobber
  : "${QA_PRIVATE_SOURCE:?Set a dedicated source directory}"
  test -d "$QA_PRIVATE_SOURCE"
  test ! -L "$QA_PRIVATE_SOURCE"
  source_dir=$(realpath -e -- "$QA_PRIVATE_SOURCE")
  test "$source_dir" != /
  test "$source_dir" != "${HOME:-}"
  printf 'PDF_STUDIO_QA_PRIVATE_V1\n' > "$source_dir/.pdf-studio-qa-private"
)
```

This creates local copies, not a read-only mount; tests must write outputs
elsewhere. From the host repository root, set `QA_PRIVATE_SOURCE` to the
authorized dedicated directory, then run:

```bash
set -eu
: "${QA_PRIVATE_SOURCE:?Set a dedicated source directory}"
test -d "$QA_PRIVATE_SOURCE"
test ! -L "$QA_PRIVATE_SOURCE"
source_dir=$(realpath -e -- "$QA_PRIVATE_SOURCE")
test "$source_dir" != /
test "$source_dir" != "${HOME:-}"
test -f "$source_dir/.pdf-studio-qa-private"
test ! -L "$source_dir/.pdf-studio-qa-private"
cmp -s -- "$source_dir/.pdf-studio-qa-private" <(printf 'PDF_STUDIO_QA_PRIVATE_V1\n')
shopt -s dotglob nullglob
entries=("$source_dir"/*)
test "${#entries[@]}" -eq 4
test ! -L .agent
test ! -L .agent/workspace
test -d .agent/workspace/.git
test ! -L .agent/workspace/data
test ! -L .agent/workspace/data/input
test ! -L .agent/workspace/data/input/qa-private
for name in C01.pdf C02.pdf C03.pdf; do
  test -f "$source_dir/$name"
  test ! -L "$source_dir/$name"
  test ! -e ".agent/workspace/data/input/qa-private/$name"
  test ! -L ".agent/workspace/data/input/qa-private/$name"
  git -C .agent/workspace check-ignore -q "data/input/qa-private/$name"
  if git -C .agent/workspace ls-files --error-unmatch "data/input/qa-private/$name" >/dev/null 2>&1; then
    echo 'A corpus path is tracked; stop and investigate.' >&2; exit 1
  fi
done
mkdir -p .agent/workspace/data/input/qa-private
for name in C01.pdf C02.pdf C03.pdf; do
  cp -n -- "$source_dir/$name" ".agent/workspace/data/input/qa-private/$name"
  cmp -s -- "$source_dir/$name" ".agent/workspace/data/input/qa-private/$name"
done
```

Use a dedicated source directory, never a broad mount of a home directory or root.
Do not commit command output, source paths, document names beyond these logical
names, contents or hashes. If a copy or comparison fails, stop and inspect the
partially copied files manually; the originals are not modified. The corpus is
optional and absent by default. `make agent-start` resumes the same workspace and
therefore its existing copies. `make agent-archive` and refresh refuse a nonempty
private input directory: the owner must relocate those copies safely before
retirement. Previously created complete-clone archives can contain private copies
and remain private; this change does not inspect or alter them. Selective final export excludes the entire
input directory, and refuses a tracked private corpus path.

### Reclaiming a reviewed rebuildable file after selective export

This is a manual second phase, separate from finalization. It releases selected
regular files only, not the checkout, directories, Git metadata, private input,
output, volumes, shared caches or historical archives. It is intentionally not
an automatic recursive cleanup. A maintainer must explicitly authorize the exact
session, archive SHA and each file to remove; finalization, stopping a runtime,
or this documentation is not that authorization. Never use this procedure on
an active session or on a session that must remain resumable with its caches.

1. Stop the target session using the normal host workflow, prevent all processes
   from changing its checkout, and identify its absolute checkout path and state.
   Check that it is the intended stopped session, distinct from the host checkout,
   any active session, mounts, shared volumes and historical archives. If any
   identity or path is uncertain, stop. Do not follow links or cross mount points.
2. Run the finalization dry run with the chosen tracked evidence, inspect the
   complete inventory and explicitly promote every required ignored proof or other
   non-recoverable item. Save the reviewed dry-run inventory locally outside the
   target checkout; it can contain sensitive paths and must not be published. Run
   finalization with evidence review as described above if no archive exists for
   this HEAD. If it already exists, preserve it and do not rerun finalization;
   verify it using step 3. Its filename, manifest HEAD, branch, base, evidence and
   tracked file list must match the current session and reviewed dry-run inventory.
   An existing archive alone does not establish that the current checkout matches.
3. Independently inspect the published ZIP and manifest, verify its bundle SHA-256,
   clone the bundle into a separate empty recovery directory, and check the branch,
   HEAD, selected evidence and all other required work against the original. Check
   the ZIP integrity with the command below. Preserve this recovered copy and the archive
   outside the target checkout. With `archive` set to the absolute published ZIP
   and `recovery` set to a newly created empty directory outside the checkout,
   inspect the ZIP listing first and require exactly `manifest.json` and
   `session.bundle`. Then run:

   ```bash
   python -m zipfile -t "$archive"
   python - "$archive" "$recovery" <<'PYCODE'
   import pathlib, sys, zipfile
   with zipfile.ZipFile(sys.argv[1]) as archive_file:
       assert sorted(archive_file.namelist()) == ["manifest.json", "session.bundle"]
       for name in ("manifest.json", "session.bundle"):
           with (pathlib.Path(sys.argv[2]) / name).open("xb") as output:
               output.write(archive_file.read(name))
   PYCODE
   sha256sum "$recovery/session.bundle"
   python -m json.tool "$recovery/manifest.json"
   branch=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["branch"])' "$recovery/manifest.json")
   git clone --branch "$branch" "$recovery/session.bundle" "$recovery/recovered"
   git -C "$recovery/recovered" rev-parse HEAD
   ```

   Compare the printed bundle hash with `bundle_sha256`, the recovered HEAD and
   branch with the manifest and original, and inspect the evidence and required
   work in the recovered checkout. Compare its evidence SHA-256 with both the
   manifest `evidence_sha256` and the current tracked evidence; compare the
   manifest's base, branch, HEAD, evidence and tracked-file list with the saved
   dry-run inventory. Require the reviewed current checkout to be clean. The
   manifest intentionally omits individual excluded paths, so review the saved
   current inventory separately; never infer that ignored files are recoverable. These commands do not make a comparison on the
   operator's behalf; any mismatch blocks the next step. Re-run the dry run while the session is stopped;
   require the same HEAD, clean Git state, no operation, no unclassified files,
   and the same reviewed inventory. A failed or ambiguous check cancels cleanup.
4. Review the dry-run excluded paths one by one. Only choose regular, untracked,
   explicitly rebuildable cache or build files; do not select private data, output,
   evidence, unknown files, tracked files, or a directory. Confirm the full absolute
   path lies inside the intended checkout. Inspect every path component with
   `namei -l`, and compare `findmnt -n -o ID -T` for the file, each parent and checkout; reject symlinks,
   different mount IDs, hard links, unusual file types, or unexpected ownership.
   Use `git -C "$checkout" ls-files --error-unmatch -- "$relative_file"` and
   require it to report that the file is not tracked. Check that the selected file
   appears in the reviewed dry-run inventory under cache or build. If the inventory
   or filesystem changes, stop and start again at step 1.
5. After the maintainer authorizes that exact file, delete it interactively with
   `rm -i -- "$checkout/$relative_file"`, answer `y` only after verifying the
   displayed path, and verify the file is absent. Repeat the checks and obtain
   authorization for each additional file. Do not use globbing, `rm -r`, `git clean`,
   or a parent directory. If exclusive access cannot be guaranteed throughout
   review and deletion, do not delete: the manual checks cannot prevent races.
   Retain the checkout, archive and state; document the file categories and bytes
   reclaimed without recording private names. Repeat finalization is not required.

For synthetic qualification, create the session, archive, recovery directory and
cache markers in an isolated test directory. Never substitute a real session or
archive. The maintainer's eventual decision to clean a real session remains a
separate explicit authorization.
