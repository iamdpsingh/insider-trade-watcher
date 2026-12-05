import copy
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from av_insider_trade_watcher.boundary import digest, execute


def calculate(sample, policy):
    for record in sample["records"]:
        record["payload_sha256"] = digest(record["payload"])
    return execute(sample, policy, "researcher", now=datetime(2026, 12, 5, 12, tzinfo=UTC))["data"]


def test_count_officers_not_rows_and_exact_value(sample, policy):
    d = calculate(sample, policy)
    cluster = d["clusters"][0]
    assert cluster["officers"] == ["A", "B", "C"]
    assert Decimal(cluster["purchase_value"]) == 100
    assert len(cluster["members"]) == 4


def test_amendment_excludes_superseded_purchase_and_old_view_stable(sample, policy):
    before = calculate(sample, policy)
    revised = copy.deepcopy(sample["records"][-1])
    revised["source_id"] = "amendment"
    revised["published_at"] = revised["captured_at"] = "2026-11-15T00:00:00Z"
    revised["payload"].update(revision=2, code="A")
    sample["records"].append(revised)
    policy["permitted_sources"].append("amendment")
    assert calculate(sample, policy)["clusters"] == []
    sample["as_of"] = "2026-11-10T00:00:00Z"
    assert calculate(sample, policy) == before


@pytest.mark.parametrize(
    "field,value",
    [("is_officer", False), ("code", "A"), ("owner_ids", ["C", "JOINT"]), ("security", "other")],
)
def test_nonpurchase_joint_and_nonofficer_cannot_trigger(sample, policy, field, value):
    sample["records"][-1]["payload"][field] = value
    assert calculate(sample, policy)["clusters"] == []


def test_duplicate_transaction_not_counted_twice(sample, policy):
    duplicate = copy.deepcopy(sample["records"][-1])
    duplicate["source_id"] = "duplicate"
    sample["records"].append(duplicate)
    policy["permitted_sources"].append("duplicate")
    assert len(calculate(sample, policy)["clusters"][0]["members"]) == 4


def test_conflicting_same_revision_rejected(sample, policy):
    duplicate = copy.deepcopy(sample["records"][-1])
    duplicate["source_id"] = "conflict"
    duplicate["payload"]["price"] = "99"
    sample["records"].append(duplicate)
    policy["permitted_sources"].append("conflict")
    with pytest.raises(ValueError):
        calculate(sample, policy)


def test_private_purchase_does_not_become_open_market(sample, policy):
    sample["records"][-1]["payload"]["market"] = "private"
    sample["options"]["include_private_or_unknown"] = False
    assert calculate(sample, policy)["clusters"] == []
