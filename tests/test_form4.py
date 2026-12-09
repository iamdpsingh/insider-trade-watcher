from datetime import UTC, datetime

import pytest

from insider_trade_watcher.boundary import execute
from insider_trade_watcher.form4 import normalize

NOW = datetime(2026, 1, 6, tzinfo=UTC)
XML = b"""<ownershipDocument><documentType>4</documentType><issuer><issuerCik>42</issuerCik></issuer>
<reportingOwner><reportingOwnerId><rptOwnerCik>12</rptOwnerCik></reportingOwnerId>
<reportingOwnerRelationship><isOfficer>1</isOfficer></reportingOwnerRelationship></reportingOwner>
<nonDerivativeTable><nonDerivativeTransaction>
<securityTitle><value>Common Stock</value></securityTitle>
<transactionDate><value>2026-01-02</value></transactionDate>
<transactionCoding><transactionCode>P</transactionCode></transactionCoding>
<transactionAmounts><transactionShares><value>10</value></transactionShares>
<transactionPricePerShare><value>12.34</value><footnoteId id="F1"/></transactionPricePerShare>
<transactionAcquiredDisposedCode><value>A</value></transactionAcquiredDisposedCode></transactionAmounts>
</nonDerivativeTransaction></nonDerivativeTable>
<footnotes><footnote id="F1">Weighted average disclosed.</footnote></footnotes></ownershipDocument>"""
META = {
    "accession": "0000000012-26-000001",
    "issuer_cik": "42",
    "reviewed_common_title": "Common Stock",
    "reviewed_currency": "USD",
    "rights": "synthetic",
    "published_at": "2026-01-03T10:00:00Z",
    "captured_at": "2026-01-04T10:00:00Z",
}


def test_normalized_filings_form_cluster():
    records = []
    for n in (12, 13):
        raw = XML.replace(b"<rptOwnerCik>12", f"<rptOwnerCik>{n}".encode())
        result = normalize(raw, {**META, "accession": f"{n:010}-26-000001"}, now=NOW)
        record = result["records"][0]
        assert record["payload"]["market"] == "unknown"
        assert record["payload"]["price"] == "12.34"
        assert record["payload"]["footnote"] == "Weighted average disclosed."
        records.append(record)
    request = {
        "schema_version": "mdp-request-v1",
        "dataset_id": "test",
        "as_of": "2026-01-05T00:00:00Z",
        "records": records,
        "options": {"currency": "USD", "minimum_officers": 2},
    }
    policy = {
        "schema_version": "mdp-policy-v1",
        "principal": "researcher",
        "permitted_sources": [r["source_id"] for r in records],
        "permitted_rights": ["synthetic"],
    }
    assert len(execute(request, policy, "researcher", now=NOW)["data"]["clusters"]) == 1
    request["options"]["include_private_or_unknown"] = False
    assert not execute(request, policy, "researcher", now=NOW)["data"]["clusters"]


@pytest.mark.parametrize(
    "edit",
    [
        lambda raw: raw.replace(b">4<", b">4/A<"),
        lambda raw: raw.replace(b'id="F1"/>', b'id="F2"/>'),
        lambda raw: raw.replace(b"<issuerCik>42</issuerCik>", b"<issuerCik>41</issuerCik>"),
        lambda raw: b'<!DOCTYPE ownershipDocument [<!ENTITY n "text">]>' + raw,
        lambda raw: raw.replace(b"<isOfficer>1", b"<isOfficer>unknown"),
        lambda raw: raw.replace(b"<value>12.34</value>", b"<value>NaN</value>"),
    ],
)
def test_reject_ambiguous_or_invalid_filing(edit):
    with pytest.raises(ValueError):
        normalize(edit(XML), META, now=NOW)


def test_rechecks_capture_and_rights():
    for change in ({"rights": "unknown"}, {"captured_at": "2026-01-09T00:00:00Z"}):
        with pytest.raises(ValueError):
            normalize(XML, {**META, **change}, now=NOW)


def test_joint_filers_are_excluded():
    start = XML.index(b"<reportingOwner>")
    end = XML.index(b"<nonDerivativeTable>")
    joint = XML[:end] + XML[start:end].replace(b">12<", b">13<") + XML[end:]
    result = normalize(joint, META, now=NOW)
    assert result["records"] == []
    assert result["skipped"][0]["reason"] == "JOINT_OWNERSHIP"
