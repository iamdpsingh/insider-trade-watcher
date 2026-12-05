"""Revision-aware normalized officer purchases and disclosure-eligible cluster alerts."""

from datetime import timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field

from .boundary import Currency, Day, Identifier, Model, Nonnegative, Positive

PROJECT_ID = "MDP-02"


class Transaction(Model):
    transaction_id: Identifier
    revision: Annotated[int, Field(ge=1, le=1000)]
    issuer: Identifier
    owner_ids: Annotated[list[Identifier], Field(min_length=1, max_length=20)]
    is_officer: bool
    security: Literal["common", "other"]
    code: Annotated[str, Field(min_length=1, max_length=4)]
    acquisition: bool
    market: Literal["open", "private", "unknown"]
    transaction_date: Day
    shares: Positive
    price: Nonnegative
    currency: Currency
    footnote: Annotated[str, Field(max_length=4000)] = ""


class Options(Model):
    window_days: Annotated[int, Field(ge=1, le=90)] = 7
    minimum_officers: Annotated[int, Field(ge=2, le=20)] = 3
    minimum_value: Nonnegative = Decimal(0)
    include_private_or_unknown: bool = True
    currency: Currency


def payload_schema():
    return Transaction.model_json_schema()


def first_eligible(members, options, system):
    accumulated = []
    for t, s, _ in sorted(
        members,
        key=lambda member: (
            max(member[1].published_at, member[1].captured_at)
            if system
            else member[1].published_at,
            member[0].transaction_id,
        ),
    ):
        accumulated.append((t, s))
        if (
            len({x.owner_ids[0] for x, _ in accumulated}) >= options.minimum_officers
            and sum((x.shares * x.price for x, _ in accumulated), Decimal(0))
            >= options.minimum_value
        ):
            return max(s.published_at, s.captured_at) if system else s.published_at
    raise ValueError("Cluster threshold not reached")


def analyze(records, raw_options, as_of):
    options = Options.model_validate(raw_options)
    latest = {}
    for record in records:
        tx = Transaction.model_validate(record.payload)
        if tx.currency != options.currency or tx.transaction_date > min(
            as_of.date(), record.published_at.date()
        ):
            raise ValueError("Currency mismatch or transaction after disclosure")
        key = (tx.issuer, tx.transaction_id)
        prior = latest.get(key)
        if prior:
            previous, source = prior
            if previous.revision == tx.revision and record.payload_sha256 != source.payload_sha256:
                raise ValueError("Conflicting transaction revision")
            if (
                tx.revision > previous.revision
                and record.published_at < source.published_at
                or tx.revision < previous.revision
                and record.published_at > source.published_at
            ):
                raise ValueError("Revision availability order conflict")
            if tx.revision <= previous.revision:
                continue
        latest[key] = (tx, record)
    qualifying = []
    excluded = 0
    for tx, source in latest.values():
        if not (
            tx.is_officer
            and tx.security == "common"
            and tx.code == "P"
            and tx.acquisition
            and len(set(tx.owner_ids)) == 1
            and len(tx.owner_ids) == 1
            and tx.price > 0
            and (options.include_private_or_unknown or tx.market == "open")
        ):
            excluded += 1
            continue
        known = source.published_at
        # The boundary has already selected the knowledge mode. Report both evidence times;
        # first public eligibility and first system eligibility are distinct.
        qualifying.append((tx, source, known))
    clusters = []
    for issuer in sorted({t.issuer for t, _, _ in qualifying}):
        group = [r for r in qualifying if r[0].issuer == issuer]
        for end in sorted({t.transaction_date for t, _, _ in group}):
            start = end - timedelta(days=options.window_days - 1)
            members = [r for r in group if start <= r[0].transaction_date <= end]
            owners = sorted({t.owner_ids[0] for t, _, _ in members})
            total = sum((t.shares * t.price for t, _, _ in members), Decimal(0))
            if len(owners) < options.minimum_officers or total < options.minimum_value:
                continue

            clusters.append(
                {
                    "issuer": issuer,
                    "window_start": start,
                    "window_end": end,
                    "officers": owners,
                    "purchase_value": total,
                    "first_public_eligible_at": first_eligible(members, options, False),
                    "first_system_eligible_at": first_eligible(members, options, True),
                    "members": [
                        {
                            "transaction_id": t.transaction_id,
                            "revision": t.revision,
                            "source_id": s.source_id,
                            "market": t.market,
                            "value": t.shares * t.price,
                            "footnote": t.footnote,
                        }
                        for t, s, _ in members
                    ],
                }
            )
    return {
        "clusters": clusters,
        "qualifying_transactions": len(qualifying),
        "excluded_transactions": excluded,
        "currency": options.currency,
    }, [
        "Normalized owner/officer/security assertions require source-parser qualification; no purchase intent or return prediction.",
        "Code P includes private purchases; public eligibility does not establish system capture at that time.",
    ]
