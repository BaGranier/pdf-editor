"""Contract examples and checks against the unchanged legacy consumers."""

from __future__ import annotations

import asyncio
import copy
import hashlib
import io
import json

import pytest
from app import image_documents, main, ocr, redaction_geometry
from app.conversion.models import ConversionOptions
from fastapi import HTTPException, UploadFile
from fastapi.routing import APIRoute
from jsonschema import Draft202012Validator
from pydantic import ValidationError
from pypdf import PdfReader
from starlette.datastructures import Headers

from check_contract import (
    LEGACY,
    NATIVE,
    ContractError,
    Session,
    read_message,
    validate,
    verify_event_stream,
    verify_publications,
    verify_request,
    verify_secure_result,
    verify_segments,
)
from generate import HERE, ROOT, render

EXAMPLES = json.loads((HERE / "examples.json").read_text())
CASES = EXAMPLES["operations"]
HISTORICAL = EXAMPLES["historicalExport"]
PDFS = ROOT / "apps/web/e2e/fixtures"


def patch(data: dict, **values) -> dict:
    return {**data, **values}


def request(
    operation: str, inputs: dict | None = None, profile: str = "native"
) -> dict:
    identity = copy.deepcopy(EXAMPLES["sourceIdentity"])
    example = copy.deepcopy(CASES[operation]["input"] if inputs is None else inputs)
    segments = [value["binary"] for value in example.get("imageAssets", [])]
    segments += [value["binary"] for value in example.get("images", [])]
    return {
        "kind": "request",
        "ipc": EXAMPLES["ipc"],
        "generation": 3,
        "requestId": "request-1",
        "windowId": "window-1",
        "authorization": {
            "windowId": "window-1",
            "generation": 3,
            "grantId": "grant-1",
            "scope": "produce",
        },
        "profile": profile,
        "engineBuild": "qa-build",
        "deadlineMs": 60000,
        "sources": [
            {
                "kind": "original",
                "identity": identity,
                "requiredCapabilities": ["imported-widgets"],
            }
        ]
        if operation != "A03"
        else [],
        "work": {"operation": operation, "input": example},
        "frame": {
            "sequence": 0,
            "declaredBytes": sum(s["length"] for s in segments),
            "segments": segments,
        },
    }


def session(value: dict, *, allow_widgets: bool = True, revision: int = 4) -> Session:
    verified = {s["identity"]["sourceId"]: copy.deepcopy(s) for s in value["sources"]}
    capability = NATIVE["x-operations"][value["work"]["operation"]][
        "requiredCapability"
    ]
    offered = {capability, "irreversible-copy"}
    if allow_widgets:
        offered.add("imported-widgets")
    return Session(
        "window-1",
        3,
        0,
        value["profile"],
        "qa-build",
        {"grant-1": "produce"},
        verified,
        frozenset(offered),
        revision,
    )


def event(value: dict, kind: str, sequence: int, **extra) -> dict:
    return {
        "ipc": value["ipc"],
        "requestId": value["requestId"],
        "generation": value["generation"],
        "kind": kind,
        "sequence": sequence,
        **extra,
    }


def no_publication() -> dict:
    return {"primary": {"state": "none"}, "secondary": {"state": "none"}}


def events(value: dict, output: dict | None = None) -> list:
    identifier = value["work"]["operation"]
    return [
        event(value, "queued", 0),
        event(value, "running", 1),
        event(
            value,
            "result",
            2,
            result={
                "operation": identifier,
                "output": copy.deepcopy(
                    CASES[identifier]["output"] if output is None else output
                ),
            },
            publications=no_publication(),
        ),
    ]


def test_schema_and_operation_inventory() -> None:
    for schema in LEGACY, NATIVE:
        Draft202012Validator.check_schema(schema)
    observed = {
        (method, route.path)
        for route in main.app.routes
        if isinstance(route, APIRoute)
        for method in route.methods
    }
    assert observed == {
        (o["method"], o["legacyRoute"]) for o in NATIVE["x-operations"].values()
    }
    for operation in NATIVE["x-operations"].values():
        route = next(
            route
            for route in main.app.routes
            if isinstance(route, APIRoute)
            and route.path == operation["legacyRoute"]
            and operation["method"] in route.methods
        )
        assert operation["legacyForm"] == [
            {"alias": field.alias, "required": field.required}
            for field in route.dependant.body_params
        ]
    assert (
        set(CASES) == set(NATIVE["x-operations"]) == {f"A{i:02}" for i in range(1, 14)}
    )


@pytest.mark.parametrize("operation", sorted(CASES))
def test_variant_examples(operation: str) -> None:
    spec = NATIVE["x-operations"][operation]
    case = CASES[operation]
    if operation == "A01":
        validate(case["input"], "Ready")
        validate(EXAMPLES["nativeReady"], "Ready")
        with pytest.raises(ContractError, match="SchemaMismatch"):
            validate(case["invalidInput"], "Ready")
    else:
        positive = request(operation)
        verify_request(positive, session(positive))
        with pytest.raises(ContractError, match="SchemaMismatch"):
            validate(case["invalidInput"], spec["input"])
        # Type-check this wrapper against the full discriminated envelope too.
        validate(positive)
    validate(case["output"], spec["output"])
    with pytest.raises(ContractError, match="SchemaMismatch"):
        validate(case["invalidOutput"], spec["output"])


MODELS = [
    main.HealthResponse,
    main.OrganizeExportPlan,
    main.NativeTextSource,
    main.NativeTextPreviewPlan,
    main.NativeTextFontValidationPlan,
    main.PdfFormFieldResponse,
    main.PdfAnnotationResponse,
    main.RedactionIndexRequest,
    main.ExportWarning,
    image_documents.ImageLayout,
    ConversionOptions,
    redaction_geometry.ResolveMatches,
]


@pytest.mark.parametrize("model", MODELS, ids=lambda model: model.__name__)
def test_historical_schema_matches_actual_pydantic(model) -> None:
    actual = model.model_json_schema(by_alias=True)
    for name, value in actual.pop("$defs", {}).items():
        assert value == LEGACY["$defs"][name]
    assert actual == LEGACY["$defs"][model.__name__]


def test_parse_existing_models_on_positive_and_negative_samples() -> None:
    main.HealthResponse.model_validate(CASES["A01"]["output"])
    with pytest.raises(ValidationError):
        main.HealthResponse.model_validate(CASES["A01"]["invalidOutput"])
    image_documents.ImageLayout.model_validate(CASES["A03"]["input"]["options"])
    with pytest.raises(ValidationError):
        image_documents.ImageLayout.model_validate({"margin": float("inf")})
    for code, field, model in [
        ("A05", "plan", main.NativeTextPreviewPlan),
        ("A08", "options", main.RedactionIndexRequest),
        ("A09", "selections", redaction_geometry.ResolveMatches),
        ("A12", "options", ConversionOptions),
        ("A13", "plan", main.NativeTextFontValidationPlan),
    ]:
        model.model_validate(CASES[code]["input"][field])
        negative = CASES[code]["invalidInput"].get(field)
        if negative is None:
            negative = {"editedOnly": None}
        with pytest.raises(ValidationError):
            model.model_validate(negative)
    for code, field, model in [
        ("A04", "spans", main.NativeTextSource),
        ("A06", "fields", main.PdfFormFieldResponse),
        ("A07", "annotations", main.PdfAnnotationResponse),
    ]:
        (item,) = CASES[code]["output"][field]
        model.model_validate(item["source"] if code == "A04" else item)
        with pytest.raises(ValidationError):
            model.model_validate({})
    ocr.validate_mode(CASES["A11"]["input"]["mode"])
    with pytest.raises(ocr.OcrError):
        ocr.validate_mode(CASES["A11"]["invalidInput"]["mode"])


@pytest.mark.parametrize("path", ["/pdf/native-text", "/pdf/forms"])
def test_historical_page_index_routes(path: str) -> None:
    route = next(
        route
        for route in main.app.routes
        if isinstance(route, APIRoute) and route.path == path
    )
    page_field = next(
        field for field in route.dependant.body_params if field.alias == "pageIndex"
    )
    assert page_field.validate(0) == (0, None)
    _, errors = page_field.validate(-1)
    assert errors


def upload(name: str, mime: str, data: bytes) -> UploadFile:
    return UploadFile(
        io.BytesIO(data), filename=name, headers=Headers({"content-type": mime})
    )


def test_historical_v1_absence_duplicate_and_explicit_null() -> None:
    original = HISTORICAL["v1"]
    assert not {"schemaVersion", "exportOptions"} & original.keys()
    parsed = main.parse_organize_plan(json.dumps(original))
    assert parsed.schema_version == 1 and parsed.export_options is None
    explicit = main.parse_organize_plan(json.dumps(patch(original, exportOptions=None)))
    assert parsed == explicit
    file = upload(
        "source.pdf", "application/pdf", (PDFS / "pdf-small-1-page.pdf").read_bytes()
    )
    response = asyncio.run(main.export_organize_pdf(json.dumps(original), file=file))
    assert len(PdfReader(io.BytesIO(response.body), strict=True).pages) == 2


def test_historical_v2_image_binding() -> None:
    payload = HISTORICAL["v2Multipart"]

    async def perform(ids):
        document = upload(
            "source.pdf",
            "application/pdf",
            (PDFS / "pdf-small-1-page.pdf").read_bytes(),
        )
        image = upload(
            payload["fixture"], "image/png", (PDFS / payload["fixture"]).read_bytes()
        )
        return await main.export_organize_pdf(
            json.dumps(HISTORICAL["v2"]),
            files=[document],
            image_files=[image],
            image_ids=json.dumps(ids),
            document_ids=json.dumps(payload["documentIds"]),
        )

    parsed = main.parse_organize_plan(json.dumps(HISTORICAL["v2"]))
    assert parsed.schema_version == 2 and parsed.signature_images[0].id == "image-1"
    result = asyncio.run(perform(payload["imageIds"]))
    assert len(PdfReader(io.BytesIO(result.body), strict=True).pages) == 1
    with pytest.raises(HTTPException) as error:
        asyncio.run(perform(["wrong-id"]))
    assert error.value.status_code == 422


@pytest.mark.parametrize(
    "plan",
    [
        {"schemaVersion": 3, "pages": []},
        {"schemaVersion": None, "pages": []},
        {"pages": [{"sourcePageIndex": 0, "rotation": 10}]},
        {"pages": [{"sourcePageIndex": -1}]},
    ],
)
def test_historical_invalid_plans(plan: dict) -> None:
    with pytest.raises(HTTPException) as error:
        main.parse_organize_plan(json.dumps(plan))
    assert error.value.status_code == 422


def test_historical_multipart_duplicate_id_is_rejected() -> None:
    assert main.parse_document_ids(None, 1) == ["active-document"]
    with pytest.raises(HTTPException) as error:
        main.parse_document_ids('["same","same"]', 2)
    assert error.value.status_code == 422


@pytest.mark.parametrize(
    ("wire", "code"),
    [
        (b'{"kind":"ready","kind":"request"}', "DuplicateKey"),
        (b'{"data":NaN}', "NonFinite"),
        (b'{"data":1e999}', "NonFinite"),
        (b'{"data":9007199254740992}', "UnsafeInteger"),
        (b'{"data":9.007199254740992e15}', "UnsafeInteger"),
    ],
)
def test_strict_wire_numbers_and_duplicate_keys(wire: bytes, code: str) -> None:
    with pytest.raises(ContractError, match=code):
        read_message(wire, len(wire))


def test_read_valid_frame_then_reject_truncation_and_version() -> None:
    value = request("A10")
    payload = json.dumps(value).encode()
    assert read_message(payload, len(payload)) == value
    with pytest.raises(ContractError, match="IncompleteFrame"):
        read_message(payload[:-1], len(payload))
    with pytest.raises(ContractError, match="InvalidJson"):
        read_message(payload[:-1], len(payload) - 1)
    wrong = json.dumps(patch(value, ipc={"major": 2, "minor": 0})).encode()
    with pytest.raises(ContractError, match="SchemaMismatch"):
        read_message(wrong, len(wrong))


def test_truncated_result_never_becomes_a_terminal() -> None:
    value = request("A10")
    result = patch(CASES["A10"]["output"], proof={"kind": "standard"})
    queued, running, completed = events(value, result)
    body = json.dumps(completed).encode()
    assert read_message(body, len(body)) == completed
    with pytest.raises(ContractError, match="IncompleteFrame"):
        read_message(body[: len(body) // 2], len(body))
    with pytest.raises(ContractError, match="MissingTerminal"):
        verify_event_stream(value, [queued, running])


def test_declared_segment_digest_and_limits() -> None:
    data = b"synthetic sample"
    seg = {
        "segmentId": "payload",
        "length": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "contentType": "application/octet-stream",
    }
    frame = {"sequence": 0, "segments": [seg], "declaredBytes": len(data)}
    verify_segments(frame, [data], 100)
    for contents, limit, code in [
        ([], 100, "IncompleteFrame"),
        ([data[:-1]], 100, "SegmentLength"),
        ([b"x" + data[1:]], 100, "SegmentDigest"),
        ([data, b""], 100, "UnexpectedSegment"),
        ([data], 1, "ResourceLimit"),
    ]:
        with pytest.raises(ContractError, match=code):
            verify_segments(frame, contents, limit)


def test_imported_object_capability_and_stale_bindings() -> None:
    value = request("A10")
    verify_request(value, session(value))
    with pytest.raises(ContractError, match="MissingCapability"):
        verify_request(value, session(value, allow_widgets=False))
    with pytest.raises(ContractError, match="StalePlan"):
        verify_request(value, session(value, revision=5))
    stale = copy.deepcopy(value)
    stale["sources"][0]["identity"]["externalRevision"] += 1
    with pytest.raises(ContractError, match="StaleOrUnknownSource"):
        verify_request(stale, session(value))
    for edits, code in [
        ({"windowId": "another-window"}, "WrongWindow"),
        ({"engineBuild": "different-engine"}, "ProfileChanged"),
        ({"generation": 4}, "StaleGeneration"),
    ]:
        with pytest.raises(ContractError, match=code):
            verify_request(patch(value, **edits), session(value))
    changed = copy.deepcopy(value)
    changed["work"]["input"]["imageAssets"][0]["imageId"] = "wrong-id"
    with pytest.raises(ContractError, match="ImageBinding"):
        verify_request(changed, session(value))


def test_ready_profiles_keep_url_and_handshake_separate() -> None:
    validate(CASES["A01"]["input"], "Ready")
    validate(EXAMPLES["nativeReady"], "Ready")
    for subject, field in [("legacy", "serviceUrl"), ("native", "handshake")]:
        example = copy.deepcopy(
            CASES["A01"]["input"] if subject == "legacy" else EXAMPLES["nativeReady"]
        )
        del example[field]
        with pytest.raises(ContractError, match="SchemaMismatch"):
            validate(example, "Ready")


def test_event_order_and_single_terminal() -> None:
    value = request("A08")
    start, running, end = events(value, {"pagesEmitted": 1})
    page = event(
        value, "page", 2, data={"page": 1, "native": [], "ocr": [], "issue": None}
    )
    end["sequence"] = 3
    assert verify_event_stream(value, [start, running, page, end]) == "result"
    for messages, code in [
        ([start, running, patch(page, generation=2), end], "StaleGeneration"),
        ([start, running, page], "MissingTerminal"),
        ([start, running, page, end, patch(end, sequence=4)], "AfterTerminal"),
        ([start, running, page, patch(end, sequence=2)], "EventSequence"),
        (
            [start, running, page, patch(page, sequence=3), patch(end, sequence=4)],
            "PageSequence",
        ),
    ]:
        with pytest.raises(ContractError, match=code):
            verify_event_stream(value, messages)


def test_effects_independent_and_no_retry_when_unknown() -> None:
    value = request("A10", profile="legacy")
    digest = EXAMPLES["sourceIdentity"]["sha256"]
    intent = {
        "commitId": "primary-1",
        "destinationId": "dest-main",
        "revision": 4,
        "expectedSha256": digest,
        "expectedLength": 100,
    }
    secondary = patch(intent, commitId="secondary-1", destinationId="dest-copy")
    effects = {
        "primary": {
            "state": "committed",
            "intent": intent,
            "observedSha256": digest,
            "observedLength": 100,
        },
        "secondary": {"state": "unknown", "intent": secondary, "reason": "missing-ack"},
    }
    verify_publications(effects)
    with pytest.raises(ContractError, match="DuplicateCommit"):
        verify_publications(
            patch(effects, secondary=patch(effects["secondary"], intent=intent))
        )
    with pytest.raises(ContractError, match="PublicationDigest"):
        verify_publications(
            patch(effects, primary=patch(effects["primary"], observedLength=101))
        )
    failure = event(
        value,
        "failed",
        0,
        publications=effects,
        error={
            "stage": "reconcile",
            "code": "CommitUnknown",
            "retryable": False,
            "effect": "unknown",
        },
    )
    assert verify_event_stream(value, [failure]) == "failed"
    with pytest.raises(ContractError, match="RetryWithUnknownEffect"):
        verify_event_stream(
            value, [patch(failure, error=patch(failure["error"], retryable=True))]
        )
    cancelled = event(
        value,
        "cancelled",
        1,
        publications={
            "primary": effects["primary"],
            "secondary": {"state": "none"},
        },
    )
    assert (
        verify_event_stream(value, [event(value, "queued", 0), cancelled])
        == "cancelled"
    )


def test_secure_receipt_fields_are_bound_to_actual_observation() -> None:
    value = request("A10")
    rectangle = {"x0": 12, "y0": 24, "x1": 60, "y1": 42}
    value["work"]["input"]["plan"]["redactions"] = [
        {
            "id": "r1",
            "type": "redaction",
            "sourceDocumentId": "s1",
            "page": 1,
            "rect": rectangle,
        },
    ]
    zones = [{"occurrenceId": "p1", "page": 1, "rect": rectangle}]
    actual = copy.deepcopy(CASES["A10"]["output"]["artifact"])
    receipt = {
        "proofVersion": 1,
        "receiptId": "receipt-1",
        "generation": 3,
        "windowId": "window-1",
        "requestId": "request-1",
        "planRevision": 4,
        "artifact": actual,
        "sources": [value["sources"][0]["identity"]],
        "assets": [value["work"]["input"]["imageAssets"][0]["binary"]],
        "zones": zones,
        "method": "raster-reconstruction",
        "offlineVerification": "verified",
        "engineBuild": "qa-build",
        "profile": "native",
    }
    result = {
        "artifact": actual,
        "proof": {"kind": "native", "receipt": receipt},
        "warnings": [],
    }
    verify_secure_result(value, result, actual, zones)
    assert verify_event_stream(value, events(value, result)) == "result"
    for field, wrong in [
        ("generation", 2),
        ("requestId", "request-2"),
        ("planRevision", 5),
        ("engineBuild", "wrong-engine"),
        ("assets", []),
        ("artifact", patch(actual, artifactId="other-result")),
        ("zones", [patch(zones[0], occurrenceId="p2")]),
    ]:
        replaced = patch(
            result,
            proof={"kind": "native", "receipt": patch(receipt, **{field: wrong})},
        )
        with pytest.raises(ContractError, match="ReceiptBinding"):
            verify_secure_result(value, replaced, actual, zones)
    value["profile"] = "legacy"
    verify_secure_result(value, CASES["A10"]["output"], actual, zones)
    with pytest.raises(ContractError, match="SchemaMismatch"):
        verify_secure_result(value, HISTORICAL["unsafeLegacyResult"], actual, zones)


def test_generation_is_deterministic_and_includes_public_types() -> None:
    first = render()
    assert first == render()
    for name in (
        "WireMessage",
        "Request",
        "Ready",
        "Publications",
        "SecureReceipt",
    ):
        assert name in first["contract.ts"] and name in first["contract.rs"]


def test_output_name_is_a_proposal_without_path() -> None:
    artifact = copy.deepcopy(CASES["A10"]["output"]["artifact"])
    validate(artifact, "Artifact")
    with pytest.raises(ContractError, match="SchemaMismatch"):
        validate(patch(artifact, fileName="../outside.pdf"), "Artifact")
