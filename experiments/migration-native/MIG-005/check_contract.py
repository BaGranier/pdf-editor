"""Contract checks for the migration bench. No product runtime or transport."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable
from dataclasses import dataclass

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from generate import schemas

MAX_INTEGER = (1 << 53) - 1
TERMINAL = frozenset({"result", "failed", "cancelled"})
READ_OPERATIONS = frozenset({"A04", "A06", "A07", "A08", "A09", "A13"})
OUTPUT_MIME = {
    "docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "txt": {"text/plain"},
    "html": {"text/html"},
    "png": {"image/png", "application/zip"},
    "jpeg": {"image/jpeg", "application/zip"},
}
LEGACY, NATIVE = schemas()
REGISTRY = Registry().with_resources(
    (schema["$id"], Resource.from_contents(schema)) for schema in (LEGACY, NATIVE)
)


class ContractError(ValueError):
    """Filtered contract diagnostic containing a machine-readable reason."""


def require(condition: bool, code: str) -> None:
    if not condition:
        raise ContractError(code)


def validate(
    node: dict, definition: str | None = None, *, legacy: bool = False
) -> None:
    source = LEGACY if legacy else NATIVE
    schema = (
        source
        if definition is None
        else {"$ref": f'{source["$id"]}#/$defs/{definition}'}
    )
    validator = Draft202012Validator(schema, registry=REGISTRY)
    require(validator.is_valid(node), "SchemaMismatch")


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        require(key not in result, "DuplicateKey")
        result[key] = value
    return result


def _integer(raw: str) -> int:
    result = int(raw)
    require(abs(result) <= MAX_INTEGER, "UnsafeInteger")
    return result


def _number(raw: str) -> float:
    result = float(raw)
    require(math.isfinite(result), "NonFinite")
    # JSON number tokens with integral value must share JS integer exactness.
    require(not result.is_integer() or abs(result) <= MAX_INTEGER, "UnsafeInteger")
    return result


def read_message(raw: bytes, announced_bytes: int) -> dict:
    require(len(raw) == announced_bytes, "IncompleteFrame")
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_constant=_number,
            parse_float=_number,
            parse_int=_integer,
        )
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ContractError("InvalidJson") from None
    validate(value)
    return value


@dataclass(frozen=True)
class Session:
    window_id: str
    generation: int
    ipc_minor: int
    profile: str
    engine_build: str
    grants: dict[str, str]
    sources: dict[str, dict]
    capabilities: frozenset[str]
    plan_revision: int


def verify_segments(frame: dict, contents: Iterable[bytes], byte_limit: int) -> None:
    declared = frame["declaredBytes"]
    segments = frame["segments"]
    require(declared <= min(byte_limit, MAX_INTEGER), "ResourceLimit")
    require(
        len({segment["segmentId"] for segment in segments}) == len(segments),
        "DuplicateSegment",
    )
    require(sum(s["length"] for s in segments) == declared, "SegmentLength")
    iterator = iter(contents)
    for segment in segments:
        data = next(iterator, None)
        require(data is not None, "IncompleteFrame")
        require(len(data) == segment["length"], "SegmentLength")
        require(hashlib.sha256(data).hexdigest() == segment["sha256"], "SegmentDigest")
    require(next(iterator, None) is None, "UnexpectedSegment")


def verify_request(request: dict, session: Session) -> None:
    validate(request, "Request")
    require(request["ipc"]["minor"] == session.ipc_minor, "VersionMismatch")
    require(request["generation"] == session.generation, "StaleGeneration")
    require(request["windowId"] == session.window_id, "WrongWindow")
    require(
        (request["profile"], request["engineBuild"])
        == (session.profile, session.engine_build),
        "ProfileChanged",
    )
    grant = request["authorization"]
    require(
        (grant["windowId"], grant["generation"])
        == (session.window_id, session.generation),
        "WrongWindow",
    )
    require(session.grants.get(grant["grantId"]) == grant["scope"], "PermissionDenied")

    operation = request["work"]["operation"]
    inputs = request["work"]["input"]
    if operation not in READ_OPERATIONS:
        require(grant["scope"] in {"produce", "publish"}, "PermissionDenied")
    required = {NATIVE["x-operations"][operation]["requiredCapability"]}
    seen = set()
    for source in request["sources"]:
        source_id = source["identity"]["sourceId"]
        require(source_id not in seen, "DuplicateSource")
        seen.add(source_id)
        require(session.sources.get(source_id) == source, "StaleOrUnknownSource")
        required.update(source["requiredCapabilities"])
    if "sourceId" in inputs:
        require(inputs["sourceId"] in seen, "UnboundSource")

    if operation == "A10":
        plan = inputs["plan"]
        require(
            inputs["planVersion"] == plan.get("schemaVersion", 1), "PlanVersionMismatch"
        )
        require(inputs["planRevision"] == session.plan_revision, "StalePlan")
        occurrences = inputs["occurrences"]
        require(len(plan["pages"]) == len(occurrences), "OccurrenceCount")
        require(
            len({page["occurrenceId"] for page in occurrences}) == len(occurrences),
            "DuplicateOccurrence",
        )
        for raw, parsed in zip(plan["pages"], occurrences, strict=True):
            raw_source = raw.get("sourceDocumentId") or (
                next(iter(seen)) if len(seen) == 1 else None
            )
            require(
                parsed["sourceId"] == raw_source and raw_source in seen, "UnboundSource"
            )
            require(parsed["sourcePageIndex"] == raw["sourcePageIndex"], "PageMismatch")
            raw_rotation = raw.get("rotation", 0)
            require(
                raw_rotation % 90 == 0
                and parsed["rotationDelta"] == raw_rotation % 360,
                "RotationMismatch",
            )
            required.update(parsed["requiredCapabilities"])
        if plan.get("redactions"):
            required.add("irreversible-copy")
        if plan.get("saveToOutputDir"):
            required.add("secondary-publication")
            require(grant["scope"] == "publish", "PermissionDenied")
        descriptor_ids = [item["id"] for item in plan.get("signatureImages", [])]
        require(len(set(descriptor_ids)) == len(descriptor_ids), "DuplicateImage")
        assets = inputs.get("imageAssets", [])
        asset_ids = [asset["imageId"] for asset in assets]
        if assets or session.profile == "native":
            require(
                len(set(asset_ids)) == len(asset_ids)
                and set(asset_ids) == set(descriptor_ids),
                "ImageBinding",
            )
        if session.profile == "native":
            # Credentials cross the trusted channel solely as ephemeral segments.
            options = plan.get("exportOptions") or {}
            require(
                not (options.get("ownerPassword") or options.get("openPassword")),
                "SecretInHeader",
            )
    require(required <= session.capabilities, "MissingCapability")
    segments = {
        segment["segmentId"]: segment for segment in request["frame"]["segments"]
    }
    if operation == "A03":
        references = [image["binary"] for image in inputs["images"]]
    else:
        references = [
            inputs[field]
            for field in (
                "secretSegment",
                "openPasswordSegment",
                "ownerPasswordSegment",
            )
            if field in inputs
        ]
        references.extend(
            asset["binary"]
            for group in ("imageAssets", "fontAssets")
            for asset in inputs.get(group, [])
        )
    for binary in references:
        require(segments.get(binary["segmentId"]) == binary, "UnknownSegment")


def verify_publications(publications: dict) -> None:
    validate(publications, "Publications")
    effects = publications.values()
    intents = [effect["intent"] for effect in effects if "intent" in effect]
    require(
        len({intent["commitId"] for intent in intents}) == len(intents),
        "DuplicateCommit",
    )
    require(
        len({intent["destinationId"] for intent in intents}) == len(intents),
        "AliasedDestination",
    )
    for effect in publications.values():
        if effect["state"] == "committed":
            correct = effect["intent"]
            require(
                (effect["observedSha256"], effect["observedLength"])
                == (correct["expectedSha256"], correct["expectedLength"]),
                "PublicationDigest",
            )


def verify_secure_result(
    request: dict, result: dict, observed: dict, projected_zones: list[dict]
) -> None:
    """Compare receipt claims to the caller's independent observations."""
    require(result["artifact"] == observed, "ObservedArtifactMismatch")
    proof = result["proof"]
    validate(proof, "ComposeProof")
    if request["profile"] == "legacy":
        require(proof["kind"] == "historical", "MissingHistoricalMarkers")
        return
    require(proof["kind"] == "native", "MissingSecureReceipt")
    receipt = proof["receipt"]
    for field in ("generation", "windowId", "engineBuild", "requestId", "profile"):
        require(receipt[field] == request[field], "ReceiptBinding")
    inputs = request["work"]["input"]
    require(receipt["planRevision"] == inputs["planRevision"], "ReceiptBinding")
    require(
        receipt["sources"] == [source["identity"] for source in request["sources"]],
        "ReceiptBinding",
    )
    require(
        receipt["artifact"] == observed and receipt["zones"] == projected_zones,
        "ReceiptBinding",
    )
    expected_assets = [
        asset["binary"]
        for category in ("imageAssets", "fontAssets")
        for asset in inputs.get(category, [])
    ]
    require(receipt["assets"] == expected_assets, "ReceiptBinding")


def verify_result(request: dict, result: dict) -> None:
    require(result["operation"] == request["work"]["operation"], "WrongOperation")
    operation = result["operation"]
    output = result["output"]
    if operation in {"A02", "A03", "A05", "A11"}:
        mime = "image/png" if operation == "A05" else "application/pdf"
        require(output["bytes"]["contentType"] == mime, "WrongContentType")
    if operation == "A10":
        require(
            output["artifact"]["bytes"]["contentType"] == "application/pdf",
            "WrongContentType",
        )
        expected = "standard"
        if request["work"]["input"]["plan"].get("redactions"):
            expected = "native" if request["profile"] == "native" else "historical"
        require(output["proof"]["kind"] == expected, "MissingSecureReceipt")
    if operation == "A12":
        options = request["work"]["input"]["options"]
        require(output["format"] == options["target_format"], "WrongFormat")
        require(
            output["artifact"]["bytes"]["contentType"] in OUTPUT_MIME[output["format"]],
            "WrongContentType",
        )
        require(
            output["outputBytes"] == output["artifact"]["bytes"]["length"],
            "ArtifactLength",
        )


def verify_event_stream(request: dict, messages: Iterable[dict]) -> str:
    state = "accepted"
    last_page = pages = 0
    for sequence, message in enumerate(messages):
        validate(message, "Event")
        require(state not in TERMINAL, "AfterTerminal")
        require(message["generation"] == request["generation"], "StaleGeneration")
        require(message["requestId"] == request["requestId"], "WrongRequest")
        require(message["ipc"] == request["ipc"], "VersionMismatch")
        require(message["sequence"] == sequence, "EventSequence")
        kind = message["kind"]
        if kind == "queued":
            require(state == "accepted", "InvalidTransition")
            state = kind
        elif kind == "running":
            require(state == "queued", "InvalidTransition")
            state = kind
        elif kind in {"progress", "page"}:
            require(state == "running", "InvalidTransition")
            if kind == "page":
                require(request["work"]["operation"] == "A08", "UnexpectedPageEvent")
                page = message["data"]["page"]
                require(page > last_page, "PageSequence")
                last_page, pages = page, pages + 1
            if "completed" in message and "total" in message:
                require(message["completed"] <= message["total"], "ProgressRange")
        else:
            require(state in {"accepted", "queued", "running"}, "InvalidTransition")
            verify_publications(message["publications"])
            if kind == "result":
                require(state == "running", "InvalidTransition")
                verify_result(request, message["result"])
                if request["work"]["operation"] == "A08":
                    require(
                        message["result"]["output"]["pagesEmitted"] == pages,
                        "PageCount",
                    )
            if kind == "failed" and any(
                effect["state"] == "unknown"
                for effect in message["publications"].values()
            ):
                require(not message["error"]["retryable"], "RetryWithUnknownEffect")
            state = kind
    require(state in TERMINAL, "MissingTerminal")
    return state
