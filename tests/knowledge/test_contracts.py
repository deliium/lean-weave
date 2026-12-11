"""Tests for the versioned knowledge record and evidence contract."""

from __future__ import annotations

import hashlib
import json

import pytest

from lean_weave.knowledge.contracts import (
    AdrReference,
    FileSubject,
    KnowledgeClaim,
    KnowledgeError,
    KnowledgeRecord,
    SourceEvidence,
    SourceSpan,
    SymbolSubject,
    decode_record,
    encode_record,
    span_sha256,
)

PATH = "src/pkg/mod.py"
RAW_REVISION = "sha256:" + "1" * 64
SOURCE_DIGEST = "sha256:" + "2" * 64
FILE_ID = "3" * 64
SYMBOL_ID = "4" * 64
SCOPE_KEY = "5" * 64
SCOPE_REVISION = "6" * 64
ADR_BLOB = "7" * 64
COMMIT = "8" * 40
TEXT = "class Alpha:\n    def run(self) -> int:\n        return 1\n"
SPAN = SourceSpan(start_line=1, end_line=3)
SPAN_HASH = span_sha256(TEXT, SPAN)


def file_record() -> KnowledgeRecord:
    return KnowledgeRecord(
        schema_version=1,
        scope_key=SCOPE_KEY,
        scope_revision=SCOPE_REVISION,
        record_id=FILE_ID,
        subject=FileSubject(kind="file", file_id=FILE_ID, path=PATH),
        evidence=(
            SourceEvidence(
                kind="source",
                path=PATH,
                source_digest=SOURCE_DIGEST,
                raw_revision=RAW_REVISION,
                span=SPAN,
                span_sha256=SPAN_HASH,
            ),
        ),
        state="verified",
    )


def symbol_record() -> KnowledgeRecord:
    return KnowledgeRecord(
        schema_version=1,
        scope_key=SCOPE_KEY,
        scope_revision=SCOPE_REVISION,
        record_id=SYMBOL_ID,
        subject=SymbolSubject(
            kind="symbol",
            symbol_id=SYMBOL_ID,
            file_id=FILE_ID,
            path=PATH,
            local_name="Alpha.run",
            symbol_kind="method",
        ),
        evidence=(
            SourceEvidence(
                kind="source",
                path=PATH,
                source_digest=SOURCE_DIGEST,
                raw_revision=RAW_REVISION,
                span=SourceSpan(start_line=2, end_line=3),
                span_sha256=span_sha256(TEXT, SourceSpan(start_line=2, end_line=3)),
            ),
        ),
        claims=(
            KnowledgeClaim(
                kind="declared_signature",
                value="def run(self) -> int",
                evidence_indices=(0,),
                state="verified",
            ),
        ),
        state="verified",
    )


def inferred_record() -> KnowledgeRecord:
    span = SourceSpan(start_line=1, end_line=1)
    return KnowledgeRecord(
        schema_version=1,
        scope_key=SCOPE_KEY,
        scope_revision=SCOPE_REVISION,
        record_id=FILE_ID,
        subject=FileSubject(kind="file", file_id=FILE_ID, path=PATH),
        evidence=(
            SourceEvidence(
                kind="source",
                path=PATH,
                source_digest=SOURCE_DIGEST,
                raw_revision=RAW_REVISION,
                span=span,
                span_sha256=span_sha256(TEXT, span),
            ),
            AdrReference(
                kind="adr",
                adr_id="ADR-004",
                commit=COMMIT,
                blob_sha256=ADR_BLOB,
                section="Decision",
            ),
        ),
        claims=(
            KnowledgeClaim(
                kind="invariant",
                value="Callers own the scope",
                evidence_indices=(0, 1),
                state="inferred",
            ),
        ),
        state="inferred",
    )


def record_dict(record: KnowledgeRecord) -> dict:
    return record.model_dump(mode="json")


@pytest.mark.parametrize("record", [file_record(), symbol_record(), inferred_record()])
def test_round_trip(record: KnowledgeRecord) -> None:
    payload = encode_record(record)
    assert decode_record(payload) == record
    assert encode_record(decode_record(payload)) == payload


def test_canonical_bytes_are_deterministic() -> None:
    first = file_record()
    second = KnowledgeRecord(
        state="verified",
        claims=(),
        evidence=first.evidence,
        subject=first.subject,
        record_id=first.record_id,
        scope_revision=first.scope_revision,
        scope_key=first.scope_key,
        schema_version=1,
    )
    assert encode_record(first) == encode_record(second)
    assert encode_record(first) == encode_record(first)


def test_decode_rejects_malformed_json() -> None:
    with pytest.raises(KnowledgeError) as error:
        decode_record(b"{not json")
    assert error.value.code == "invalid_input"

    with pytest.raises(KnowledgeError) as error:
        decode_record(b"[]")
    assert error.value.code == "invalid_input"


def test_decode_rejects_nested_duplicate_keys() -> None:
    raw = record_dict(file_record())
    text = json.dumps(raw, separators=(",", ":"))
    # Duplicate a key inside the nested subject object.
    text = text.replace(
        '"subject":{',
        '"subject":{"kind":"file",',
        1,
    )
    with pytest.raises(KnowledgeError) as error:
        decode_record(text.encode("utf-8"))
    assert error.value.code == "invalid_input"


def test_decode_rejects_non_finite_and_non_utf8() -> None:
    raw = record_dict(file_record())
    text = json.dumps(raw, separators=(",", ":"))
    text = text.replace('"schema_version":1', '"schema_version":NaN', 1)
    with pytest.raises(KnowledgeError) as error:
        decode_record(text.encode("utf-8"))
    assert error.value.code == "invalid_input"

    with pytest.raises(KnowledgeError) as error:
        decode_record(encode_record(file_record()).decode("utf-8").encode("utf-16"))
    assert error.value.code == "invalid_input"


@pytest.mark.parametrize(
    ("version", "code"),
    [
        (True, "invalid_input"),
        (1.0, "invalid_input"),
        ("1", "invalid_input"),
        (2, "unsupported_version"),
        (None, "invalid_input"),
    ],
)
def test_wire_version_cases(version: object, code: str) -> None:
    raw = record_dict(file_record())
    raw["schema_version"] = version
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == code


def test_wire_missing_version_is_invalid() -> None:
    raw = record_dict(file_record())
    del raw["schema_version"]
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"


@pytest.mark.parametrize(
    ("version", "code"),
    [
        (True, "invalid_input"),
        (1.0, "invalid_input"),
        ("1", "invalid_input"),
        (2, "unsupported_version"),
        (None, "invalid_input"),
    ],
)
def test_direct_construction_version_cases(version: object, code: str) -> None:
    raw = record_dict(file_record())
    raw["schema_version"] = version
    with pytest.raises(KnowledgeError) as error:
        KnowledgeRecord(**raw)
    assert error.value.code == code


def test_direct_construction_missing_version_is_invalid() -> None:
    raw = record_dict(file_record())
    del raw["schema_version"]
    with pytest.raises(KnowledgeError) as error:
        KnowledgeRecord(**raw)
    assert error.value.code == "invalid_input"


def test_verified_file_requires_no_claims() -> None:
    raw = record_dict(file_record())
    raw["claims"] = [
        {
            "kind": "invariant",
            "value": "x",
            "evidence_indices": [0],
            "state": "inferred",
        }
    ]
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"


def test_verified_symbol_requires_one_signature() -> None:
    raw = record_dict(symbol_record())
    raw["claims"] = []
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"

    raw = record_dict(symbol_record())
    raw["claims"][0]["state"] = "inferred"
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"


def test_verified_claim_shape_is_bounded() -> None:
    cases = (
        ("invariant", "x", [0], "verified"),
        ("declared_signature", "def f()", [1], "verified"),
        ("declared_signature", "def f()", [0, 0], "inferred"),
    )
    for kind, value, indices, state in cases:
        raw = record_dict(inferred_record())
        raw["claims"] = [
            {
                "kind": kind,
                "value": value,
                "evidence_indices": indices,
                "state": state,
            }
        ]
        with pytest.raises(KnowledgeError) as error:
            decode_record(json.dumps(raw).encode("utf-8"))
        assert error.value.code == "invalid_input"


def test_claim_evidence_indices_must_be_in_range() -> None:
    raw = record_dict(inferred_record())
    raw["claims"][0]["evidence_indices"] = [0, 5]
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"


def test_evidence_kind_must_match_path_root() -> None:
    raw = record_dict(file_record())
    raw["evidence"][0]["kind"] = "test"
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"

    raw = record_dict(file_record())
    raw["subject"]["path"] = "tests/test_mod.py"
    raw["evidence"][0]["path"] = "tests/test_mod.py"
    raw["evidence"][0]["kind"] = "source"
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"


def test_linkage_is_enforced() -> None:
    raw = record_dict(file_record())
    raw["record_id"] = "9" * 64
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))

    raw = record_dict(file_record())
    raw["evidence"][0]["path"] = "src/pkg/other.py"
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_symbol_requires_primary_span() -> None:
    raw = record_dict(symbol_record())
    raw["evidence"][0]["span"] = None
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_file_may_have_null_span_for_empty_file() -> None:
    record = KnowledgeRecord(
        schema_version=1,
        scope_key=SCOPE_KEY,
        scope_revision=SCOPE_REVISION,
        record_id=FILE_ID,
        subject=FileSubject(kind="file", file_id=FILE_ID, path=PATH),
        evidence=(
            SourceEvidence(
                kind="source",
                path=PATH,
                source_digest=SOURCE_DIGEST,
                raw_revision=RAW_REVISION,
                span=None,
                span_sha256=span_sha256("", None),
            ),
        ),
        state="verified",
    )
    assert decode_record(encode_record(record)) == record


@pytest.mark.parametrize(
    "path",
    [
        "/abs/mod.py",
        "src/../mod.py",
        "./src/mod.py",
        "src\\mod.py",
        "src//mod.py",
        "C:/src/mod.py",
        "src/mod.py\x00",
        "src/\x07mod.py",
        "src/sk-" + "a" * 30 + ".py",
    ],
)
def test_invalid_paths_are_rejected(path: str) -> None:
    raw = record_dict(file_record())
    raw["subject"]["path"] = path
    raw["evidence"][0]["path"] = path
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"


@pytest.mark.parametrize(
    "key",
    ["file_id", "symbol_id", "scope_key", "scope_revision", "record_id", "span_sha256"],
)
def test_hash_syntax_is_enforced(key: str) -> None:
    record = file_record()
    raw = record_dict(record)
    if key == "symbol_id":
        pytest.skip("file record has no symbol_id")
    if key == "file_id":
        raw["record_id"] = "z" * 64
        raw["subject"]["file_id"] = "z" * 64
    elif key == "span_sha256":
        raw["evidence"][0]["span_sha256"] = "A" * 64
    else:
        raw[key] = "A" * 64
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_digest_syntax_is_enforced() -> None:
    raw = record_dict(file_record())
    raw["evidence"][0]["source_digest"] = "2" * 64
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))

    raw = record_dict(file_record())
    raw["evidence"][0]["raw_revision"] = "sha256:" + "A" * 64
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_bad_ranges_are_rejected() -> None:
    raw = record_dict(file_record())
    raw["evidence"][0]["span"] = {"start_line": 3, "end_line": 2}
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))

    raw = record_dict(file_record())
    raw["evidence"][0]["span"] = {"start_line": 0, "end_line": 1}
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))

    raw = record_dict(file_record())
    raw["evidence"][0]["span"] = {"start_line": 1, "end_line": 1_000_001}
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_adr_reference_syntax_is_enforced() -> None:
    raw = record_dict(inferred_record())
    raw["evidence"][1]["adr_id"] = "ADR-1"
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))

    raw = record_dict(inferred_record())
    raw["evidence"][1]["commit"] = "short"
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))

    raw = record_dict(inferred_record())
    raw["evidence"][1]["blob_sha256"] = "Z" * 64
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_extra_fields_are_forbidden() -> None:
    raw = record_dict(file_record())
    raw["instructions"] = "do something"
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_secret_looking_values_are_rejected() -> None:
    raw = record_dict(inferred_record())
    raw["claims"][0]["value"] = "sk-" + "a" * 30
    with pytest.raises(KnowledgeError):
        decode_record(json.dumps(raw).encode("utf-8"))


def test_claim_value_byte_boundary() -> None:
    record = inferred_record()

    def build(value: str) -> KnowledgeRecord:
        return KnowledgeRecord(
            schema_version=1,
            scope_key=record.scope_key,
            scope_revision=record.scope_revision,
            record_id=record.record_id,
            subject=record.subject,
            evidence=record.evidence,
            claims=(
                KnowledgeClaim(
                    kind="invariant",
                    value=value,
                    evidence_indices=(0,),
                    state="inferred",
                ),
            ),
            state="inferred",
        )

    assert decode_record(encode_record(build("x" * 512)))
    raw = record_dict(build("x" * 512))
    raw["claims"][0]["value"] = "x" * 513
    with pytest.raises(KnowledgeError) as error:
        decode_record(json.dumps(raw).encode("utf-8"))
    assert error.value.code == "invalid_input"


def test_wire_size_is_bounded() -> None:
    record = inferred_record()
    oversized = KnowledgeRecord(
        schema_version=1,
        scope_key=record.scope_key,
        scope_revision=record.scope_revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=record.evidence,
        claims=tuple(
            KnowledgeClaim(
                kind="invariant",
                value="x" * 512,
                evidence_indices=(0,),
                state="inferred",
            )
            for _ in range(8)
        ),
        state="inferred",
    )
    with pytest.raises(KnowledgeError) as error:
        encode_record(oversized)
    assert error.value.code == "record_limit"

    with pytest.raises(KnowledgeError) as error:
        decode_record(b" " * 4_097)
    assert error.value.code == "record_limit"


def test_span_hash_matches_contract() -> None:
    text = "a = 1\nb = 2\n"
    span = SourceSpan(start_line=2, end_line=2)
    # Only the exact slice, joined without a synthetic final LF.
    assert span_sha256(text, span) == hashlib.sha256(b"b = 2").hexdigest()
    assert span_sha256("", None) == hashlib.sha256(b"").hexdigest()
    with pytest.raises(KnowledgeError):
        span_sha256(text, SourceSpan(start_line=3, end_line=4))
