"""Loader and AirCover comparable-home search for the 450 Lisbon open listings."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from rescue_crew.models import ComparableHomeResult, GuestTicket, ListingStatus, OpenListing
from rescue_crew.rules import evaluate_comparable_listing, neighborhood_distance_tier

DEFAULT_LISTINGS_CSV = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "airbnb_lisbon_open_listings_2026-11-16.csv"
)


@dataclass(frozen=True)
class RankedComparableListing:
    """A qualifying comparable open listing paired with its evaluation and proximity tier."""

    listing: OpenListing
    evaluation: ComparableHomeResult
    neighborhood_tier: int  # 0 = same, 1 = neighbouring, 2 = other Lisbon district


def _parse_bool(value: str) -> bool:
    return value.strip().lower() == "true"


def _parse_optional_decimal(value: str) -> Decimal | None:
    cleaned = value.strip()
    if not cleaned:
        return None
    return Decimal(cleaned).quantize(Decimal("0.01"))


def load_open_listings(csv_path: Path = DEFAULT_LISTINGS_CSV) -> list[OpenListing]:
    """Load all 450 open Lisbon listings from the 12-column incident export."""
    listings: list[OpenListing] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            listings.append(
                OpenListing(
                    listing_id=row["listing_id"].strip(),
                    host_id=row["host_id"].strip(),
                    neighborhood=row["neighborhood"].strip(),
                    bedrooms=int(row["bedrooms"]),
                    max_guests=int(row["max_guests"]),
                    title=row["title"].strip(),
                    nightly_price=Decimal(row["nightly_price"].strip()).quantize(Decimal("0.01")),
                    available_from=date.fromisoformat(row["available_from"].strip()),
                    available_to=date.fromisoformat(row["available_to"].strip()),
                    status=ListingStatus(row["status"].strip().lower()),
                    instant_book=_parse_bool(row["instant_book"]),
                    rating=_parse_optional_decimal(row["rating"]),
                )
            )
    return listings


def find_comparable_listings(
    ticket: GuestTicket,
    listings: list[OpenListing],
    max_results: int = 10,
) -> list[RankedComparableListing]:
    """Return qualifying open listings ranked by AirCover preference rules.

    Every returned listing passes all 5 mandatory AirCover comparable-home tests
    (valid open listing ID, full date coverage, max_guests, bedrooms, status == available,
    and nightly_price <= 1.20 * ticket.nightly_price).

    Ranking prefers same Lisbon neighborhood, then neighbouring Lisbon neighborhoods,
    then other Lisbon districts, breaking ties by lowest AirCover uplift, highest rating,
    instant_book, and listing_id.
    """
    matches: list[RankedComparableListing] = []
    for listing in listings:
        evaluation = evaluate_comparable_listing(ticket, listing)
        if not evaluation.is_comparable:
            continue
        tier = neighborhood_distance_tier(ticket.neighborhood, listing.neighborhood)
        matches.append(
            RankedComparableListing(
                listing=listing,
                evaluation=evaluation,
                neighborhood_tier=tier,
            )
        )

    matches.sort(
        key=lambda item: (
            item.neighborhood_tier,
            item.evaluation.estimated_uplift,
            -(item.listing.rating if item.listing.rating is not None else Decimal("0.00")),
            0 if item.listing.instant_book else 1,
            item.listing.listing_id,
        )
    )
    return matches[:max_results] if max_results > 0 else matches
