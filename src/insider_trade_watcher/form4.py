"""Normalize one locally acquired SEC Form 4 XML document for research."""

import argparse
import hashlib
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from xml.parsers import expat

from .boundary import MAX_BYTES, Record, canonical, digest, read_json, utc
from .engine import Transaction


def parse(raw):
    # Parse with explicit limits and reject DTDs before processing their contents.
    from xml.etree.ElementTree import TreeBuilder

    if len(raw) > MAX_BYTES:
        raise ValueError("Form 4 exceeds byte limit")
    builder = TreeBuilder()
    parser = expat.ParserCreate(namespace_separator="}")
    depth = count = 0

    def start(tag, attrs):
        nonlocal depth, count
        depth += 1
        count += 1
        if depth > 32 or count > 20000:
            raise ValueError("XML structure exceeds limit")
        builder.start(tag.rsplit("}", 1)[-1], attrs)

    def end(tag):
        nonlocal depth
        depth -= 1
        builder.end(tag.rsplit("}", 1)[-1])

    def reject(*_):
        raise ValueError("DTD is forbidden")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = builder.data
    parser.StartDoctypeDeclHandler = reject
    parser.Parse(raw, True)
    return builder.close()


def field(node, path):
    children = node.findall(path)
    if len(children) != 1 or len(children[0]) or not (children[0].text or "").strip():
        raise ValueError(f"Missing or ambiguous field {path}")
    return children[0].text.strip()


def cik(value):
    if not re.fullmatch("[0-9]{1,10}", value) or int(value) == 0:
        raise ValueError("Invalid CIK")
    return value.zfill(10)


def normalize(raw, meta, *, now=None):
    """Return provenance, diagnostics and candidate records. Validate rights before parsing."""
    if meta["rights"] not in ("synthetic", "licensed"):
        raise ValueError("Reviewed use rights required")
    accession = meta["accession"]
    if not re.fullmatch("[0-9]{10}-[0-9]{2}-[0-9]{6}", accession):
        raise ValueError("Invalid accession")
    published = utc(meta["published_at"])
    captured = utc(meta["captured_at"])
    clock = now or datetime.now(UTC)
    if not published <= captured <= clock:
        raise ValueError("Invalid filing availability")
    approved = meta["reviewed_common_title"]
    currency = meta["reviewed_currency"]
    if (
        not isinstance(approved, str)
        or not approved.strip()
        or not re.fullmatch("[A-Z]{3}", currency)
    ):
        raise ValueError("Reviewed common equity title and currency required")
    root = parse(raw)
    if root.tag != "ownershipDocument" or field(root, "documentType") != "4":
        raise ValueError("Original Form 4 XML required. Amendments need manual reconciliation.")
    issuer = cik(field(root, "issuer/issuerCik"))
    if issuer != cik(meta["issuer_cik"]):
        raise ValueError("Issuer does not match filing metadata")
    owners = root.findall("reportingOwner")
    if not 1 <= len(owners) <= 20:
        raise ValueError("Invalid owner count")
    owner_ids = [cik(field(owner, "reportingOwnerId/rptOwnerCik")) for owner in owners]
    if len(set(owner_ids)) != len(owner_ids):
        raise ValueError("Duplicate owner")
    notes = {}
    for note in root.findall("footnotes/footnote"):
        identifier = note.get("id")
        if not identifier or identifier in notes:
            raise ValueError("Missing or duplicate footnote ID")
        notes[identifier] = " ".join("".join(note.itertext()).split())

    records = []
    skipped = []
    for ordinal, row in enumerate(root.findall("nonDerivativeTable/nonDerivativeTransaction"), 1):
        source = f"sec:{accession}:{ordinal}"
        if len(owners) != 1:
            skipped.append({"source_id": source, "reason": "JOINT_OWNERSHIP"})
            continue
        role = field(owners[0], "reportingOwnerRelationship/isOfficer").lower()
        if role not in {"0", "1", "true", "false"}:
            raise ValueError("Invalid officer flag")
        if role in {"0", "false"} or field(row, "securityTitle/value") != approved:
            skipped.append(
                {"source_id": source, "reason": "OUTSIDE_REVIEWED_OFFICER_OR_SECURITY_SCOPE"}
            )
            continue
        code = field(row, "transactionCoding/transactionCode")
        direction = field(row, "transactionAmounts/transactionAcquiredDisposedCode/value")
        if direction not in {"A", "D"}:
            raise ValueError("Invalid acquisition flag")
        if code != "P" or direction != "A":
            skipped.append({"source_id": source, "reason": "NOT_A_CODE_P_ACQUISITION"})
            continue
        references = sorted({ref.get("id", "") for ref in row.iter("footnoteId")})
        if any(ref not in notes for ref in references):
            raise ValueError("Unresolved footnote")
        payload = {
            "transaction_id": source,
            "revision": 1,
            "issuer": issuer,
            "owner_ids": owner_ids,
            "is_officer": True,
            "security": "common",
            "code": code,
            "acquisition": True,
            "market": "unknown",
            "transaction_date": field(row, "transactionDate/value"),
            "shares": field(row, "transactionAmounts/transactionShares/value"),
            "price": field(row, "transactionAmounts/transactionPricePerShare/value"),
            "currency": currency,
            "footnote": "\n".join(notes[ref] for ref in references),
        }
        tx = Transaction.model_validate(payload)
        if tx.transaction_date > published.date():
            raise ValueError("Transaction occurs after publication")
        record = {
            "source_id": source,
            "published_at": meta["published_at"],
            "captured_at": meta["captured_at"],
            "rights": meta["rights"],
            "archived_publication_proven": False,
            "payload_sha256": digest(payload),
            "payload": payload,
        }
        Record.model_validate(record)
        records.append(record)
    return {
        "schema_version": "sec-form4-import-v1",
        "accession": accession,
        "issuer_cik": issuer,
        "xml_sha256": hashlib.sha256(raw).hexdigest(),
        "records": records,
        "skipped": skipped,
        "derivative_rows_excluded": len(root.findall("derivativeTable/derivativeTransaction")),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml", type=Path, required=True)
    parser.add_argument("--metadata", required=True)
    args = parser.parse_args()
    try:
        with args.xml.open("rb") as handle:
            result = normalize(handle.read(MAX_BYTES + 1), read_json(args.metadata))
        print(canonical(result))
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError, expat.ExpatError):
        print(
            "Form 4 import rejected. Check the XML, reviewed metadata and filing times.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
