# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""cs-image-system command line interface.

The primary entry point is ``run`` (DESIGN §3A, 3C and 3G), which drives any
subset of the lifecycles -- identity, storage, base-image, instance-image
and the registered ones -- in declared order, headlessly. ``build-all`` and
``generate`` are aliases onto the same runner.
"""
import contextlib
import json
import logging
import os
import sys
from collections.abc import Callable, Mapping
from importlib.metadata import entry_points
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

import typer
from rich.logging import RichHandler

from cs_image_system.base.commands.verify_instance import VerificationFailed, assert_last_verification, verify_instance
from cs_image_system.base.encryption import (
    INLINE_MARKER_RE,
    decrypt_fields_in_text,
    decrypt_marker,
    decrypt_tree,
    decrypted_plaintexts,
    encrypt_fields_in_text,
    encrypt_value,
    identities_from_env,
    is_marker,
    recipients_from_config,
    reset_decrypted_plaintexts,
    rotate_text,
)
from cs_image_system.base.image_sources import StandInChoiceError, registry_namespaces, stand_in_runtime_type
from cs_image_system.base.lifecycles import all_lifecycles, parse_lifecycles
from cs_image_system.base.network_facts import NetworkFactsError
from cs_image_system.base.utils import apply_flag_allows, in_directory, is_base
from cs_image_system.contract.commands import COMMANDS_ENTRY_POINT_GROUP, VERIFY_LOGIN, CommandMount
from cs_image_system.contract.constants import SYSTEM_CLI
from cs_image_system.contract.lifecycles import Lifecycle
from cs_image_system.engine import tofu_lock
from cs_image_system.engine.bootstrap import (
    ANSWERS_FILE,
    Refused,
    discover,
    gather,
    read_answers,
    regenerate,
    run_interview,
    write_answers,
)
from cs_image_system.engine.bootstrap.hcl import apply_env
from cs_image_system.engine.commands.dispose import dispose_images
from cs_image_system.engine.commands.emission import config_drift, runtime_unchanged
from cs_image_system.engine.commands.gate import (
    gate_plan,
    plan_json_from_planfile,
    planfile_is_stale,
    planned_destroys,
    sanctioned_addresses,
)
from cs_image_system.engine.commands.identity_gids import export_gids
from cs_image_system.engine.commands.load_failures import classify_load_failure
from cs_image_system.engine.commands.login_proof import verify_login_command
from cs_image_system.engine.commands.preflight import (
    NOT_JUDGED,
    NOT_JUDGED_WHY,
    empty_environment_credentials,
    session_lines,
    session_readiness,
    shared_bare_words,
)
from cs_image_system.engine.commands.relabel import relabel
from cs_image_system.engine.commands.restamp import restamp
from cs_image_system.engine.commands.run_lifecycles import load_hook_plugins, run_lifecycles, validate_only
from cs_image_system.engine.commands.runtime_facts import describe_runtime, emptiness, runtime_bake_selection
from cs_image_system.engine.commands.state_migration import backup, begin, finish
from cs_image_system.engine.commands.unmount import read_receipt, unmount_storage
from cs_image_system.engine.commands.upgrade import upgrade
from cs_image_system.engine.config_loader import DECLARED_TYPES, read_config_and_transform
from cs_image_system.engine.identity_attributes import (
    AttributeApplyDisabled,
    apply,
    attributes_plan,
    read_attributes_plan,
)
from cs_image_system.engine.identity_attributes import (
    probe as probe_fn,
)
from cs_image_system.engine.in_process import names_subcommand, register_system_cli_runner
from cs_image_system.engine.loader import discover_plugins
from cs_image_system.engine.materialize import PRIVATE_DIRNAME, ensure_ignored, materialize, mirror_path, sync_back
from cs_image_system.engine.meta_state import commit_meta_state
from cs_image_system.engine.mod_tests import run_mod_tests
from cs_image_system.engine.modules import installed_modules, materialise_modules
from cs_image_system.engine.pinned_release import ALLOW_ENVVAR, ALLOW_FLAG, RESTAMP, RUN, HeldCommand, hold_to_pin
from cs_image_system.engine.public_safe import (
    allow_from_config,
    candidate_files,
    config_for,
    format_findings,
    git_toplevel,
    scan_staged,
    scan_tree,
    staged_paths,
)
from cs_image_system.engine.release import ReleaseError, declared_release_targets, release
from cs_image_system.engine.state_query import DRIFT_STALE, import_foreign, query_state, write_state_report
from cs_image_system.system.starters import changes_since as _changes_since
from cs_image_system.system.starters import init_config

if TYPE_CHECKING:
    from cs_image_system.base.run_context import RunContext

DEFAULT_CONFIG_FILE = "./image-actions.yml"


def setup_rich_logging(verbose: bool = False):
    # Logs go to STDERR: stdout is reserved for machine-readable output (the
    # run summary JSON, and the gid shim's JSON that terraform's external
    # provider parses -- a single stray log line there breaks the plan).
    from rich.console import Console
    logging.basicConfig(
        level="DEBUG" if verbose else "INFO",
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True, console=Console(stderr=True))],
        force=True,
    )
    # a provider SDK's loggers are quieted by the plugin that brings the SDK, in its initialize()


log = logging.getLogger("rich")

# A traceback never prints a local variable, an identity's value among them: said outright,
# because the packages admit typer>=0.26, and the oldest admitted version's default was not checked.
app = typer.Typer(help="CLI for managing cloud sandbox image actions.",
                  context_settings={"help_option_names": ["-h", "--help"]},
                  pretty_exceptions_show_locals=False)

#: The key in the root context's object that marks an invocation as a nested
#: run (:func:`run_nested`): the callback then leaves alone what belongs to
#: the running process (its logging) and does not read that process's
#: command line for this invocation.
NESTED_RUN = "nested_run"


def _loaded(typer_cntx: typer.Context) -> "RunContext":
    """The context the callback's load returned (a command PASSES the
    context to every base function; nothing fetches it)."""
    return typer_cntx.obj["ctx"]


def _run(ctx: "RunContext", lifecycles, apply: bool, commit: bool, state_query: bool = True,
         only: list[str] | None = None, force_bake: list[str] | None = None) -> None:
    """Run lifecycles; nonzero exit on any failure (DESIGN §3G)."""
    summary = run_lifecycles(ctx, lifecycles, apply=apply, commit=commit, state_query=state_query,
                             only=only, force_bake=force_bake)
    typer.echo(json.dumps(summary.to_dict(), indent=2, sort_keys=True))
    if not summary.ok:
        typer.secho(f"Run {summary.run_id} FAILED: {summary.error}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    typer.secho(f"Run {summary.run_id} completed: {', '.join(summary.requested) or 'nothing requested'}",
                fg=typer.colors.GREEN)


def _hold_to_pin(root: Path, commit: bool, allow: bool, held: HeldCommand = RUN) -> None:
    """A command that will commit (``held``: a run, a restamp of lineage)
    is made by the release the tree pins (``.csis-version``), from an
    index, or is refused here before it does anything; ``allow`` is the
    operator's word to go on, and the command then says in one line what
    it was allowed past."""
    verdict = hold_to_pin(root, commit=commit, allow=allow)
    for line in verdict.lines(held):
        typer.secho(line, fg=typer.colors.RED if verdict.refused else typer.colors.YELLOW, err=True)
    if verdict.refused:
        raise typer.Exit(code=2)


@app.command(name="run")
def run_command(
    ctx: typer.Context,
    lifecycles: Annotated[list[str] | None, typer.Argument(
        help="Lifecycles to run, any subset of: identity storage base-image instance-image "
             "(always executed in that order), or 'all'.")] = None,
    all_: Annotated[bool, typer.Option("--all", help="Run every lifecycle.")] = False,
    apply: Annotated[bool, typer.Option("--apply/--no-apply",
        help="After generation, execute the lifecycle runner scripts that exist "
             "(enumerated only under --dry-run, the default).")] = True,
    commit: Annotated[bool, typer.Option("--commit/--no-commit",
        help="Make the meta-state commit (read-models, pins, lineage, generated IaC) "
             "in the configuration repository after the run.")] = False,
    state_query: Annotated[bool, typer.Option("--state-query/--no-state-query",
        help="First ask reality (read-only: cloud images/storages, identity provider) and "
             "refuse to run on hard drift; --no-state-query keeps the existing report.")] = True,
    only: Annotated[list[str] | None, typer.Option("--only",
        help="Restrict the BAKE surface to the named image(s) (repeatable): sources, "
             "build blocks and bake runner scripts exist for nothing else. Terraform "
             "roots are untouched -- instances stay declarative (beside --only-runtime, "
             "that runtime's roots alone, and the names narrowed to it). Unknown names "
             "fail. '--only none' bakes nothing: the terraform roots alone.")] = None,
    only_runtime: Annotated[str | None, typer.Option("--only-runtime",
        help="Restrict the run to this runtime: only its terraform roots (storage, instance) "
             "are generated and planned -- the roots of every other runtime emit nothing. "
             "Alone, the BAKE surface becomes every image baked on it (the configuration-driven "
             "form of --only <image>@<runtime> ...); beside --only it NARROWS the named images "
             "to this runtime and never adds to them (a named image not baked here is refused). "
             "Implied by --apply-runtime unless --only is given.")] = None,
    apply_runtime: Annotated[str | None, typer.Option("--apply-runtime",
        help="Let the storage and instance roots of this runtime apply (apply_storage / "
             "apply_instances as if they listed it); the generated apply-check carries it. "
             "Implies --only-runtime <rt> unless --only or --only-runtime is given.")] = None,
    force_bake: Annotated[list[str] | None, typer.Option("--force-bake",
        help="Bake the named image(s) even when current (repeatable; 'all' = every "
             "image in the run's surface). Images are otherwise baked only when "
             "their inputs changed, their parent moved under parent_policy: follow, "
             "or update.refresh_days is due (convergent bakes).")] = None,
    allow_unscoped_bakes: Annotated[bool, typer.Option("--allow-unscoped-bakes",
        help="Let a --no-dry-run run bake on runtimes OUTSIDE its apply scope (a list-valued "
             "apply_* flag or --apply-runtime). Without it such a run refuses before any bake; "
             "--apply-runtime <rt> already implies --only-runtime <rt> unless --only is given.")] = False,
    migrate_state: Annotated[list[str] | None, typer.Option("--migrate-state",
        help="MOVE the named terraform workspace's state to the backend it now resolves to "
             "(repeatable; needs --no-dry-run). The operation backs the old state up beside the "
             "root, copies it (init -migrate-state -force-copy), accepts only a clean plan at the "
             "new location and records the move in meta-state. There is deliberately no flag that "
             "merely proceeds past the move guard; giving resources up is a records correction.")] = None,
    allow_unpinned: Annotated[bool, typer.Option(ALLOW_FLAG, envvar=ALLOW_ENVVAR,
        help="Let a --commit run go on when the system running is not the release the tree pins in "
             ".csis-version, installed from an index: another version, or a development checkout "
             "(whatever its version says). Without it such a run is refused before anything is "
             "generated, because the tree's CI installs the pin and can judge the recording BEHIND. "
             "A tree without .csis-version, and a run without --commit, are not checked.")] = False,
) -> None:
    """Run one or more lifecycles of the meta-workflow."""
    _hold_to_pin(Path(_loaded(ctx).working_path), commit, allow_unpinned)
    # registered lifecycles (release, retention) must exist before `all` /
    # a name is resolved -- found live: a fresh process resolved --all to
    # the four built-ins because the hooks loaded only inside the run
    load_hook_plugins()
    try:
        selected = parse_lifecycles(lifecycles, all_)
    except ValueError as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from None
    if not selected:
        typer.secho("No lifecycles selected; pass names or --all "
                    f"({', '.join(lc.value for lc in all_lifecycles())}).", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    gctx = _loaded(ctx)
    gctx.explicit_bake_selection = bool(only or only_runtime)
    gctx.allow_unscoped_bakes = allow_unscoped_bakes
    workspaces = [w.strip() for w in (migrate_state or []) if w.strip()]
    if workspaces:
        if gctx.dry_run:
            typer.secho("--migrate-state moves state and needs --no-dry-run: a dry run never moves state",
                        fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2)
        gctx.migrate_state = workspaces
    if apply_runtime:
        if apply_runtime not in gctx.runtime_builders:
            typer.secho(f"--apply-runtime: unknown runtime {apply_runtime!r}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2)
        gctx.apply_runtime = apply_runtime
        for key in ("apply_storage", "apply_instances"):
            gctx.config[key] = [apply_runtime]
        if not only_runtime:
            # the apply scope implies the bake filter -- an ad-hoc run without
            # --only-runtime once baked two images on the other cloud. Beside
            # `--only` too: the decommission recipe says `--only none
            # --apply-runtime <rt>`, and `--only` used to leave the scope
            # unimplied, so the run planned every other runtime's instance root
            # after it had applied this one, and a root with an ephemeral
            # machine between cycles failed that plan after the destroy and
            # before the record.
            only_runtime = apply_runtime
            gctx.implied_scope = apply_runtime
    if only_runtime:
        if only_runtime not in gctx.runtime_builders:
            typer.secho(f"--only-runtime: unknown runtime {only_runtime!r}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2)
        # beside --only it narrows the named images to the
        # runtime; it never adds the runtime's other images to them
        try:
            only = runtime_bake_selection(gctx, only_runtime, only)
        except ValueError as e:
            typer.secho(f"--only-runtime: {e}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2) from None
        # a run scoped to one runtime's images plans no OTHER
        # runtime's terraform roots either (their plans can only fail or waste
        # time -- one cloud's instance root looked its image family up and got a
        # 404 during a bake scoped to the other cloud, after a cycle had
        # disposed every image on the first)
        gctx.only_runtime_scope = only_runtime
    _run(gctx, selected, apply=apply, commit=commit, state_query=state_query, only=only,
         force_bake=force_bake)


@app.command(name="build-all")
def all(ctx: typer.Context) -> None:
    """Alias: run every lifecycle (with --base-only: the base-image lifecycle only)."""
    _run(_loaded(ctx), [Lifecycle.BASE_IMAGE] if is_base(ctx) else all_lifecycles(), apply=True, commit=False)


@app.command(name="validate")
def validate_command(
    ctx: typer.Context,
    online: Annotated[bool, typer.Option("--online",
        help="First check every runtime's networking against its account (needs the runtimes' sessions) and "
             "record the facts in meta-state/runtime-facts.yaml, as a real run does; without it the rules read "
             "the record alone and no cloud is reached")] = False,
) -> None:
    """Validate the configuration against every rule; generates nothing."""
    try:
        errors = validate_only(_loaded(ctx), online=online)
    except NetworkFactsError as e:
        # a runtime's online check failed: lapsed credentials get the one line
        # a load-time failure gets, and its exit code; anything else the
        # plugin's own words
        # the plugins asked are those of the builders this configuration declares
        declared = [type(b).csis_name() for b in _loaded(ctx).all_sorted_builders]
        failure = classify_load_failure(e.__cause__, declared_types=declared) if e.__cause__ is not None else None
        lines, code = (failure.lines, failure.code) if failure is not None else (e.lines, e.code)
        for line in lines:
            typer.secho(line, fg=typer.colors.RED, err=True)
        raise typer.Exit(code=code) from None
    for err in errors:
        typer.secho(f" - {err}", fg=typer.colors.RED, err=True)
    if errors:
        typer.secho(f"Validation failed with {len(errors)} error(s).", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    typer.secho("Validation successful.", fg=typer.colors.GREEN)


@app.command(name="generate")
def generate_command(ctx: typer.Context) -> None:
    """Alias: generate every lifecycle (base-image only with --base-only) without the apply step."""
    _run(_loaded(ctx), [Lifecycle.BASE_IMAGE] if is_base(ctx) else all_lifecycles(), apply=False, commit=False)


@app.command(name="upgrade")
def upgrade_command(
    ctx: typer.Context,
    kind: Annotated[str, typer.Argument(help="'instance' or 'image'")],
    name: Annotated[str, typer.Argument(help="The instance or instance-image name")],
    to: Annotated[str | None, typer.Option("--to",
        help="Target build id; default: the head of the relevant series in lineage")] = None,
    runtime: Annotated[str | None, typer.Option("--runtime",
        help="For images baked on several runtimes: which runtime's pin moves")] = None,
) -> None:
    """Move exactly one pin (DESIGN §3F5) -- the only way an instance or image
    changes the build it is bound to. Image pins are per runtime."""
    try:
        previous, target = upgrade(_loaded(ctx), kind, name, to, runtime)
    except Exception as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.secho(f"{kind} {name}: pin moved {previous} -> {target}", fg=typer.colors.GREEN)


@app.command(name="preflight")
def preflight_command(
    typer_cntx: typer.Context,
    strict: Annotated[bool, typer.Option("--strict",
        help="Also exit 1 when a session expires within config.preflight.expected_run_minutes")] = False,
) -> None:
    """The credential sessions the configuration's runtimes and state
    backends need, each read by its own plugin from the caches over the
    loaded configuration (the load reaches no cloud) -- never a credential
    value; a plugin may make one read-only call to decide whether a lapsed
    token still renews. The Justfile's `full-test` gates its
    provider-reading legs on this. Exit 0 when every session is present; 2
    when one is absent or EXPIRED (a run, `validate --online` and the
    deferred steps would refuse); 1 with --strict when one expires within
    the expected run length. A session whose expiry cannot be read (static
    keys) is present and NOT JUDGED: exit 0, and the closing line says so
    instead of "every session present". Each session line names what was
    read and, when the session is absent, lapsed or shorter than the
    expected run, the command that renews it. Two installed plugins that
    register the same bare words with different classes (an old package
    left beside its renamed one) are warned of first, one line per
    classification naming both namespaces with their distributions and
    the words; the warning does not change the exit."""
    ctx = _loaded(typer_cntx)
    # the installed plugins are the run's registry's: a bare word two of them share is refused at use
    for shared in shared_bare_words(ctx.reg):
        typer.secho(shared.line(), fg=typer.colors.YELLOW)
    lines, absent, expired, blocking, unjudged = session_readiness(ctx)
    if not lines:
        typer.secho(f"preflight: no runtimes declared under {ctx.root_dir} (cfg/runtime-builders.yml)",
                    fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    for line in lines:
        colour = (typer.colors.RED if line in absent or line in expired
                  else typer.colors.YELLOW if line in blocking or line in unjudged else None)
        typer.secho(line, fg=colour)
    # a credential the environment sets but leaves EMPTY is a failure,
    # not an absence -- reported by name, never by value
    # the classes asked are those of the builders THIS configuration declares: a provider installed beside it
    # and not used by it has no say in what counts as a credential here
    declared_builders = [type(b) for b in (*ctx.runtime_builders.values(), *ctx.group_builders.values())]
    empty = empty_environment_credentials(ctx.reg, declared=declared_builders)
    for name in empty:
        typer.secho(f"environment: {name} is set but EMPTY -- a credential that exists with no value "
                    "is a failure, not an absence", fg=typer.colors.RED)
    if empty:
        typer.secho("preflight: an environment credential is set but empty (see above); "
                    "give it its value or unset it", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    if absent or expired:
        typer.secho("preflight: a session is absent or has EXPIRED -- a run, `validate --online` and the deferred "
                    "steps cannot use it; renew it (the session line above names the command)",
                    fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    if strict and blocking:
        typer.secho("preflight: a session expires before the expected run length (see above); "
                    "renew it or lower config.preflight.expected_run_minutes", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    if unjudged:
        # a session with no readable expiry is present
        # and NOT JUDGED; the closing line says so and is never green over it
        typer.secho(f"preflight: {len(lines) - len(unjudged)} session(s) present; {len(unjudged)} {NOT_JUDGED} "
                    f"({NOT_JUDGED_WHY})", fg=typer.colors.YELLOW, err=True)
        return
    typer.secho("preflight: every session present", fg=typer.colors.GREEN, err=True)


@app.command(name="encrypt")
def encrypt_command(
    typer_cntx: typer.Context,
    value: Annotated[str | None, typer.Argument(help="a value to encrypt (or '-' for stdin); omit with --file")] = None,
    file: Annotated[list[Path] | None, typer.Option("--file", help="a YAML file to encrypt in place (repeatable)")] = None,
    field: Annotated[list[str] | None, typer.Option("--field", help="a field NAME whose scalar values and list elements are encrypted in each --file (repeatable)")] = None,
) -> None:
    """Encrypt a value, or fields of files in place, to the configuration's
    `encryption.recipients`. Each value becomes its own
    ENC[age:...] marker -- a list entry by entry -- and everything else in a
    file is preserved byte for byte. Needs no identity."""
    root: Path = typer_cntx.obj["config_root"]
    try:
        recipients = recipients_from_config(root)
    except Exception as e:      # a message, not a traceback
        typer.secho(f"encrypt: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    if file:
        if not field:
            typer.secho("encrypt: --file needs at least one --field", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2)
        total = 0
        for f in file:
            text, n = encrypt_fields_in_text(f.read_text(), field, recipients)
            if n:
                f.write_text(text)
            total += n
            typer.secho(f"encrypt: {n} value{'s' if n != 1 else ''} in {f}", err=True)
        typer.secho(f"encrypt: {total} value{'s' if total != 1 else ''} encrypted to {len(recipients)} recipient{'s' if len(recipients) != 1 else ''}", err=True)
        return
    if value is None:
        typer.secho("encrypt: give a value (or '-' for stdin), or --file with --field", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    plain = sys.stdin.read().rstrip("\n") if value == "-" else value
    typer.echo(encrypt_value(plain, recipients))


@app.command(name="decrypt")
def decrypt_command(
    value: Annotated[str | None, typer.Argument(help="an ENC[age:...] marker (or '-' for stdin)")] = None,
    as_json: Annotated[bool, typer.Option(
        "--json", help="terraform `external` data source protocol (stage 34): read a JSON "
                       "object of markers on stdin, print it decrypted; unmarked values pass through")] = False,
    file: Annotated[list[Path] | None, typer.Option("--file", help="a YAML file to DECRYPT in place (repeatable); the inverse of `encrypt --file`")] = None,
    field: Annotated[list[str] | None, typer.Option("--field", help="a field NAME whose markers are written in clear in each --file (repeatable)")] = None,
) -> None:
    """Decrypt one marker with the identity in CSIS_CONFIG_IDENTITY and print
    the plaintext -- for the operator, never for a script that logs. With
    --json it is the program behind every generated root's
    `data "external" "sensitive"`, run by terraform at plan time."""
    try:
        if file:
            if not field:
                typer.secho("decrypt: --file needs at least one --field", fg=typer.colors.RED, err=True)
                raise typer.Exit(code=2)
            total = 0
            for f in file:
                text, n = decrypt_fields_in_text(f.read_text(), field)
                if n:
                    f.write_text(text)
                total += n
                typer.secho(f"decrypt: {n} value{'s' if n != 1 else ''} in {f}", err=True)
            typer.secho(f"decrypt: {total} value{'s' if total != 1 else ''} written in clear", err=True)
            return
        if as_json:
            query = json.loads(sys.stdin.read() or "{}")
            if not isinstance(query, dict):
                raise ValueError("expected a JSON object of string values on stdin")
            result = {str(k): (decrypt_marker(v) if isinstance(v, str) and is_marker(v) else str(v))
                      for k, v in query.items()}
            typer.echo(json.dumps(result, sort_keys=True), nl=False)
            return
        if value is None:
            raise ValueError("a marker is required (or '-' for stdin, or --json)")
        marker = sys.stdin.read().strip() if value == "-" else value
        typer.echo(decrypt_marker(marker), nl=False)
    except ValueError as e:
        typer.secho(f"decrypt: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None


@app.command(name="mask")
def mask_command(
    typer_cntx: typer.Context,
    minimum: Annotated[int, typer.Option("--min", help="the shortest plaintext to mask: a short common word masks unrelated log text")] = 8,
) -> None:
    """Print a ``::add-mask::`` line for every value the configuration carries
    encrypted, so a CI log never shows one.

    Masking is a blocklist and cannot be complete -- a value that is wrapped,
    quoted or split across lines evades it -- so it is the last line of
    defence, not the first: the emission carries the ciphertext, and the
    committed tree is scanned for these same plaintexts before every commit."""
    import yaml
    root = Path(typer_cntx.obj.get("config_root") or os.getcwd())
    reset_decrypted_plaintexts()
    # a masking pass that skipped a file is a pass that may leak, so every
    # per-file failure -- the identity that cannot open a marker, a file that
    # does not parse, a marker that is malformed -- ends the command with
    # exit 1 naming the file. Each used to be swallowed, and a missing
    # identity printed nothing and exited 0.
    failures: list[str] = []
    for path in sorted(root.rglob("*.y*ml")):
        if ".git" in path.parts or "generated" in path.parts or PRIVATE_DIRNAME in path.parts:
            continue
        try:
            decrypt_tree(yaml.safe_load(path.read_text()), source=str(path))
        except Exception as e:
            failures.append(f"{path}: {e}")
    if failures:
        for f in failures:
            typer.secho(f"mask: {f}", fg=typer.colors.RED, err=True)
        typer.secho(f"mask: FAILED -- {len(failures)} file(s) could not be read for masking; nothing is masked "
                    "and the log would show every plaintext", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    for value in sorted(decrypted_plaintexts(include_public_by_decision=True)):
        if len(value) >= minimum:
            for line in value.splitlines():
                if len(line) >= minimum:
                    typer.echo(f"::add-mask::{line}")


@app.command(name="materialize")
def materialize_command(
    typer_cntx: typer.Context,
    source: Annotated[Path, typer.Argument(help="the generated directory (or file) to materialize")],
    destination: Annotated[Path | None, typer.Argument(
        help="where to write it (default: the mirror of SOURCE under the root's _private/)")] = None,
) -> None:
    """Copy a generated root into the private mirror, substituting every
    ENC[age:...] with its plaintext, and print where it landed.

    The committed emission carries the ciphertext; the tools cannot read that,
    so every deferred command runs from the mirror instead. The mirror is
    never committed. Needs CSIS_CONFIG_IDENTITY; loads no configuration."""
    root = Path(typer_cntx.obj.get("config_root") or os.getcwd())
    src = source if source.is_absolute() else (Path(os.getcwd()) / source)
    try:
        dst = Path(destination) if destination else mirror_path(root, src)
        ensure_ignored(root)
        for name in sync_back(src, dst):
            log.info("materialize: synced back from the mirror: %s", name)
        written, substituted = materialize(src, dst)
        log.info("materialize: %d file(s), %d carrying ciphertext -> %s", written, substituted, dst)
        typer.echo(str(dst), nl=False)
    except (ValueError, OSError) as e:
        typer.secho(f"materialize: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None


from cs_image_system.system.starters import DEFAULT_STARTER as _DEFAULT_STARTER
from cs_image_system.system.starters import STARTERS as _STARTERS

# the help is built from the list the command accepts, so it cannot fall behind it
_STARTER_HELP = (f"the starter tree: {', '.join(_STARTERS)}; a new tree defaults to {_DEFAULT_STARTER}, "
                 "an existing one to the starter its workflow came from")


@app.command(name="init-config")
def init_config_command(
    destination: Annotated[Path, typer.Argument(help="the configuration repository to write (new, empty, or existing)")],
    starter: Annotated[str | None, typer.Option("--from", help=_STARTER_HELP)] = None,
    force: Annotated[bool, typer.Option("--force", help="overwrite a release-owned file that exists and differs")] = False,
    changes_since: Annotated[Path | None, typer.Option(
        "--changes-since", help="write nothing: list the release-owned files this release changed in the tree, "
        "given the PREVIOUS release's starters directory (its wheel's cs_image_system/system/starters)")] = None,
    porcelain: Annotated[bool, typer.Option(
        "--porcelain", help="with --changes-since: one line per entry, `<class> <path>` (refresh, edited, added); "
        "exit 0 when nothing is edited, 1 when something is, 2 when the comparison cannot be made")] = False,
) -> None:
    """Write a starter configuration repository from this release.

    A destination that does not exist, is empty, or is a fresh clone holding
    only .git takes the WHOLE starter: the YAML, the Justfile, the workflow,
    the hook, .gitignore, the terraform modules (module_source_base:
    tfmodules) and .csis-version pinned to this release. A destination that
    already holds a configuration takes only the parts the release owns (the
    same list without the YAML), so an existing repository gains or refreshes
    them; a release-owned file that exists and differs is refused by name
    unless --force. Any other directory is refused and nothing is written. An existing tree is refreshed
    from the starter its workflow came from (--from names another), its
    values where the release has REPLACE-ME are kept, and its .csis-version
    is never moved backwards. Loads no configuration.

    With --changes-since PREVIOUS_STARTERS nothing is written: the command lists
    which release-owned files this release changed in the tree,
    split into those the tree still holds as the previous release wrote them
    and those it has also edited, and exits 1 when there is any. A terraform
    module is one entry, judged by its stamp: a copy nobody edited is safe
    to refresh, an edited one is listed as edited. With --porcelain the list
    is for a recipe: `<class> <path>` per line, exit 1 only when something
    is edited (what `just take` reads before it refreshes by itself)."""
    if porcelain and changes_since is None:
        typer.secho("init-config: --porcelain is the form of --changes-since; name the previous starters",
                    fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    if changes_since is not None:
        try:
            changes = _changes_since(destination, changes_since, starter)
        except ValueError as e:
            typer.secho(f"init-config: {e}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2) from None
        for line in changes.porcelain() if porcelain else changes.lines():
            typer.echo(line)
        if changes.edited or (not porcelain and not changes.clear):
            raise typer.Exit(code=1)
        return
    try:
        report = init_config(destination, starter, force=force)
    except ValueError as e:
        typer.secho(f"init-config: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from None
    except (OSError, RuntimeError) as e:
        typer.secho(f"init-config: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    for line in report.lines():
        refused = line.startswith("init-config: REFUSED")
        typer.secho(line, fg=typer.colors.RED if refused else None, err=refused)
    if not report.ok:
        raise typer.Exit(code=1)
    if report.whole_tree:
        typer.echo("init-config: next: git init, just init, then replace every REPLACE-ME "
                   "(the tree's README says which values are yours)")


@app.command(name="modules")
def modules_command(
    write: Annotated[Path | None, typer.Option(
        "--write", help="write every installed module into this directory (a tree's modules directory), "
        "each copy stamped; a copy edited in the tree is refused by name")] = None,
    force: Annotated[bool, typer.Option(
        "--force", help="with --write: replace an unstamped copy that differs from the release's")] = False,
) -> None:
    """List the terraform modules the installed plugins ship, or write them
    into a tree.

    Without --write, one line per module: its name, the plugin's namespace
    and release, and the module's directory inside the installed plugin.
    With --write DIR, every module is materialised into DIR and stamped
    (.csis-module: the plugin, the release, the content hash): an absent
    copy is written, an unmodified copy of another release is refreshed, a
    copy identical to the release's is kept, an unstamped identical copy is
    adopted, an edited copy is REFUSED by name whatever the flags (keep it
    by naming the module in `config: module_sources`, or delete it to take
    the release's), and an unstamped copy that differs is refused unless
    --force. Loads no configuration; exits 1 when anything was refused."""
    if write is None:
        for name, module in installed_modules().items():
            typer.echo(f"{name}  {module.namespace} {module.version}  {module.path}")
        return
    try:
        report = materialise_modules(write, force=force)
    except ValueError as e:
        typer.secho(f"modules: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from None
    except OSError as e:
        typer.secho(f"modules: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    for line in report.lines():
        refused = line.startswith("modules: REFUSED")
        typer.secho(line, fg=typer.colors.RED if refused else None, err=refused)
    if not report.ok:
        raise typer.Exit(code=1)


@app.command(name="bootstrap")
def bootstrap_command(
    typer_cntx: typer.Context,
    quiet: Annotated[bool, typer.Option("--quiet", help="take every default; a question whose default cannot be derived is refused by name")] = False,
    answers: Annotated[Path | None, typer.Option("--answers", help="read earlier answers from this file instead of the tree's bootstrap.yaml")] = None,
    section: Annotated[list[str] | None, typer.Option("--section", help="interview only these sections (repeatable); the others keep their earlier answers")] = None,
) -> None:
    """The one-time initialisation as terraform, from an interview.

    Run in a configuration repository. Loads no configuration: the sessions
    and federation it makes may not exist yet. Reads the checkout (git
    remote, gh api) and the raw cfg/*.yml for defaults, asks each section's
    questions (GitHub from base; the clouds' from their plugins), writes the
    answers to bootstrap.yaml at the root of the tree, and generates
    generated/bootstrap/ from them: one root module, bootstrap.auto.tfvars,
    set-secrets.sh and a README. Every run regenerates that directory from
    the answers; applying it is the operator's act (tofu apply there)."""
    root = Path(typer_cntx.obj.get("config_root") or os.getcwd())
    if not (root / "cfg").is_dir():
        typer.secho(f"bootstrap: {root} holds no cfg/ -- run it in a configuration repository", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    sections = discover()
    facts = gather(root)
    try:
        prior = read_answers(answers or (root / ANSWERS_FILE))
        result = run_interview(sections, facts, quiet=quiet, prior=prior, only=section or None)
    except Refused as e:
        typer.secho(f"bootstrap: refused: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from None
    except ValueError as e:
        typer.secho(f"bootstrap: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from None
    write_answers(root / ANSWERS_FILE, result)
    try:
        written = regenerate(root, sections=sections) or []
    except Refused as e:
        # two sections that cannot share one root (one provider declared two ways): the answers are kept
        typer.secho(f"bootstrap: refused: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from None
    wanted = [name for name, a in sorted(result.items()) if a.get("wanted")]
    typer.echo(f"bootstrap: answers in {ANSWERS_FILE}; sections wanted: {', '.join(wanted) or 'none'}")
    for p in written:
        typer.echo(f"bootstrap: wrote {p.relative_to(root)}")
    rendered = [s.render(result[s.name]) for s in sorted(sections, key=lambda s: s.name)
                if (result.get(s.name) or {}).get("wanted")]
    by_hand = [line for r in rendered for line in r.by_hand]
    if by_hand:
        typer.echo("bootstrap: by hand, still:")
        for line in by_hand:
            typer.echo(f"  - {line}")
    # the apply acts as whoever these name -- the identities
    # the interview asked as -- so they are printed here, not left to a 403
    typer.echo("bootstrap: next: review generated/bootstrap/README.md, then, in this shell:")
    for name, value, _why in apply_env(rendered):
        typer.echo(f"  export {name}={value}")
    typer.echo("  cd generated/bootstrap && tofu init && tofu plan && tofu apply && cd ../..")
    typer.echo("  bash generated/bootstrap/set-secrets.sh")
    typer.echo("bootstrap: commit bootstrap.yaml and generated/bootstrap together")


@app.command(name="config-drift")
def config_drift_command(typer_cntx: typer.Context) -> None:
    """Is the committed emission current with the declarations?

    A headless dry `run --all` in a process of its own over a private copy of
    the configuration (its .git, generated/, _private/ and provider cache
    left out), compared with the generated/ tree committed at HEAD. What it
    is doing is said on stderr as it goes -- the copy, each lifecycle, each
    root's init -- with the time each took: a refresh takes minutes. Tool residue, the run-local
    files, run ids and the run's date stamp in image names are normalised
    on both sides; nothing else legitimately differs, so an absolute path in
    the emission IS drift. Exit 0 when current, 1 with the diff when the
    committed emission is BEHIND the configuration, 2 when nothing is
    committed under generated/ or the dry run itself fails. A dry run's init
    skips the backend, so no state access is needed. The copy's run needs
    what a dry run needs: CSIS_CONFIG_IDENTITY where the tree holds encrypted
    values, and a cloud runtime's session where the run asks that cloud (the
    vendor's newest image under a base not yet baked); a load alone needs no
    session."""
    root = Path(typer_cntx.obj.get("config_root") or os.getcwd())
    code, lines = config_drift(root, progress=lambda line: typer.echo(line, err=True))
    for line in lines:
        typer.secho(line, fg=typer.colors.GREEN if code == 0 else typer.colors.RED if line.startswith(
            ("config-drift: the committed emission is BEHIND", "config-drift: nothing", "config-drift: the dry run")) else None,
            err=code != 0)
    if code:
        raise typer.Exit(code=code)


@app.command(name="runtime-unchanged")
def runtime_unchanged_command(
    typer_cntx: typer.Context,
    runtime: Annotated[str, typer.Argument(help="the runtime whose emission is compared")],
    ref: Annotated[str, typer.Option("--ref", help="the git ref to compare against (default HEAD)")] = "HEAD",
) -> None:
    """Has a runtime's emission changed since REF?

    The runtime's builder directories (`runtime describe` -> `emission`) in
    the working tree, normalised like config-drift, against the same paths at
    REF in the configuration repository. Exit 0 when unchanged, or when the
    vendor's newest image moved under a base not yet baked and nothing else
    (said, with the moves), 1 with the diff when a declaration of that runtime
    changed, 2 for an unknown runtime. CI's performing job asks this of the
    runtime that stays out of CI by the cost decision: a change there fails
    the job loudly rather than bake."""
    code, lines = runtime_unchanged(_loaded(typer_cntx), runtime, ref)
    for line in lines:
        typer.secho(line, fg=typer.colors.GREEN if code == 0 else typer.colors.RED if line.startswith("runtime-unchanged:") else None,
                    err=code != 0)
    if code:
        raise typer.Exit(code=code)


@app.command(name="public-safe")
def public_safe_command(
    typer_cntx: typer.Context,
    staged: Annotated[bool, typer.Option("--staged", help="scan the git index (what a commit would publish) instead of the tree")] = False,
    tree: Annotated[Path | None, typer.Option("--tree", help="the tree to scan (default: --root-dir or the current directory)")] = None,
    config: Annotated[Path | None, typer.Option("--config", help="the _config.yml whose public_safe.allow applies (default: the tree's, or the frozen fixture's in the system repository)")] = None,
) -> None:
    """Public-safe by construction: refuse material that must never
    be public -- keys, tokens, PEM bodies, an age identity, a service-account
    file, plans and state by name; addresses and long tokens outside prose and
    tests -- in a tree or in the index. Exit 1 with every finding; allow a
    value by decision in cfg/_config.yml public_safe.allow."""
    root = Path(tree) if tree is not None else Path(typer_cntx.obj["config_root"])
    root = root.resolve()
    cfg = Path(config) if config is not None else config_for(root)
    allow = allow_from_config(cfg)
    if staged:
        top = git_toplevel(root)
        if top is None:
            typer.secho(f"public-safe: {root} is not inside a git repository", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2)
        findings, count, scope = scan_staged(top, allow), len(staged_paths(top)), f"the index of {top}"
    else:
        files = candidate_files(root)
        findings, count, scope = scan_tree(root, allow, files), len(files), str(root)
    if findings:
        typer.echo(format_findings(findings))
        typer.secho(f"public-safe: REFUSED -- {len(findings)} finding{'s' if len(findings) != 1 else ''} in "
                    f"{count} file{'s' if count != 1 else ''} ({scope}); allow a value by decision in "
                    f"cfg/_config.yml public_safe.allow, never by silence", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    typer.secho(f"public-safe: {count} file{'s' if count != 1 else ''} in {scope} hold nothing that must not be "
                f"public (allow list: {cfg if cfg else 'none'})", err=True)


@app.command(name="reencrypt")
def reencrypt_command(
    typer_cntx: typer.Context,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="report what would change; write nothing")] = False,
) -> None:
    """Rotate every encrypted value under the configuration root to the
    CURRENT `encryption.recipients`: decrypt each with CSIS_CONFIG_IDENTITY,
    re-encrypt to all recipients, write in place. Run after adding or
    removing a recipient. Nothing is written unless every value opens."""
    root: Path = typer_cntx.obj["config_root"]
    try:
        recipients = recipients_from_config(root)
        identities = identities_from_env()
    except Exception as e:      # a message, not a traceback
        typer.secho(f"reencrypt: NOTHING written -- {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    files = sorted({p for pat in ("*.yml", "*.yaml") for p in root.rglob(pat) if p.is_file() and ".git" not in p.parts and "generated" not in p.parts})
    rewrites: list[tuple[Path, str, int]] = []
    for f in files:
        text = f.read_text()
        if not INLINE_MARKER_RE.search(text):
            continue
        try:
            new_text, n = rotate_text(text, identities, recipients)
        except ValueError as e:
            typer.secho(f"reencrypt: NOTHING written -- {f}: {e}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1) from None
        rewrites.append((f, new_text, n))
    total = 0
    for f, new_text, n in rewrites:
        if not dry_run:
            f.write_text(new_text)
        total += n
        typer.secho(f"{'would rotate' if dry_run else 'rotated'} {n} value{'s' if n != 1 else ''} in {f}", err=True)
    typer.secho(f"{'would rotate' if dry_run else 'rotated'} {total} value{'s' if total != 1 else ''} to {len(recipients)} recipient{'s' if len(recipients) != 1 else ''}", err=True)


@app.command(name="test-mods")
def test_mods_command(
    ctx: typer.Context,
    image: Annotated[list[str] | None, typer.Option("--image", help="Only these instance images")] = None,
    force: Annotated[bool, typer.Option("--force", help="Re-test mods that already passed")] = False,
    strict: Annotated[bool, typer.Option("--strict", help="Exit nonzero when any test did not run for any reason (an OS family with no local test image included)")] = False,
    stand_in: Annotated[str | None, typer.Option("--stand-in", help="The runtime type that supplies the local container, when more than one installed plugin can")] = None,
    allow_not_run: Annotated[bool, typer.Option("--allow-not-run", help="Record tests that could not run (no stand-in installed, or its daemon did not answer) as excluded, and exit 0")] = False,
) -> None:
    """Run every modification against a throwaway local container, twice
    (apply + idempotence); results in meta-state/mod-tests.yaml (EXPLORE).

    The container comes from the local stand-in: the one installed runtime
    that declares it can supply one, or the one --stand-in names when
    several can. Tests that could not run are a failure, never a pass,
    unless --allow-not-run asks for the exclusion."""
    loaded = _loaded(ctx)
    try:
        chosen = stand_in_runtime_type(loaded.reg.runtime_builder_classes(), stand_in,
                                       namespaces=registry_namespaces(loaded.reg))
    except StandInChoiceError as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    if chosen is not None:
        typer.secho(f"stand-in: {chosen} ({'named with --stand-in' if stand_in else 'the only one installed'})", err=True)
    results = run_mod_tests(loaded, images=image, force=force, stand_in=stand_in)
    typer.echo(json.dumps([r.to_dict() for r in results], indent=2, sort_keys=True))
    failed = [r for r in results if r.status == "fail" or r.idempotent is False]
    skipped = [r for r in results if r.status in ("skipped", "unsupported")]
    # what could not run for want of a stand-in: its daemon did not answer, or
    # (with none installed) there was no container to name at all
    not_run = [r for r in results if r.status == "skipped" or (chosen is None and r.status == "unsupported")]
    unstarted = [r for r in results if r.status == "unstarted"]
    if not_run:
        why = (f"{chosen} did not answer ({not_run[0].detail})" if chosen is not None
               else "no installed plugin can serve")
        typer.secho(f"stand-in: {why}; the modification tests did not run"
                    + (" (excluded: --allow-not-run)" if allow_not_run else ""),
                    fg=typer.colors.YELLOW if allow_not_run else typer.colors.RED, err=True)
    for r in failed:
        typer.secho(f"FAIL {r.image}/{r.mod}: rc={r.first_run_rc}/{r.second_run_rc} idempotent={r.idempotent} "
                    f"{r.changes_on_rerun or r.detail[:200]}", fg=typer.colors.RED, err=True)
    for r in unstarted:
        # nothing about the modification was tested; the daemon's words, not a traceback
        typer.secho(f"CANNOT START {r.image}/{r.mod}: {r.detail}", fg=typer.colors.RED, err=True)
    if failed or unstarted or (strict and skipped) or (not_run and not allow_not_run):
        raise typer.Exit(code=1)
    typer.secho(f"mod tests: {len(results) - len(skipped)} tested, {len(skipped)} skipped, 0 failed",
                fg=typer.colors.GREEN)
@app.command(name="release")
def release_command(
    ctx: typer.Context,
    image: Annotated[str | None, typer.Argument(help="The image series (instance or base image name)")] = None,
    build: Annotated[str, typer.Option("--build", help="Build id to release (default: the series head)")] = "",
    model: Annotated[str, typer.Option("--model", help="The model this build is released for")] = "default",
    note: Annotated[str, typer.Option("--note")] = "",
    runtime: Annotated[str | None, typer.Option("--runtime",
        help="Which runtime's series head to release when --build is not given")] = None,
    declared: Annotated[bool, typer.Option("--declared",
        help="Release every image's verified head per its declared `release: {model}` (stage 14); "
             "the release lifecycle's deferred step")] = False,
) -> None:
    """Mark a tested build as released for a model (EXPLORE release lifecycle)."""
    gctx = _loaded(ctx)
    if declared:
        targets = declared_release_targets(gctx)
        if not targets:
            typer.echo("release --declared: nothing to release (no verified head without a current release)")
            return
        done = []
        for name, rt, build_id, m in targets:
            try:
                release(gctx, name, build_id, model=m, note=f"declared release ({rt})")
            except ReleaseError as e:
                typer.secho(f"release refused: {e}", fg=typer.colors.RED, err=True)
                raise typer.Exit(code=1) from None
            done.append(f"{name}@{rt} {build_id} -> {m}")
        typer.secho("released: " + "; ".join(done), fg=typer.colors.GREEN)
        return
    if not image:
        typer.secho("release: an image name is required (or --declared)", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    build_id = build or str((gctx.meta_state.series_head(image, runtime) or {}).get("build_id") or "")
    if not build_id:
        typer.secho(f"release: no build of {image!r} recorded in lineage", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    try:
        entry = release(gctx, image, build_id, model=model, note=note)
    except ReleaseError as e:
        typer.secho(f"release refused: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.echo(json.dumps(entry, indent=2, sort_keys=True))
    typer.secho(f"released {image} {build_id} for model {model}", fg=typer.colors.GREEN)


@app.command(name="state-migration")
def state_migration_command(
    typer_cntx: typer.Context,
    action: Annotated[str, typer.Argument(
        help="begin: write the previous location beside the root, refuse a non-empty new location, back the "
             "old state up and leave the root initialised against the previous location; finish: record the "
             "move once the plan at the new location was clean; backup: pull the state at the root's location "
             "and keep it beside the root before a pre-plan `state rm` (stage 61 item 3)")],
    workspace: Annotated[str, typer.Option("--workspace", help="The terraform workspace (its builder's name)")],
    run: Annotated[str, typer.Option("--run", help="The id of the migrating run")],
    tofu: Annotated[str, typer.Option("--tofu", help="tofu/terraform binary")] = "tofu",
    backend_config: Annotated[Path | None, typer.Option("--backend-config",
        help="The root's .tfbackend.hcl (the NEW location); begin only")] = None,
    location: Annotated[str | None, typer.Option("--location",
        help="The new location as its type renders it (<type>://<container>/<key>); begin only")] = None,
) -> None:
    """One step of a state migration, emitted into a root's runner by
    `run --migrate-state <workspace>`; never a by-hand command."""
    gctx = _loaded(typer_cntx)
    # the root the runner entered, not the configuration root the load moved to
    cwd = Path(typer_cntx.obj.get("invoked_cwd") or os.getcwd())
    if action == "begin":
        code = begin(gctx, workspace, tofu, backend_config, run, cwd, new_location=location)
    elif action == "finish":
        code = finish(gctx, workspace, run, cwd)
    elif action == "backup":
        code = backup(gctx, workspace, tofu, run, cwd)
    else:
        typer.secho(f"state-migration: the action is begin, finish or backup, not {action!r}",
                    fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    if code:
        raise typer.Exit(code=code)


@app.command(name="prune-attachments")
def prune_attachments_command(
    typer_cntx: typer.Context,
    builder: Annotated[str, typer.Option("--builder", help="The identity (group) builder whose root this is")],
    run: Annotated[str, typer.Option("--run", help="The id of the running run")],
    tofu: Annotated[str, typer.Option("--tofu", help="tofu/terraform binary")] = "tofu",
) -> None:
    """One step of an identity root's runner, after its init
    and before its plan, in the initialised root -- drop from terraform state
    the membership attachments the declaration no longer has and the
    provider no longer holds, after a state backup. Never a by-hand command."""
    gctx = _loaded(typer_cntx)
    gb = gctx.group_builders.get(builder)
    if gb is None:
        typer.secho(f"prune-attachments: no group builder named {builder!r}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    cwd = Path(typer_cntx.obj.get("invoked_cwd") or os.getcwd())
    code = gb.prune_stale_attachments(tofu, run, cwd)
    if code:
        raise typer.Exit(code=code)


@app.command(name="gate-plan")
def gate_plan_command(
    plan_json: Annotated[Path | None, typer.Argument(
        help="Output of `tofu show -json <planfile>` (omit when passing --planfile)")] = None,
    planfile: Annotated[Path | None, typer.Option("--planfile",
        help="A saved plan (`plan -out`); converted with `<tofu> show -json` locally")] = None,
    tofu: Annotated[str, typer.Option("--tofu", help="tofu/terraform binary for --planfile")] = "tofu",
    allow_destroy: Annotated[list[str] | None, typer.Option("--allow-destroy",
        help="Resource address (or address prefix) whose destruction is operation-driven "
             "and therefore whitelisted")] = None,
    allow_destroy_from: Annotated[list[Path] | None, typer.Option("--allow-destroy-from",
        help="A file of addresses, one a line, that this root's own runner step sanctioned (a membership "
             "the declaration dropped); each matches exactly, and a missing file sanctions nothing")] = None,
    require_unmounted: Annotated[list[str] | None, typer.Option("--require-unmounted",
        help="<instance>:<storage> pairs whose detach this plan carries; each needs a successful "
             "unmount receipt in ./unmount-receipts (stage 10.14)")] = None,
) -> None:
    """Apply gate: fail unless every planned destroy is whitelisted (DESIGN N19)
    and every detach was unmounted first."""
    missing = []
    for pair in require_unmounted or []:
        inst, _, storage = pair.partition(":")
        receipt = read_receipt(Path.cwd(), inst, storage)
        if not receipt or not receipt.get("ok"):
            missing.append(pair)
    if missing:
        for pair in missing:
            typer.secho(f"DETACH NOT UNMOUNTED: {pair} has no successful unmount receipt "
                        "(unmount storage ..., or unmount storage --confirm)", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=3)
    if planfile is not None:
        stale_reason = planfile_is_stale(planfile)
        if stale_reason:
            # scoped-runs (finding 33): a failed plan once left the previous
            # sequence's tfplan behind and the gate judged the wrong plan.
            typer.secho(f"STALE PLANFILE: {stale_reason}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=3)
        plan = plan_json_from_planfile(planfile, tofu)
    elif plan_json is not None:
        plan = plan_json
    else:
        typer.secho("gate-plan: pass a plan JSON file or --planfile", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    sanctioned = [a for f in allow_destroy_from or [] for a in sanctioned_addresses(f)]
    violations = gate_plan(plan, allow_destroy or [], allow_exact=sanctioned)
    for v in violations:
        typer.secho(f"DESTROY NOT WHITELISTED: {v}", fg=typer.colors.RED, err=True)
    if violations:
        raise typer.Exit(code=3)
    document = plan if isinstance(plan, dict) else json.loads(Path(plan).read_text())
    for address in planned_destroys(document):
        if address in sanctioned:
            typer.secho(f"Destroy sanctioned by the declaration: {address}", fg=typer.colors.YELLOW)
    typer.secho("Plan passes the apply gate.", fg=typer.colors.GREEN)


@app.command(name="apply-check")
def apply_check_command(
    lifecycle: Annotated[str, typer.Option("--lifecycle",
        help="The apply_<lifecycle> config key to check (identity, storage, instances, release)")],
    config_root: Annotated[Path | None, typer.Option("--config-root",
        help="Config tree root (default: walk up from the working directory "
             "to the nearest dir containing cfg/_config.yml)")] = None,
    apply_root: Annotated[str | None, typer.Option("--root",
        help="The terraform root (builder name) this apply belongs to; with a "
             "list-valued apply_<lifecycle> flag, only listed roots may apply")] = None,
    root_alias: Annotated[list[str] | None, typer.Option("--root-alias",
        help="Other names the root answers to in the flag list (e.g. its runtime)")] = None,
    overlay: Annotated[list[Path] | None, typer.Option("--overlay",
        help="Overlay file(s) the run was generated under; their 'config:' keys "
             "are re-read over cfg/_config.yml NOW, exactly as generation read them")] = None,
    apply_runtime: Annotated[str | None, typer.Option("--apply-runtime",
        help="The run was started with --apply-runtime: storage/instance roots of this runtime may apply")] = None,
) -> None:
    """Execution-time apply guard (scoped-runs, finding 24): re-reads the
    ``config: apply_<lifecycle>`` flag NOW and exits nonzero when it is off,
    so a runner script generated under yesterday's flags cannot apply under
    today's. Emitted by every gated apply sequence just before ``apply``.
    Per-root scoping: the flag may be a list of root/runtime
    names, in which case only a listed root passes."""
    import yaml as _yaml
    root = config_root
    if root is None:
        for cand in [Path.cwd(), *Path.cwd().parents]:
            if (cand / "cfg" / "_config.yml").is_file():
                root = cand
                break
    if root is None or not (root / "cfg" / "_config.yml").is_file():
        typer.secho("apply-check: no cfg/_config.yml found from the working directory up; "
                    "refusing to apply", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=3)
    cfg_root = root
    cfg = (_yaml.safe_load((cfg_root / "cfg" / "_config.yml").read_text()) or {}).get("config") or {}
    for path in overlay or []:
        if not path.is_file():
            typer.secho(f"apply-check: overlay {path} is gone; refusing to apply", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=3)
        cfg.update((_yaml.safe_load(path.read_text()) or {}).get("config") or {})
    flag = cfg.get(f"apply_{lifecycle}", False)
    if apply_runtime and lifecycle in ("storage", "instances"):
        flag = [apply_runtime]                      # the run's execution knob
    if not apply_flag_allows(flag, apply_root, root_alias or ()):
        scope = f" for root {apply_root!r}" if apply_root else ""
        shown = "false" if flag in (False, None) else repr(flag)
        typer.secho(f"apply_{lifecycle} is {shown} NOW in {cfg_root / 'cfg' / '_config.yml'}{scope} — "
                    "this runner script was generated when it allowed the apply; not applying.",
                    fg=typer.colors.RED, err=True)
        raise typer.Exit(code=3)
    typer.secho(f"apply_{lifecycle} allows{' root ' + repr(apply_root) if apply_root else ''}; proceeding.",
                fg=typer.colors.GREEN)


identity_app = typer.Typer(help="Identity-plugin utilities.")
app.add_typer(identity_app, name="identity")


@identity_app.command(name="export-gids")
def export_gids_command() -> None:
    """The gid shim (DESIGN N7): a terraform `data "external"` program.

    Reads the external-provider query (JSON object of strings: identity_type,
    org, team, api_host, groups) on stdin, asks the named identity plugin for
    the groups' gids via its queryable mechanism, and prints a JSON object
    {group: gid}. Credentials come from the environment, never from the query.
    """
    import sys
    try:
        query = json.load(sys.stdin)
        result = export_gids(query)
    except Exception as e:
        typer.secho(f"export-gids: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.echo(json.dumps(result, sort_keys=True))


runtime_app = typer.Typer(help="Configuration-driven facts about a runtime (stage 11.5).")
app.add_typer(runtime_app, name="runtime")


@runtime_app.command(name="describe")
def runtime_describe_command(
    typer_cntx: typer.Context,
    name: Annotated[str, typer.Argument(help="The runtime builder name")],
) -> None:
    """Project/zone, ephemerality, retention, the images baked there, the
    declared storages with their cloud names, the instances -- as JSON, so
    recipes read facts from the configuration instead of hardcoding them."""
    try:
        typer.echo(json.dumps(describe_runtime(_loaded(typer_cntx), name), indent=2, sort_keys=True))
    except ValueError as e:
        typer.secho(f"runtime describe: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None


@app.command(name="empty")
def empty_command(
    typer_cntx: typer.Context,
    runtime: Annotated[str, typer.Option("--runtime", help="The runtime to check")],
) -> None:
    """Assert the runtime holds nothing beyond its declared storages (no
    instances, no custom images, no other disks or buckets) and that the
    strict state query agrees. Exit 1 naming every leftover."""
    ctx = _loaded(typer_cntx)
    try:
        result = emptiness(ctx, runtime)
    except (ValueError, NotImplementedError, RuntimeError) as e:
        typer.secho(f"empty: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from None
    for kind, names in result["leftovers"].items():
        if names:
            unlabelled = set(result.get("unlabelled", {}).get(kind) or [])
            shown = [n + (" (no csis_config)" if n in unlabelled else "") for n in names]
            typer.secho(f"empty: {kind} still present on {runtime}: {', '.join(shown)}", fg=typer.colors.RED, err=True)
        else:
            typer.echo(f"empty: no {kind}" + (" beyond the declared storages" if kind in ("disks", "buckets") else ""))
    for kind, by_owner in sorted((result.get("elsewhere") or {}).items()):
        # another configuration's things, counted and left alone
        for owner, count in sorted(by_owner.items()):
            typer.echo(f"empty: left alone on {runtime}: {count} {kind} of configuration {owner!r}")
    if not result["empty"]:
        raise typer.Exit(code=1)
    report = query_state(ctx)
    write_state_report(ctx, report)
    real = [d for d in report.drift if d.drift != DRIFT_STALE]
    for d in real:
        typer.secho(f"empty: state query drift: {d.kind} {d.name}: {d.detail}", fg=typer.colors.RED, err=True)
    if real or report.hard:
        raise typer.Exit(code=1)
    typer.secho(f"empty: {runtime} holds nothing beyond the declared storages; meta-state agrees",
                fg=typer.colors.GREEN)


lineage_app = typer.Typer(help="Lineage maintenance (stage 11.2).")
app.add_typer(lineage_app, name="lineage")


@lineage_app.command(name="restamp")
def lineage_restamp_command(
    typer_cntx: typer.Context,
    runtime: Annotated[str, typer.Option("--runtime", help="Restamp the series heads baked on this runtime")],
    series: Annotated[list[str] | None, typer.Option("--series", help="Only these series (repeatable)")] = None,
    commit: Annotated[bool, typer.Option("--commit/--no-commit",
        help="Commit the meta-state change in the configuration repository")] = False,
    allow_unpinned: Annotated[bool, typer.Option(ALLOW_FLAG, envvar=ALLOW_ENVVAR,
        help="Let a --commit restamp (under --no-dry-run) go on when the system running is not the release "
             "the tree pins in .csis-version, installed from an index: another version, or a development "
             "checkout (whatever its version says). Without it such a restamp is refused before anything "
             "is computed or written, because it records the fingerprints the code running computes and "
             "the pinned release may not compute the same. A tree without .csis-version, a restamp "
             "without --commit and a dry run are not checked.")] = False,
) -> None:
    """Record the CURRENT input fingerprint on series heads whose recorded
    one predates a fingerprint-recipe change, and re-tag the cloud
    image to match -- an operator statement that those builds are current.
    Under the global --dry-run it reports the plan."""
    ctx = _loaded(typer_cntx)
    _hold_to_pin(Path(ctx.working_path), commit and not ctx.dry_run, allow_unpinned, RESTAMP)
    try:
        results = restamp(ctx, runtime, series)
    except (ValueError, RuntimeError) as e:
        typer.secho(f"restamp: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.echo(json.dumps([r.as_dict() for r in results], indent=2, sort_keys=True))
    if not results:
        typer.secho("restamp: every series head already carries the current fingerprint", fg=typer.colors.GREEN)
        return
    if ctx.dry_run:
        typer.secho(f"restamp (dry run): {len(results)} head(s) would be restamped; pass --no-dry-run",
                    fg=typer.colors.YELLOW)
        return
    if commit:
        sha = commit_meta_state(ctx.working_path, ctx.generation_path, ctx.run_id, ["restamp"], ctx.dry_run)
        if sha:
            typer.secho(f"meta-state committed: {sha}", fg=typer.colors.GREEN)
    typer.secho(f"restamped {len(results)} head(s) on {runtime}", fg=typer.colors.GREEN)


@lineage_app.command(name="relabel")
def lineage_relabel_command(
    typer_cntx: typer.Context,
    runtime: Annotated[str, typer.Option("--runtime", help="Relabel the builds recorded on this runtime")],
    build: Annotated[list[str] | None, typer.Option("--build", help="Only these build ids (repeatable)")] = None,
) -> None:
    """Re-tag cloud images whose lineage tags disagree with their record
    (the state query's `changed` drift) from the record -- the tag side of
    zero-drift-report; `restamp` is the record side -- and give the
    configuration's id (`csis_config`) to every declared storage
    and launched machine on the runtime that stands without it. No
    meta-state change. Under the global --dry-run it reports the plan."""
    ctx = _loaded(typer_cntx)
    try:
        results = relabel(ctx, runtime, build)
    except (ValueError, RuntimeError, NotImplementedError) as e:
        typer.secho(f"relabel: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.echo(json.dumps([r.as_dict() for r in results], indent=2, sort_keys=True))
    if not results:
        typer.secho("relabel: every recorded image carries its record's tags, and every standing storage and "
                    "machine carries the configuration's id", fg=typer.colors.GREEN)
        return
    kinds = ", ".join(f"{n} {k}(s)" for k, n in sorted(
        {k: sum(1 for r in results if r.kind == k) for k in {r.kind for r in results}}.items()))
    if ctx.dry_run:
        typer.secho(f"relabel (dry run): {kinds} would be relabelled; pass --no-dry-run", fg=typer.colors.YELLOW)
        return
    failed = [f"{r.kind} {r.build_id}" for r in results if not r.retagged]
    if failed:
        typer.secho(f"relabel: could not retag {failed}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    typer.secho(f"relabelled {kinds} on {runtime}", fg=typer.colors.GREEN)


unmount_app = typer.Typer(help="Unmount a storage on an instance before its detach (stage 10.14).")
app.add_typer(unmount_app, name="unmount")


@unmount_app.command(name="storage")
def unmount_storage_command(
    typer_cntx: typer.Context,
    instance: Annotated[str, typer.Option("--instance", help="The launched instance")],
    storage: Annotated[str, typer.Option("--storage", help="The storage being detached")],
    mount_point: Annotated[str, typer.Option("--mount-point", help="Where it is mounted on the instance")],
    workdir: Annotated[Path | None, typer.Option("--workdir",
        help="The instance root's workspace (receipts go to <workdir>/unmount-receipts); default: cwd")] = None,
    confirm: Annotated[bool, typer.Option("--confirm",
        help="Do not run anything: record the OPERATOR's assertion that it is unmounted")] = False,
    timeout: Annotated[int, typer.Option("--timeout")] = 300,
) -> None:
    """Unmount the storage ON the instance through the runtime's session
    mechanism and write the receipt gate-plan --require-unmounted checks."""
    wd = (workdir or Path.cwd()).resolve()
    try:
        result = unmount_storage(_loaded(typer_cntx), instance, storage, mount_point, wd, confirm=confirm,
                                 timeout=timeout)
    except (ValueError, NotImplementedError, RuntimeError) as e:
        typer.secho(f"unmount: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.echo(json.dumps(result, indent=2, sort_keys=True))
    typer.secho(f"unmount receipt written for {instance}:{storage}", fg=typer.colors.GREEN)


verify_app = typer.Typer(help="Verify launched instances through the runtime (stage 10.2).")
app.add_typer(verify_app, name="verify")


@verify_app.command(name="instance")
def verify_instance_command(
    typer_cntx: typer.Context,
    name: Annotated[str, typer.Argument(help="The declared instance to verify")],
    expect_build: Annotated[str | None, typer.Option("--expect-build",
        help="The build the instance must have booted (default: its pin / launch record)")] = None,
    timeout: Annotated[int, typer.Option("--timeout", help="Seconds to wait for the startup scripts")] = 600,
    record_only: Annotated[bool, typer.Option("--record-only",
        help="Record the verdict but exit 0 even on failure (the `teardown` failure policy: the "
             "teardown proceeds and `verify assert` fails the run afterwards)")] = False,
) -> None:
    """Run the runtime's verification of a launched instance (serial console,
    booted image, data disks) and record the verdict in meta-state. Exits 1
    on failure -- the runner stops, and an ephemeral instance stays standing."""
    try:
        record = verify_instance(_loaded(typer_cntx), name, expected_build=expect_build, timeout=timeout,
                                 record_only=record_only)
    except VerificationFailed as e:
        typer.echo(json.dumps(e.record, indent=2, sort_keys=True))
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    except (ValueError, NotImplementedError, RuntimeError) as e:
        typer.secho(f"verify: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.echo(json.dumps(record, indent=2, sort_keys=True))
    if record.get("ok"):
        typer.secho(f"instance {name} verified", fg=typer.colors.GREEN)
    else:
        typer.secho(f"instance {name} FAILED verification (recorded; teardown proceeds)", fg=typer.colors.YELLOW, err=True)


@verify_app.command(name="assert")
def verify_assert_command(
    typer_cntx: typer.Context,
    name: Annotated[str, typer.Argument(help="The instance whose last verification must have passed")],
) -> None:
    """Fail (exit 1) if the instance's last recorded verification failed --
    the closing step of the `teardown` failure policy."""
    try:
        assert_last_verification(_loaded(typer_cntx), name)
    except VerificationFailed as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.secho(f"instance {name}: last verification passed", fg=typer.colors.GREEN)


forget_app = typer.Typer(help="Drop a record of something that no longer exists (stage 54).")
app.add_typer(forget_app, name="forget")


@forget_app.command(name="instance")
def forget_instance_command(
    typer_cntx: typer.Context,
    name: Annotated[str, typer.Argument(help="the instance whose records are to be dropped")],
) -> None:
    """Drop a destroyed instance's pin and launch parameters.

    A decommission through the gate does this itself. This is for the case
    where it did not and the records outlived the instance -- a pin with no
    instance is not merely untidy: with `config.require_released_builds` a
    DECLARED instance pinned to a build that was never released makes
    `validate` refuse every run, including the one that would release it.

    Refused while the instance is still declared: the way to remove a live
    instance is to undeclare it and let its destroy apply, which forgets the
    records for you. This only cleans up after that did not happen."""
    ctx = _loaded(typer_cntx)
    if any(i.get_name() == name for i in ctx.instances):
        typer.secho(f"forget: instance '{name}' is still declared -- undeclare it and let its "
                    f"destroy apply (that forgets the records); this is for records that "
                    f"outlived their instance", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2)
    ms = ctx.meta_state
    pin, params = ms.instance_pin(name), ms.launch_params().get(name)
    if pin is None and params is None:
        typer.echo(f"forget: nothing recorded for instance '{name}'")
        return
    ms.remove_instance_pin(name, ctx.run_id, op="forget")
    ms.remove_launch_params(name)
    typer.echo(f"forget: dropped instance '{name}'"
               + (f" (pin {pin})" if pin else "") + (" and its launch parameters" if params else ""))


dispose_app = typer.Typer(help="Dispose of recorded artifacts through the recorded path (stage 8.4).")
app.add_typer(dispose_app, name="dispose")


@dispose_app.command(name="image")
def dispose_image_command(
    typer_cntx: typer.Context,
    build_ids: Annotated[list[str] | None, typer.Argument(
        help="Lineage build id(s) to dispose of (the runtime's own image identifier)")] = None,
    runtime: Annotated[str | None, typer.Option("--runtime",
        help="Restrict to builds baked on this runtime; with --all, every one of them")] = None,
    all_: Annotated[bool, typer.Option("--all", help="Every recorded build of --runtime")] = False,
    retention: Annotated[bool, typer.Option("--retention",
        help="Apply the declared retention (image retention.keep / runtime retention_keep; an "
             "ephemeral runtime keeps nothing): dispose of the builds it no longer keeps")] = False,
    commit: Annotated[bool, typer.Option("--commit/--no-commit",
        help="Commit the meta-state change (lineage, pins) in the configuration repository")] = False,
) -> None:
    """Delete RECORDED images from their runtime and drop their lineage
    record and any image pin at them, in one operation. Refuses unrecorded
    builds and builds an instance is pinned to or launched from. Under the
    global --dry-run (default) nothing is deleted: the plan is reported."""
    ctx = _loaded(typer_cntx)
    try:
        results = dispose_images(ctx, build_ids, runtime, all_, retention=retention)
    except (ValueError, NotImplementedError, RuntimeError) as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from None
    typer.echo(json.dumps([r.as_dict() for r in results], indent=2, sort_keys=True))
    if not results:
        typer.secho("dispose: nothing recorded to dispose of", fg=typer.colors.YELLOW)
        return
    if ctx.dry_run:
        typer.secho(f"dispose (dry run): {len(results)} image(s) would be deleted; pass --no-dry-run",
                    fg=typer.colors.YELLOW)
        return
    if commit:
        sha = commit_meta_state(ctx.working_path, ctx.generation_path, ctx.run_id, ["dispose"], ctx.dry_run)
        if sha:
            typer.secho(f"meta-state committed: {sha}", fg=typer.colors.GREEN)
    typer.secho(f"disposed {len(results)} image(s): {', '.join(r.build_id for r in results)}",
                fg=typer.colors.GREEN)


state_app = typer.Typer(help="Systemic state: reality vs. meta-state (read-only).")
app.add_typer(state_app, name="state")


@state_app.command(name="query")
def state_query_command(
    typer_cntx: typer.Context,
    strict: Annotated[bool, typer.Option("--strict",
        help="Exit 1 on any reality drift (missing/foreign/changed); `stale` -- a pin "
             "behind its series head -- is reported but is a policy state, not drift")] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print the report as JSON")] = False,
) -> None:
    """Ask every plugin for its provider's view of what the system manages
    (images by lineage tags, storages by name, groups by gid) and diff it
    against meta-state. Writes generated/state-report.json; runs consult it
    and refuse to proceed on hard drift. Touches nothing."""
    ctx = _loaded(typer_cntx)
    report = query_state(ctx)
    path = write_state_report(ctx, report)
    if as_json:
        typer.echo(json.dumps(report.as_dict(), indent=2, sort_keys=True))
    else:
        typer.echo(report.render())
    typer.secho(f"state report written to {path}", err=True)
    # the sessions are read over the loaded
    # configuration (nothing reads them before the load any more) and
    # printed here; the strict verdict uses the same reading
    lines, blocking = session_lines(ctx)
    for line in lines:
        typer.secho(line, fg=typer.colors.YELLOW if line in blocking else None, err=True)
    if report.hard or (strict and any(d.drift != DRIFT_STALE for d in report.drift)):
        raise typer.Exit(code=1)
    if strict and blocking:
        typer.secho("preflight: a session expires before the expected run length (see above); "
                    "renew it (the session line names the command) or lower config.preflight.expected_run_minutes",
                    fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)


@state_app.command(name="import")
def state_import_command(
    typer_cntx: typer.Context,
    images: Annotated[bool, typer.Option("--images/--no-images", help="Adopt foreign tagged images into lineage")] = True,
    storages: Annotated[bool, typer.Option("--storages/--no-storages", help="Adopt foreign storages into storage-state")] = True,
) -> None:
    """Adopt *foreign* artifacts (tagged as ours, unrecorded) into meta-state
    -- the migration path. Writes meta-state only; never the cloud, the
    identity provider or tofu state (importing into tofu state stays a
    deliberate human step)."""
    ctx = _loaded(typer_cntx)
    report = query_state(ctx)
    done = import_foreign(ctx, report, images=images, storages=storages)
    for line in done:
        typer.secho(f"imported: {line}", fg=typer.colors.GREEN)
    if not done:
        typer.echo("nothing foreign to import")
    write_state_report(ctx, query_state(ctx))


@app.command(name="identity-attributes")
def identity_attributes_command(
    typer_cntx: typer.Context,
    probe: Annotated[bool, typer.Option("--probe", help="Read the provider's current attributes (read-only)")] = False,
    dry_run_apply: Annotated[bool, typer.Option("--dry-run-apply", help="Print what an apply would change")] = False,
    apply_for_real: Annotated[bool, typer.Option("--apply", help="Write attributes (DISABLED: DESIGN Q7)")] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print the (probed) plan as JSON")] = False,
) -> None:
    """Identity attributes (EXPLORE): show the plan written by the identity
    lifecycle, probe the provider read-only, and preview an apply. Writing is
    switched off until the stakeholder confirms DESIGN Q7."""
    ctx = _loaded(typer_cntx)
    plan = read_attributes_plan(ctx) or attributes_plan(ctx)
    if probe or dry_run_apply or apply_for_real:
        plan = probe_fn(ctx, plan)
    if as_json:
        typer.echo(json.dumps(plan, indent=2, sort_keys=True, default=str))
    else:
        desired = plan.get("desired", {})
        for kind in ("groups", "users"):
            for name, attrs in sorted(desired.get(kind, {}).items()):
                typer.echo(f"{kind[:-1]} {name}: " + ", ".join(f"{k}={v}" for k, v in sorted(attrs.items())))
        for u in plan.get("unavailable", []):
            typer.secho(f"unavailable: {u}", err=True)
        if plan.get("conflicts"):
            typer.secho(f"provider conflicts: {plan['conflicts']}", fg=typer.colors.RED, err=True)
    if dry_run_apply or apply_for_real:
        try:
            lines = apply(ctx, plan, dry_run=not apply_for_real)
        except AttributeApplyDisabled as e:
            typer.secho(str(e), fg=typer.colors.RED, err=True)
            raise typer.Exit(code=4) from None
        except ValueError as e:
            typer.secho(str(e), fg=typer.colors.RED, err=True)
            raise typer.Exit(code=3) from None
        for line in lines:
            typer.echo(f"would set: {line}")
        if not lines:
            typer.secho("attributes already match", fg=typer.colors.GREEN)


# `test` and `cleanup` are retired command names: what each would do is done
# by other commands, under other names. Each names its replacements and exits
# 2, never a warning that succeeds, which an old script would read as success.
# (`verify` is the command GROUP above.)
_RETIRED = {
    "test": "There is no single 'test' phase: `test-mods` runs the modification tests in a "
            "container, `verify instance` runs an image's post-bake tests on a launched "
            "instance, and `just test` runs the suite.",
    "cleanup": "Disposal goes through the recorded path: the retention lifecycle (`run retention`) "
               "applies the declared policy, and `dispose image` removes a specific build.",
}


def _retired(name: str) -> None:
    typer.secho(f"{name}: retired. {_RETIRED[name]}", fg=typer.colors.RED, err=True)
    raise typer.Exit(code=2)


@app.command(name="test")
def test_command(ctx: typer.Context) -> None:
    """Retired: names its replacements and exits 2."""
    _retired("test")


@app.command(name="cleanup")
def cleanup_command(ctx: typer.Context) -> None:
    """Retired: names its replacements and exits 2."""
    _retired("cleanup")


def _version_callback(value: bool) -> None:
    """``--version``: the installed release, then exit.

    Eager, so it answers before the callback below runs and nothing loads: a
    starter's ``just init`` asks it for the line ``init: cs-image-system
    <version> ready against <root>``, and until 0.1.3 the option did not exist
    and the line gave the bare name.
    """
    if not value:
        return
    from importlib.metadata import PackageNotFoundError, version
    try:
        found = version("cs-image-system")
    except PackageNotFoundError:                      # the source tree, not installed as a distribution
        found = "unknown"
    typer.echo(f"cs-image-system {found}")
    raise typer.Exit()


# ------------------------------------------------ what the plugins add

# shared by every run in the process: filled at import from the installed plugins' command mounts
_DEFERRED_LOAD_COMMANDS: set[str] = set()


def deferred_load_commands() -> set[str]:
    """The names of the mounted sub-apps whose commands load the configuration
    themselves (``CommandMount.deferred_load``)."""
    return set(_DEFERRED_LOAD_COMMANDS)


def _mounted_thing(mount: CommandMount) -> object:
    """What a mount puts under its name: the sub-app, or the callback."""
    return mount.app if mount.is_app else _callback_of(mount)


def plugin_commands() -> list[tuple[str, list[CommandMount]]]:
    """What each installed plugin mounts, by the plugin (``name
    (distribution)``), in entry-point name order: the contract's
    ``cs_image_system.commands`` group, where an entry point is a callable
    returning the list of mounts.

    A plugin whose commands cannot be used is skipped, never a reason for
    the command line to stop: this runs when the command line is imported,
    so a failure here would take ``--help`` and every command with it. One
    ERROR line names the plugin and the cause when its entry point does not
    load, raises, or returns something that is no ``CommandMount``; and when
    two plugins mount DIFFERENT things under one name and path both are
    skipped and one line names both (the same callback or sub-app from
    several plugins is one command, and allowed)."""
    found: list[tuple[str, list[CommandMount]]] = []
    for ep in sorted(entry_points(group=COMMANDS_ENTRY_POINT_GROUP),
                     key=lambda e: (e.name, str(getattr(getattr(e, "dist", None), "name", "") or ""))):
        dist_name = str(getattr(getattr(ep, "dist", None), "name", "") or "")
        owner = f"{ep.name} ({dist_name})" if dist_name else ep.name
        try:
            mounts = list(ep.load()())
        except Exception as e:
            log.error(f"Plugin {owner} is skipped: failed to import: its commands: {type(e).__name__}: {e}")
            continue
        strangers = [m for m in mounts if not isinstance(m, CommandMount)]
        if strangers:
            log.error(f"Plugin {owner} is skipped: refused: its commands entry point returned {strangers[0]!r}, "
                      "not a CommandMount")
            continue
        # a kit command this command line does not have (the plugin was built against a later contract that names
        # more): nothing to mount, and the plugin is skipped whole
        unknown = [m.kit_command for m in mounts if m.kit_command is not None and m.kit_command not in KIT_COMMAND_CALLBACKS]
        if unknown:
            log.error(f"Plugin {owner} is skipped: refused: it mounts the kit command {unknown[0]!r}, which this "
                      f"command line does not have (it has: {', '.join(sorted(KIT_COMMAND_CALLBACKS))})")
            continue
        found.append((owner, mounts))
    claims: dict[str, list[tuple[int, object]]] = {}
    for index, (_owner, mounts) in enumerate(found):
        for mount in mounts:
            claims.setdefault("/".join((*mount.path, mount.name)), []).append((index, _mounted_thing(mount)))
    skipped: set[int] = set()
    for where, claimed in sorted(claims.items()):
        if len({id(thing) for _index, thing in claimed}) > 1:
            owners = sorted({index for index, _thing in claimed})
            log.error(f"Plugins {' and '.join(found[i][0] for i in owners)} are both skipped: both register "
                      f"command {where!r}")
            skipped.update(owners)
    return [entry for index, entry in enumerate(found) if index not in skipped]


def plugin_command_mounts() -> list[CommandMount]:
    """Every mount the usable installed plugins register
    (:func:`plugin_commands`), in entry-point name order."""
    return [mount for _owner, mounts in plugin_commands() for mount in mounts]


#: The core's commands a plugin mounts by name (``CommandMount.kit_command``).
KIT_COMMAND_CALLBACKS = {VERIFY_LOGIN: verify_login_command}


def _callback_of(mount: CommandMount):
    """The function a command mount mounts: its own callback, or the core's
    command its ``kit_command`` names (a plugin names the core's
    login proof and imports nothing of the core to mount it)."""
    if mount.kit_command is not None:
        return KIT_COMMAND_CALLBACKS[mount.kit_command]
    return mount.callback


def _sub_app(root: typer.Typer, path: tuple[str, ...],
             pending: Mapping[str, typer.Typer] | None = None) -> typer.Typer:
    """The sub-app ``path`` names, outermost first; the root for ``()``.
    ``pending`` are sub-apps about to be mounted on the root, by name: a
    path may start with one of them."""
    current = root
    for depth, name in enumerate(path):
        found = next((g.typer_instance for g in current.registered_groups if g.name == name and g.typer_instance),
                     None)
        if found is None and depth == 0 and pending is not None:
            found = pending.get(name)
        if found is None:
            raise ValueError(f"no sub-app {name!r} under {'/'.join(path[:path.index(name)]) or 'the root'}")
        current = found
    return current


def _mount_refusal(root: typer.Typer, mounts: list[CommandMount]) -> str | None:
    """Why one plugin's mounts cannot all go on ``root``, read without
    mounting anything and in the order they will be mounted: a path that
    names no sub-app (one this plugin has mounted EARLIER in its list
    counts, one it mounts later does not), or a name a built-in command, an
    earlier plugin or an earlier mount of this one took for something else.
    None when they all can."""
    pending: dict[str, typer.Typer] = {}
    taken_here: dict[tuple[tuple[str, ...], str], object] = {}
    for mount in mounts:
        where = "/".join((*mount.path, mount.name))
        try:
            parent = _sub_app(root, mount.path, pending)
        except ValueError as e:
            return f"command {where!r}: {e}"
        groups = {g.name: g.typer_instance for g in parent.registered_groups}
        commands = {c.name: c.callback for c in parent.registered_commands}
        thing = _mounted_thing(mount)
        mine = taken_here.get((mount.path, mount.name))
        same = (groups.get(mount.name) is thing if mount.is_app else commands.get(mount.name) is thing) or mine is thing
        if (mount.name in groups or mount.name in commands or mine is not None) and not same:
            return f"command {where!r} is already mounted, by the system itself or an earlier plugin"
        taken_here[(mount.path, mount.name)] = thing
        if mount.is_app and mount.app is not None:
            pending.setdefault(mount.name, mount.app)
    return None


def mount_plugin_commands(root: typer.Typer, mounts: list[CommandMount] | None = None) -> list[str]:
    """Mount each record on ``root``: a sub-app under the root by its name, a
    command under the sub-app its path names. Returns what was mounted, as
    ``name`` or ``path/name``, each once. The shared-command rule: the SAME
    callback (by identity) or the same sub-app object mounted again under
    the same name and path is one command, recorded once -- several plugins
    may each mount the core's ``verify login`` -- while a DIFFERENT callback
    or sub-app under a name a built-in or an earlier mount took is never a
    silent replacement.

    Without ``mounts`` the installed plugins' are mounted
    (:func:`plugin_commands`), plugin by plugin, and a plugin whose mounts
    cannot all be mounted is skipped whole with one ERROR line that names
    it: the command line still starts. With ``mounts`` (a caller's own
    list) the first one that cannot be mounted is refused with a
    ``ValueError``."""
    if mounts is not None:
        return _mount_all(root, mounts)
    mounted: list[str] = []
    for owner, theirs in plugin_commands():
        refusal = _mount_refusal(root, theirs)
        if refusal is not None:
            log.error(f"Plugin {owner} is skipped: refused: {refusal}")
            continue
        try:
            mounted += _mount_all(root, theirs)
        except Exception as e:
            # the judgement above reads the mounts as they will be mounted, so this is not expected; were it
            # ever wrong, a plugin's commands must still not stop the command line from starting
            log.error(f"Plugin {owner} is skipped: refused: its commands could not be mounted: "
                      f"{type(e).__name__}: {e}")
    return mounted


def _mount_all(root: typer.Typer, mounts: list[CommandMount]) -> list[str]:
    mounted: list[str] = []
    for mount in mounts:
        parent = _sub_app(root, mount.path)
        where = "/".join((*mount.path, mount.name))
        if mount.is_app:
            earlier = next((g for g in parent.registered_groups if g.name == mount.name), None)
            if earlier is not None and earlier.typer_instance is mount.app:
                continue                                   # the same sub-app again: one mount
        else:
            earlier = next((c for c in parent.registered_commands if c.name == mount.name), None)
            if earlier is not None and earlier.callback is _callback_of(mount):
                continue                                   # the same callback again: one mount
        taken = {g.name for g in parent.registered_groups} | {c.name for c in parent.registered_commands}
        if mount.name in taken:
            raise ValueError(f"command {where!r} is already mounted; a plugin may not replace a built-in command "
                             "or another plugin's (the same callback or sub-app object may be mounted again)")
        if mount.is_app:
            root.add_typer(mount.app, name=mount.name)
            if mount.deferred_load:
                _DEFERRED_LOAD_COMMANDS.add(mount.name)
        else:
            callback = _callback_of(mount)
            if callback is not None:
                parent.command(name=mount.name)(callback)
        mounted.append(where)
    return mounted


mount_plugin_commands(app)


@app.callback(invoke_without_command=False)
def main(
    typer_cntx: typer.Context,
    root_dir: Annotated[Path | None, typer.Option("--root-dir", help="Location of root ")] = None,
    show_version: Annotated[bool, typer.Option(
        "--version", callback=_version_callback, is_eager=True,
        help="Print the installed release (the cs-image-system distribution's version) and exit; "
             "nothing loads.")] = False,
    verbose: Annotated[bool, typer.Option(help="Enable verbose output.")] = False,
    locked: Annotated[bool, typer.Option("--locked",
        help="Hold the tofu lock for the whole command: one tofu process at a time on a machine "
             "(the lock is a directory under TF_PLUGIN_CACHE_DIR, which must be set). A second holder "
             "is refused with exit 75 and the holder's pid. Every recipe that may execute the roots "
             "passes it; a dry run never needs it.")] = False,
    base_only: bool = typer.Option(
        False, "--base-only", help="Run only the base-image lifecycle (what `build-all`/`generate` select "
                                   "with this flag; the same as `run base-image`)"
    ),
    dry_run: bool = typer.Option(
        True, "--dry-run/--no-dry-run",
        help="Enumerate the deferred finalization commands (packer builds, "
             "tofu plan/apply) without executing them. On by default; pass "
             "--no-dry-run to actually execute finalization.",
    ),
    overlay: Annotated[list[Path] | None, typer.Option(
        "--overlay",
        help="Transient declaration file merged over the configuration tree for "
             "THIS invocation only (repeatable): 'config:' keys override, named "
             "'instances:'/'storages:' entries update or add. The tree on disk is "
             "never changed (stage 8: a change cycle's instance and teardown).",
    )] = None,
    undeclare: Annotated[list[str] | None, typer.Option(
        "--undeclare", metavar="KIND:NAME",
        help="Treat a declared tree entry as absent for THIS invocation only "
             "(repeatable), e.g. 'instance:scratch-test': the instance decommissions "
             "through the gate exactly as if its entry had left the YAML (stage 28; "
             "the overlay 'undeclare' form as a flag).",
    )] = None,
):
    """
    Global parameters for the CLI.

    Parameters:
    ctx: typer.Context
        The Typer context object.
    root_dir: str
        Root directory for operations. Default is "."
        The working directory is changed to this value prior to execution
    verbose: bool
        Enable verbose output. Default is False.
    """
    if typer_cntx.obj and typer_cntx.obj.get("in_process"):
        # a deferred step of a run, invoked IN this process by `run_in_process`
        # over the context the run already loaded: the context object came
        # pre-populated (ctx, invoked_cwd, config_root), the --root-dir /
        # --no-dry-run / --overlay head every such step's line carries only
        # describes that context and was parsed and ignored above, logging
        # is the running process's (its --verbose stays), the lock is the
        # run's, and the runner restores the directory. Nothing re-loads.
        return
    # a nested run (`run_nested`) is a whole invocation of its own in a
    # process that is already inside a run: everything below happens for it
    # as for any invocation (its own load from its own --root-dir /
    # --no-dry-run / --overlay, into a context object of its own), except
    # what belongs to the running process: the logging stays as that process
    # configured it (its --verbose with it), and that process's command line
    # says nothing of this invocation
    nested = bool(typer_cntx.obj and typer_cntx.obj.get(NESTED_RUN))
    if not nested:
        setup_rich_logging(verbose)
    if locked:
        # what scripts/with-tofu-lock used to do, held until the
        # context closes, however the command ends
        try:
            release_lock = tofu_lock.acquire()
        except tofu_lock.NoCacheDir as e:
            typer.secho(f"--locked: {e}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=2) from None
        except tofu_lock.LockHeld as e:
            typer.secho(f"--locked: {e}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=tofu_lock.EX_TEMPFAIL) from None
        typer_cntx.call_on_close(release_lock)
    # the pair to the configuration loader's deliberate chdir into the root:
    # the command runs after this callback returns, so the restore cannot be
    # a scoped block here; it rides the context's close instead
    saved_dir = os.getcwd()

    def restore_dir():
        os.chdir(saved_dir)

    typer_cntx.call_on_close(restore_dir)
    typer_cntx.ensure_object(dict)
    # loading the configuration below changes directory to its root, so a
    # command that runs FROM a root (the runner's state-migration steps, in
    # the private mirror) must be told where it was invoked -- found live
    # when a state backup pulled from the configuration root instead of the
    # mirror and kept nothing
    typer_cntx.obj["invoked_cwd"] = Path(saved_dir)
    if not nested and any(arg in ("--help", "-h") for arg in sys.argv[1:]):
        return                      # a help request loads nothing: the command's own text answers it
    if typer_cntx.invoked_subcommand in ("test", "cleanup"):
        return                      # retired names: refuse without loading anything
    if typer_cntx.invoked_subcommand == "bootstrap":
        # the interview reads the checkout and the raw cfg/*.yml;
        # the sessions and federation it makes may not exist yet, so nothing loads
        typer_cntx.obj["config_root"] = Path(root_dir or os.getcwd())
        return
    if typer_cntx.invoked_subcommand in ("gate-plan", "apply-check", "identity", "init-config", "modules"):
        # Utility commands invoked from runner scripts / terraform: no
        # configuration tree is loaded (plugins are loaded on demand;
        # apply-check reads only cfg/_config.yml itself). init-config writes
        # a tree; there is nothing to load yet. modules reads the installed
        # plugins' entry points alone.
        return
    if typer_cntx.invoked_subcommand in ("encrypt", "decrypt", "reencrypt", "public-safe", "materialize", "mask",
                                         "config-drift"):
        # value tools -- encrypt reads only cfg/_config.yml's recipients as
        # text, so no identity and no load is needed. materialize runs from
        # a generated root, inside a run script, where there is no tree to
        # load and no session. config-drift runs the dry run in a process of
        # its own over a private copy; this process loads nothing.
        typer_cntx.obj["config_root"] = Path(root_dir or os.getcwd())
        return
    if typer_cntx.invoked_subcommand in deferred_load_commands():
        # a plugin's sub-app mounted with `deferred_load`: its commands decide
        # whether the configuration loads (an identity plugin's `workload
        # token` takes its names from the environment -- the probe workflow
        # runs on a checkout with no configuration -- and loads only when one
        # is missing; its `workload describe` loads at once). The sub-app's
        # commands call the load themselves because click hands the callback
        # no sub-subcommand name.
        def deferred_load() -> "RunContext":
            discover_plugins()
            loaded = read_config_and_transform(typer_cntx, root_dir or Path(os.getcwd()), verbose, dry_run=dry_run,
                                               overlays=[p.resolve() for p in (overlay or [])],
                                               undeclare=list(undeclare or []))
            # the sub-command's own context object predates the load (the
            # load replaces the root's), so the context is also RETURNED
            typer_cntx.obj["ctx"] = loaded
            return loaded
        typer_cntx.obj["deferred_load"] = deferred_load
        return
    # the installed plugins are discovered (and held to the contract) before
    # the load, so a plugin that is refused says so outside the load's own
    # failure handling; the load replays them into the run's registry
    discover_plugins()
    if not root_dir:
        root_dir = Path(os.getcwd())
    # no session is read before the load any more -- the load
    # reaches no cloud (the runtimes' networking is adopted from
    # meta-state/runtime-facts.yaml), so a run prints its sessions itself,
    # after the load (`session_lines`), and `preflight` reads the loaded tree
    try:
        # the whole configuration is read every time; --base-only only selects
        # the base-image lifecycle and never changes what is read
        loaded = read_config_and_transform(typer_cntx,
                                           root_dir,
                                           verbose,
                                           dry_run=dry_run,
                                           overlays=[p.resolve() for p in (overlay or [])],
                                           undeclare=list(undeclare or []))
        # the context is PASSED -- every command reads it here
        typer_cntx.obj["ctx"] = loaded
        typer_cntx.obj["base_only"] = base_only
        # the load above REPLACES the context object; the invocation directory
        # is set again so a runner step still knows where it was started
        typer_cntx.obj["invoked_cwd"] = Path(saved_dir)
    except Exception as e:
        # a known load-time failure is one line and an exit code, not a
        # traceback; an unknown one keeps its traceback, and --verbose keeps
        # every traceback
        # the plugins asked are those of the types this configuration declares, once the load read them
        failure = classify_load_failure(e, declared_types=(typer_cntx.obj or {}).get(DECLARED_TYPES))
        if failure is None:
            typer.echo(f"Error reading config file : {e}", err=True)
            raise e
        for line in failure.lines:
            typer.secho(line, fg=typer.colors.RED, err=True)
        if verbose:
            raise e
        raise typer.Exit(code=failure.code) from None


# ------------------------------------------------ the deferred steps, in this process

def run_in_process(ctx: "RunContext", args: list[str], working_directory: Path | None) -> int | None:
    """Run one deferred ``cs-image-system`` step of a run IN THIS PROCESS,
    over the context the run loaded: the base's executor (the finalizer)
    calls this through the seam in :mod:`cs_image_system.engine.in_process`
    instead of spawning the interpreter again, which would boot Python,
    load the plugins and read the whole configuration once more per step.

    ``args`` is the step's argument list as its script line carries it
    (``--root-dir R --no-dry-run [--overlay P ...] <command> ...``): the
    Typer app parses the head and the callback returns at once on the
    ``in_process`` flag, so the loaded context is what the command reads
    through ``_loaded``. The command runs from ``working_directory``
    (relative to the current directory, the generation directory, when it
    is not absolute) and the directory is restored afterwards. The answer is
    the step's exit code: ``None`` from the command is success, a
    ``typer.Exit`` is its code, a usage error its code (2) with the message
    logged, an abort 1; any other exception propagates to the executor,
    which fails the phase as it would for a spawned step.

    No step is declined (the seam's ``None``), so no deferred system step
    is spawned. The one step that cannot read this run's context is a
    nested ``run``: the transient-storage teardown is ``run storage --only
    none ...`` under a DIFFERENT overlay set (the storage-declaring overlays
    left out so the storages undeclare and destroy through the gate), and a
    different overlay set is a different configuration. It runs in this
    process all the same, over a context of its own (:func:`run_nested`);
    ``ctx`` is not handed to it.
    """
    args = [str(a) for a in args]
    here = Path(os.getcwd()).absolute()
    wd = here if working_directory is None else (here / working_directory).absolute()
    if names_subcommand(args, "run"):
        return run_nested(args, wd)
    obj = {"ctx": ctx, "invoked_cwd": wd, "config_root": Path(ctx.working_path), "base_only": False,
           "in_process": True,
           # a deferred-load sub-app's command asks this for the context: already loaded
           "deferred_load": lambda: ctx}
    command = typer.main.get_command(app)
    with in_directory(wd):
        return _exit_code_of(args, lambda: command.main(args=args, prog_name=SYSTEM_CLI, standalone_mode=False,
                                                        obj=obj))


def _exit_code_of(args: list[str], invoke: Callable[[], Any]) -> int:
    """The exit code of one in-process invocation of the CLI with ``args``:
    ``None`` from ``invoke`` is success and an integer is itself, an abort
    is 1, a ``SystemExit`` its code, a usage error its code (2) with the
    message logged; any other exception propagates."""
    try:
        rv = invoke()
    except typer.Abort:
        log.error(f"{SYSTEM_CLI} {' '.join(args)}: aborted")
        return 1
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except Exception as e:
        # a usage error (typer vendors its click, so the class is matched by shape)
        exit_code = getattr(e, "exit_code", None)
        format_message = getattr(e, "format_message", None)
        if isinstance(exit_code, int) and callable(format_message):
            log.error(f"{SYSTEM_CLI} {' '.join(args)}: {format_message()}")
            return exit_code
        raise
    return 0 if rv is None else int(rv)


def run_nested(args: list[str], wd: Path) -> int:
    """Run a whole ``run`` of its own IN THIS PROCESS, from the directory
    ``wd``, and answer with its exit code: what a child process started with
    ``args`` in ``wd`` would have done and returned.

    ``args`` is the nested run's own command line (``--root-dir R
    --no-dry-run [--overlay P ...] run <lifecycles> ...``) and nothing else
    reaches it: the app parses it as it parses any invocation, the callback
    loads the configuration under THOSE overlays into a context object of
    its own, and ``run`` drives the lifecycles over that context. The load
    makes its own registry, image-source catalog, template resolver,
    finalizer and meta-state handle and takes its own start time, so the
    nested run has its own run id, journals its own run record, writes its
    own summary and releases only its own alias draws, as the child did;
    its deferred system steps reach :func:`run_in_process` with the nested
    context.

    The run this process is already inside is left as it was, however the
    nested one ends:

    * the working directory: the nested load changes to its root, and the
      directory the caller had is restored on the way out;
    * the logging: the callback configures none for a nested run, so the
      nested run's lines go where the running process's go, at its level;
    * standard output: a run prints its summary there, and the running
      process's standard output carries one summary, its own; what the
      nested run prints goes to standard error, where a child's captured
      output went through the log;
    * the typer context: the nested invocation's is its own and is closed
      here, so the command that is running keeps its own;
    * everything the process keeps for all runs (the hook lists, the item
      kinds, the registered lifecycles, the runner in the seam) is filled
      once per process and a second load adds nothing to it.

    A failed nested run answers nonzero (1; 2 for a usage error or a
    refusal that says so), a load failure with its own exit code. An
    exception the run itself does not turn into a failed summary (an
    unclassified load failure) propagates to the executor, which fails the
    phase as a nonzero child would have. An interrupt propagates as
    ``KeyboardInterrupt`` once the nested run has journalled itself
    interrupted, so the running run journals its own interruption too, as
    it did when a child and its parent were both interrupted.
    """
    command = typer.main.get_command(app)

    def invoke() -> Any:
        try:
            with command.make_context(SYSTEM_CLI, list(args), obj={NESTED_RUN: True}) as nested:
                return command.invoke(nested)
        except typer.Exit as e:
            return e.exit_code

    with in_directory(wd), contextlib.redirect_stdout(sys.stderr):
        return _exit_code_of(args, invoke)


register_system_cli_runner(run_in_process)


if __name__ == "__main__":
    app()
