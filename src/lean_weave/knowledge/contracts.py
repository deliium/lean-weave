"""Strict, versioned wire contracts for disposable knowledge records.

The schema is deliberately independent of the V2 index generation and the V3
service DTOs. Encoding is deterministic; decoding performs no I/O, grants no
scope and never certifies that evidence is current. A serialized ``verified``
state is only a claim until :func:`lean_weave.knowledge.projection.require_current`
(or a fresh projection) proves it against live bytes.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Annotated, Any, Literal, TypeAlias

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from lean_weave.context.models import SymbolKind, iter_lines, normalize_relative_path
from lean_weave.context.policy import contains_secret
from lean_weave.errors import LeanWeaveError
from lean_weave.logging_setup import get_logger

log = get_logger("knowledge.contracts")

SCHEMA_VERSION = 1
MAX_WIRE_BYTES = 4_096
MAX_EVIDENCE = 8
MAX_CLAIMS = 8
MAX_PATH_BYTES = 512
MAX_VALUE_BYTES = 512
MAX_LABEL_BYTES = 256
MAX_LINE = 1_000_000

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_ADR_ID = re.compile(r"^ADR-[0-9]{3}$")
_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")

_KNOWLEDGE_CODES = frozenset(
    {
        "invalid_input",
        "unsupported_version",
        "scope_unavailable",
        "evidence_unknown",
        "evidence_stale",
        "identity_conflict",
        "record_limit",
    }
)

_KNOWLEDGE_MESSAGES = {
    "invalid_input": "Knowledge record input is invalid",
    "unsupported_version": "Knowledge schema version is not supported",
    "scope_unavailable": "Knowledge source scope is unavailable",
    "evidence_unknown": "Knowledge evidence is unknown",
    "evidence_stale": "Knowledge evidence is stale",
    "identity_conflict": "Knowledge identity is ambiguous",
    "record_limit": "Knowledge record exceeds a bounded limit",
}


class KnowledgeError(LeanWeaveError):
    """Stable public knowledge failure.

    Messages carry only fixed text per code. Rejected values, paths, hashes,
    snippets and validation messages are never included or logged.
    """

    def __init__(self, code: str) -> None:
        resolved = code if code in _KNOWLEDGE_CODES else "invalid_input"
        self.code = resolved
        super().__init__(_KNOWLEDGE_MESSAGES[resolved])
        log.debug("[Knowledge] refusal code=%s", resolved)


def _refuse(code: str) -> KnowledgeError:
    return KnowledgeError(code)


def _reject_text(value: str, *, maximum: int, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label}_must_be_text")
    try:
        encoded = value.encode("utf-8", "strict")
    except UnicodeEncodeError:
        raise ValueError(f"{label}_invalid_unicode") from None
    if not encoded or _CONTROL.search(value):
        raise ValueError(f"{label}_invalid")
    if len(encoded) > maximum:
        raise ValueError(f"{label}_too_large")
    if contains_secret(value):
        raise ValueError(f"{label}_credential")
    return value


def _canonical_path(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("path_required")
    if "\\" in value:
        raise ValueError("path_backslash")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError("path_control")
    if value.startswith("/") or (len(value) > 1 and value[1] == ":"):
        raise ValueError("path_absolute")
    try:
        normalized = normalize_relative_path(value)
    except Exception:
        raise ValueError("path_invalid") from None
    if normalized != value:
        raise ValueError("path_not_canonical")
    try:
        encoded = normalized.encode("utf-8", "strict")
    except UnicodeEncodeError:
        raise ValueError("path_invalid_unicode") from None
    if len(encoded) > MAX_PATH_BYTES:
        raise ValueError("path_too_large")
    if contains_secret(normalized):
        raise ValueError("path_credential")
    return normalized


def _hex64(value: str, label: str) -> str:
    if not isinstance(value, str) or not _HEX64.match(value):
        raise ValueError(f"{label}_invalid")
    return value


def _digest(value: str, label: str) -> str:
    if not isinstance(value, str) or not _DIGEST.match(value):
        raise ValueError(f"{label}_invalid")
    return value


def _check_version(data: dict[str, Any]) -> None:
    if "schema_version" not in data:
        raise _refuse("invalid_input")
    version = data["schema_version"]
    if type(version) is not int:
        raise _refuse("invalid_input")
    if version != SCHEMA_VERSION:
        raise _refuse("unsupported_version")


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def _wire_bytes(model: BaseModel) -> bytes:
    return _canonical_json(model.model_dump(mode="json")).encode("utf-8", "strict")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> Any:
    raise ValueError("non_finite")


class _Model(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        strict=True,
        hide_input_in_errors=True,
    )


class SourceSpan(_Model):
    """Bounded inclusive logical-line locator."""

    start_line: int = Field(ge=1, le=MAX_LINE)
    end_line: int = Field(ge=1, le=MAX_LINE)

    @model_validator(mode="after")
    def _bounded(self) -> "SourceSpan":
        if self.end_line < self.start_line:
            raise ValueError("end_line_must_not_precede_start")
        return self


class FileSubject(_Model):
    kind: Literal["file"]
    file_id: str
    path: str

    @field_validator("file_id")
    @classmethod
    def _file_id(cls, value: str) -> str:
        return _hex64(value, "file_id")

    @field_validator("path")
    @classmethod
    def _path(cls, value: str) -> str:
        return _canonical_path(value)


class SymbolSubject(_Model):
    kind: Literal["symbol"]
    symbol_id: str
    file_id: str
    path: str
    local_name: str
    symbol_kind: SymbolKind

    @field_validator("symbol_id", "file_id")
    @classmethod
    def _ids(cls, value: str) -> str:
        return _hex64(value, "id")

    @field_validator("path")
    @classmethod
    def _path(cls, value: str) -> str:
        return _canonical_path(value)

    @field_validator("local_name")
    @classmethod
    def _name(cls, value: str) -> str:
        return _reject_text(value, maximum=MAX_LABEL_BYTES, label="local_name")

    @field_validator("symbol_kind", mode="before")
    @classmethod
    def _kind(cls, value: Any) -> Any:
        if isinstance(value, SymbolKind):
            return value
        if isinstance(value, str):
            try:
                return SymbolKind(value)
            except ValueError:
                raise ValueError("symbol_kind_invalid") from None
        raise ValueError("symbol_kind_invalid")


Subject: TypeAlias = Annotated[FileSubject | SymbolSubject, Field(discriminator="kind")]


class SourceEvidence(_Model):
    """One source or test pointer with independent current digests."""

    kind: Literal["source", "test"]
    path: str
    source_digest: str
    raw_revision: str
    span: SourceSpan | None = None
    span_sha256: str

    @field_validator("path")
    @classmethod
    def _path(cls, value: str) -> str:
        return _canonical_path(value)

    @field_validator("source_digest", "raw_revision")
    @classmethod
    def _digests(cls, value: str) -> str:
        return _digest(value, "digest")

    @field_validator("span_sha256")
    @classmethod
    def _span(cls, value: str) -> str:
        return _hex64(value, "span_sha256")

    @model_validator(mode="after")
    def _kind_matches_path(self) -> "SourceEvidence":
        expected = "test" if self.path.split("/", 1)[0] == "tests" else "source"
        if self.kind != expected:
            raise ValueError("evidence_kind_must_match_path")
        return self


class AdrReference(_Model):
    """External, immutable citation. Its presence proves no runtime claim."""

    kind: Literal["adr"]
    adr_id: str
    commit: str
    blob_sha256: str
    section: str

    @field_validator("adr_id")
    @classmethod
    def _adr(cls, value: str) -> str:
        if not isinstance(value, str) or not _ADR_ID.match(value):
            raise ValueError("adr_id_invalid")
        return value

    @field_validator("commit")
    @classmethod
    def _commit(cls, value: str) -> str:
        if not isinstance(value, str) or not _COMMIT.match(value):
            raise ValueError("commit_invalid")
        return value

    @field_validator("blob_sha256")
    @classmethod
    def _blob(cls, value: str) -> str:
        return _hex64(value, "blob_sha256")

    @field_validator("section")
    @classmethod
    def _section(cls, value: str) -> str:
        return _reject_text(value, maximum=MAX_LABEL_BYTES, label="section")


EvidenceRef: TypeAlias = Annotated[
    SourceEvidence | AdrReference, Field(discriminator="kind")
]

ClaimKind = Literal[
    "declared_signature",
    "invariant",
    "error",
    "side_effect",
    "dependency",
]
ClaimState = Literal["verified", "inferred", "stale"]
RecordState = Literal["verified", "inferred", "stale"]


class KnowledgeClaim(_Model):
    kind: ClaimKind
    value: str
    evidence_indices: tuple[int, ...] = Field(min_length=1, max_length=MAX_EVIDENCE)
    state: ClaimState

    @field_validator("value")
    @classmethod
    def _value(cls, value: str) -> str:
        return _reject_text(value, maximum=MAX_VALUE_BYTES, label="claim_value")

    @field_validator("evidence_indices", mode="before")
    @classmethod
    def _tuple_indices(cls, values: Any) -> Any:
        return tuple(values) if isinstance(values, list) else values

    @field_validator("evidence_indices")
    @classmethod
    def _indices(cls, values: tuple[int, ...]) -> tuple[int, ...]:
        if any(type(index) is not int or index < 0 for index in values):
            raise ValueError("evidence_index_invalid")
        if tuple(sorted(set(values))) != values:
            raise ValueError("evidence_indices_not_canonical")
        return values

    @model_validator(mode="after")
    def _verified_shape(self) -> "KnowledgeClaim":
        if self.state == "verified":
            if self.kind != "declared_signature":
                raise ValueError("verified_claim_kind_invalid")
            if self.evidence_indices != (0,):
                raise ValueError("verified_claim_evidence_invalid")
        return self


def _subject_id(subject: FileSubject | SymbolSubject) -> str:
    return subject.file_id if subject.kind == "file" else subject.symbol_id


class KnowledgeRecord(_Model):
    """One disposable, versioned record with explicit provenance."""

    schema_version: Literal[SCHEMA_VERSION]
    scope_key: str
    scope_revision: str
    record_id: str
    subject: Subject
    evidence: tuple[EvidenceRef, ...] = Field(min_length=1, max_length=MAX_EVIDENCE)
    claims: tuple[KnowledgeClaim, ...] = Field(default=(), max_length=MAX_CLAIMS)
    state: RecordState

    def __init__(self, **data: Any) -> None:
        _check_version(data)
        try:
            super().__init__(**data)
        except ValidationError:
            raise _refuse("invalid_input") from None

    @field_validator("schema_version", mode="before")
    @classmethod
    def _version(cls, value: Any) -> Any:
        if type(value) is not int:
            raise ValueError("version_must_be_integer")
        if value != SCHEMA_VERSION:
            raise ValueError("version_unsupported")
        return value

    @field_validator("evidence", "claims", mode="before")
    @classmethod
    def _sequences(cls, value: Any) -> Any:
        return tuple(value) if isinstance(value, list) else value

    @field_validator("scope_key", "scope_revision", "record_id")
    @classmethod
    def _ids(cls, value: str) -> str:
        return _hex64(value, "id")

    @model_validator(mode="after")
    def _linkage(self) -> "KnowledgeRecord":
        primary = self.evidence[0]
        if not isinstance(primary, SourceEvidence):
            raise ValueError("primary_evidence_must_be_source")
        if self.record_id != _subject_id(self.subject):
            raise ValueError("record_id_must_match_subject")
        if primary.path != self.subject.path:
            raise ValueError("subject_path_must_match_primary")
        if self.subject.kind == "symbol" and primary.span is None:
            raise ValueError("symbol_requires_primary_span")
        for claim in self.claims:
            if any(index >= len(self.evidence) for index in claim.evidence_indices):
                raise ValueError("claim_evidence_index_out_of_range")
        if self.state == "verified":
            if len(self.evidence) != 1:
                raise ValueError("verified_record_requires_one_pointer")
            if self.subject.kind == "file":
                if self.claims:
                    raise ValueError("verified_file_record_has_no_claims")
            else:
                if len(self.claims) != 1:
                    raise ValueError("verified_symbol_requires_one_signature")
                signature = self.claims[0]
                if (
                    signature.kind != "declared_signature"
                    or signature.state != "verified"
                    or signature.evidence_indices != (0,)
                ):
                    raise ValueError("verified_symbol_claim_invalid")
        return self


def validate_record(record: KnowledgeRecord) -> KnowledgeRecord:
    """Revalidate an exact record instance; reject smuggled or constructed values."""

    if type(record) is not KnowledgeRecord:
        raise _refuse("invalid_input")
    try:
        data = record.model_dump(mode="python")
    except Exception:
        raise _refuse("invalid_input") from None
    _check_version(data)
    try:
        return KnowledgeRecord.model_validate(data)
    except ValidationError:
        raise _refuse("invalid_input") from None
    except (RecursionError, ValueError, TypeError):
        raise _refuse("invalid_input") from None


def encode_record(record: KnowledgeRecord) -> bytes:
    """Return canonical compact UTF-8 bytes or a bounded refusal."""

    current = validate_record(record)
    try:
        payload = _wire_bytes(current)
    except (ValueError, TypeError, RecursionError):
        raise _refuse("invalid_input") from None
    if len(payload) > MAX_WIRE_BYTES:
        raise _refuse("record_limit")
    return payload


def decode_record(payload: bytes) -> KnowledgeRecord:
    """Decode one bounded wire record without I/O or trust promotion."""

    if type(payload) is not bytes:
        raise _refuse("invalid_input")
    if len(payload) > MAX_WIRE_BYTES:
        raise _refuse("record_limit")
    try:
        text = payload.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise _refuse("invalid_input") from None
    try:
        raw = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (ValueError, TypeError, RecursionError):
        raise _refuse("invalid_input") from None
    if not isinstance(raw, dict):
        raise _refuse("invalid_input")
    _check_version(raw)
    try:
        return KnowledgeRecord.model_validate(raw)
    except ValidationError:
        raise _refuse("invalid_input") from None
    except (RecursionError, ValueError, TypeError):
        raise _refuse("invalid_input") from None


def canonical_path(value: str) -> str:
    """Return a canonical checkout-relative POSIX path or raise ``ValueError``."""

    return _canonical_path(value)


def span_sha256(text: str, span: SourceSpan | None) -> str:
    """Hash the exact canonical line slice; no synthetic final LF.

    ``None`` denotes the empty file and hashes the empty byte string.
    """

    if span is None:
        data = b""
    else:
        lines = iter_lines(text)
        if span.end_line > len(lines):
            raise _refuse("invalid_input")
        data = "\n".join(lines[span.start_line - 1 : span.end_line]).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


__all__ = [
    "AdrReference",
    "ClaimKind",
    "ClaimState",
    "EvidenceRef",
    "FileSubject",
    "KnowledgeClaim",
    "KnowledgeError",
    "KnowledgeRecord",
    "MAX_CLAIMS",
    "MAX_EVIDENCE",
    "MAX_WIRE_BYTES",
    "RecordState",
    "SCHEMA_VERSION",
    "SourceEvidence",
    "SourceSpan",
    "Subject",
    "SymbolSubject",
    "canonical_path",
    "decode_record",
    "encode_record",
    "span_sha256",
    "validate_record",
]
