from contextlib import nullcontext
from datetime import datetime
from unittest.mock import MagicMock

import pytest
import sqlalchemy as sa

from sequel.data.mappings import write_mappings

STOCK = "ORTHOGONAL_RESEARCH_STOCK_ID"
TOPIC = "ORTHOGONAL_RESEARCH_TOPIC_ID"


def _protection(from_value, to_type=None, to_value=None, from_type=TOPIC):
    """A row of protected_mappings, as the read below hands it over."""
    return {"from_type": from_type, "from_value": from_value,
            "to_type": to_type, "to_value": to_value}


def _stored(id_, from_value, to_type, to_value, start=None, end=None,
            from_type=TOPIC):
    """A row of mappings, as the read below hands it over."""
    return {"id": id_, "from_type": from_type, "from_value": from_value,
            "to_type": to_type, "to_value": to_value,
            "start_time": start, "end_time": end}


def _conn(protections=(), stored=()):
    """
    A connection answering the two reads write_mappings makes: the protections
    first and the rows already stored second, which is the order it reads them in.
    """
    conn = MagicMock()
    conn.execute.return_value.mappings.side_effect = [list(protections),
                                                      list(stored)]
    return conn


def _executed(conn):
    """The values inserted and the ids deleted, off the statements it was given."""
    inserted, deleted = [], []
    for call in conn.execute.call_args_list:
        statement = call.args[0]
        if isinstance(statement, sa.Insert):
            # the rows are the second argument, not part of the statement
            inserted = sorted(row["to_value"] for row in call.args[1])
        elif isinstance(statement, sa.Delete):
            deleted = sorted(next(iter(statement.compile().params.values())))
    return {"inserted": inserted, "deleted": deleted}


@pytest.mark.parametrize(
    ["mappings", "replace", "protections", "stored", "expected"],
    [
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.com",)}}, True, [], [],
            {"returned": (1, 0, 0), "inserted": ["gap.com"], "deleted": []},
            id="a mapping that is not stored is written"
        ),
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.com",)}}, True, [],
            [_stored(1, "40", "DOMAIN", "gap.com")],
            {"returned": (0, 0, 1), "inserted": [], "deleted": []},
            id="a mapping already stored is left alone, keeping its id"
        ),
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.co.uk",)}}, True, [],
            [_stored(1, "40", "DOMAIN", "gap.com")],
            {"returned": (1, 1, 0), "inserted": ["gap.co.uk"], "deleted": [1]},
            id="a mapping that has changed is removed and rewritten"
        ),
        # the case an empty tuple exists for: the type is claimed although it holds
        # nothing, so what is stored under it goes
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ()}}, True, [],
            [_stored(1, "40", "DOMAIN", "gap.com")],
            {"returned": (0, 1, 0), "inserted": [], "deleted": [1]},
            id="an empty tuple removes what is stored"
        ),
        pytest.param(
            {(STOCK, "1"): {TOPIC: (("40", datetime(1997, 1, 1), None),)}}, True, [],
            [_stored(1, "1", TOPIC, "40", datetime(1997, 1, 1), None, from_type=STOCK)],
            {"returned": (0, 0, 1), "inserted": [], "deleted": []},
            id="a dated mapping matches on its period too"
        ),
        pytest.param(
            {(STOCK, "1"): {TOPIC: (("40", datetime(1997, 1, 1), None),)}}, True, [],
            [_stored(1, "1", TOPIC, "40", None, None, from_type=STOCK)],
            {"returned": (1, 1, 0), "inserted": ["40"], "deleted": [1]},
            id="the same mapping over a different period is a different row"
        ),
        # ── the three levels a protection covers ──────────────────────────────
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.com",), "KEYWORD": ("Gap",)}}, True,
            [_protection("40")], [],
            {"returned": (0, 0, 0), "inserted": [], "deleted": []},
            id="a rule over the identifier keeps every type out"
        ),
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.com",), "KEYWORD": ("Gap",)}}, True,
            [_protection("40", "DOMAIN")], [],
            {"returned": (1, 0, 0), "inserted": ["Gap"], "deleted": []},
            id="a rule over one type leaves the others writable"
        ),
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.com", "gap.co.uk")}}, True,
            [_protection("40", "DOMAIN", "gap.com")], [],
            {"returned": (1, 0, 0), "inserted": ["gap.co.uk"], "deleted": []},
            id="a rule over one value leaves its siblings writable"
        ),
        # the row is stored and absent from what the caller found, so it would have
        # gone with the sibling that replaced it -- the empty deleted list is what
        # says the protection held
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.co.uk",)}}, True,
            [_protection("40", "DOMAIN", "gap.com")],
            [_stored(1, "40", "DOMAIN", "gap.com")],
            {"returned": (1, 0, 0), "inserted": ["gap.co.uk"], "deleted": []},
            id="a protected row that would have been removed is kept"
        ),
        # the rows stored under a protected type survive an empty tuple, since the
        # type is never claimed and so never read
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ()}}, True,
            [_protection("40", "DOMAIN")], [],
            {"returned": (0, 0, 0), "inserted": [], "deleted": []},
            id="an empty tuple cannot clear a protected type"
        ),
        # ── without replace, nothing is ever removed ──────────────────────────
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ("gap.co.uk",)}}, False, [],
            [_stored(1, "40", "DOMAIN", "gap.com")],
            {"returned": (1, 0, 0), "inserted": ["gap.co.uk"], "deleted": []},
            id="what is stored is kept, whatever the caller found"
        ),
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": ()}}, False, [],
            [_stored(1, "40", "DOMAIN", "gap.com")],
            {"returned": (0, 0, 0), "inserted": [], "deleted": []},
            id="an empty tuple removes nothing"
        ),
        # ── an entry that is neither a value nor (value, start, end) ──────────
        pytest.param(
            {(TOPIC, "40"): {"DOMAIN": (("gap.com", "1997-01-01", None),)}}, True,
            [], [],
            TypeError("must be datetimes"),
            id="a time as a string is refused"
        ),
        pytest.param(
            {(TOPIC, "40"): {TOPIC: (("40", datetime(1997, 1, 1)),)}}, True, [], [],
            ValueError("dated entry is"),
            id="a two part entry is a missing time"
        ),
        # the entries are a tuple, so a dated entry written without the comma that
        # encloses it iterates as three -- a value, a datetime and a None
        pytest.param(
            {(TOPIC, "40"): {TOPIC: ("40", datetime(1997, 1, 1), None)}}, True, [], [],
            TypeError("an entry is a value"),
            id="a dated entry missing its enclosing comma"
        ),
        pytest.param(
            {}, True, [], [],
            {"returned": (0, 0, 0), "inserted": [], "deleted": []},
            id="nothing given, nothing done"
        ),
    ]
)
def test_write_mappings(mappings, replace, protections, stored, expected):
    conn = _conn(protections, stored)
    error = False

    ctx = nullcontext()
    if isinstance(expected, Exception):
        error = True
        ctx = pytest.raises(type(expected), match=str(expected))

    with ctx:
        returned = write_mappings(conn, mappings, replace=replace)
    if not error:
        assert {"returned": returned, **_executed(conn)} == expected
