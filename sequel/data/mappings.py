"""
Reading and writing mappings, the one table holding every identifier another is
known by.
"""
import logging
from datetime import datetime
from typing import Collection, Dict, Optional, Tuple, Union

import pandas as pd
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.engine import Connection

from sequel.tables.mappings import mappings_table, protected_mappings_table

logger = logging.getLogger(__name__)

# What a caller hands over: the mappings leaving each identifier, grouped by the
# type they arrive at. An entry is either the value alone, where the mapping is
# undated, or (value, start_time, end_time) where the times are datetimes. An empty
# tuple says the identifier has none of that type, which is the only way to say a
# mapping has gone.
#
#     {
#         # a stock and the topics it owns, dated because a company owns a brand
#         # for a period -- an end of None means it still does
#         ("ORTHOGONAL_RESEARCH_STOCK_ID", "193155"): {
#             "ORTHOGONAL_RESEARCH_TOPIC_ID": (
#                 ("40", datetime(1997, 1, 1), None),
#                 ("42", datetime(2000, 6, 1), datetime(2023, 4, 23))),
#         },
#         # a topic and what it is known by, undated, so the values stand alone
#         ("ORTHOGONAL_RESEARCH_TOPIC_ID", "40"): {
#             "DOMAIN": ("bathandbodyworks.com", "bathandbodyworks.ca"),
#             "KEYWORD": ("Bath & Body Works",),
#             "ALIAS": (),
#         },
#     }
Mappings = Dict[Tuple[str, str], Dict[str, Tuple[Union[str, Tuple], ...]]]

# The same, with the values elided: which types to read for which identifier. What
# both functions really name is the scope a call concerns itself with -- the
# (identifier, to_type) pairs -- which write_mappings reads off its keys and
# get_mappings is given directly.
#
#     {("ORTHOGONAL_RESEARCH_TOPIC_ID", "40"): ("DOMAIN", "KEYWORD")}
Scope = Dict[Tuple[str, str], Tuple[str, ...]]


def _parts(entry) -> Tuple[str, Optional[datetime], Optional[datetime]]:
    """
    One entry as (value, start, end), with every flavour of absent as None.

    The times have to be datetimes rather than anything that could be read as one:
    a string carries a format and no timezone, and parsing it here would put the
    guessing somewhere no caller can see it. NaT and None both mean unbounded.
    """
    if isinstance(entry, tuple):
        if len(entry) != 3:
            raise ValueError(f"Error writing mappings; a dated entry is"
                             f" (value, start, end), got {entry!r}")
        value, start, end = entry
    elif isinstance(entry, (str, int)):
        value, start, end = entry, None, None
    else:
        # ("40", when, None) without the comma that makes it one entry iterates as
        # three, of which two are a datetime and a None
        raise TypeError(f"Error writing mappings; an entry is a value or"
                        f" (value, start, end), got {type(entry).__name__}"
                        f" {entry!r}")

    def time(t):
        if t is None:
            return None
        if not isinstance(t, datetime):
            raise TypeError(f"Error writing mappings; times must be datetimes,"
                            f" got {type(t).__name__} {t!r}")
        return None if pd.isna(t) else pd.Timestamp(t).to_pydatetime()

    return str(value), time(start), time(end)


def _get_protections(conn: Connection, subjects: Collection[Tuple[str, str]]
                     ) -> Tuple[set, set, set]:
    """
    The hand-maintained rules covering a set of identifiers, at all three levels.

    A rule widens as its columns are left out: no to_type covers every mapping the
    identifier has, a to_type without a to_value covers every mapping of that type,
    and both together cover one. Returned as identifiers, (identifier, type) pairs
    and (identifier, type, value) triples.
    """
    p = protected_mappings_table
    whole, by_type, by_value = set(), set(), set()
    subjects = list(subjects)
    # matched via two array parameters and unnest() rather than a literal tuple
    # IN-list: postgres parses `(a,b) IN ((v1,v2), ...)` as one OR term per row,
    # which blows its stack past a few thousand subjects (StatementTooComplex).
    # unnest() keeps the query to two array-typed parameters regardless of size
    from_types = sa.bindparam("from_types", [s for s, _ in subjects], type_=ARRAY(sa.String))
    from_values = sa.bindparam("from_values", [v for _, v in subjects], type_=ARRAY(sa.String))
    matched = sa.select(sa.func.unnest(from_types).label("from_type"),
                        sa.func.unnest(from_values).label("from_value"))
    for row in conn.execute(
            sa.select(p.c.from_type, p.c.from_value, p.c.to_type, p.c.to_value)
            .where(sa.tuple_(p.c.from_type, p.c.from_value).in_(matched))).mappings():
        subject = (row["from_type"], row["from_value"])
        if row["to_type"] is None:
            whole.add(subject)
        elif row["to_value"] is None:
            by_type.add((*subject, row["to_type"]))
        else:
            by_value.add((*subject, row["to_type"], row["to_value"]))
    return whole, by_type, by_value


def _log_protected(action: str, from_type: str, from_value: str, to_type: str,
                   to_value: str) -> None:
    """Says what a protection kept this call from doing, one mapping at a time."""
    logger.info(f"Not {action} protected {to_type} {to_value!r};"
                f" {from_type}={from_value}")


def _get_target(mappings: Mappings, whole: set, by_type: set, by_value: set
                ) -> Tuple[Dict, set]:
    """
    What a set of mappings asks for, less what is maintained by hand.

    Returns the rows to write keyed on their identity, and the (identifier,
    to_type) pairs they claim to be complete for. The scope is what makes an empty
    tuple mean something: the pair is claimed even though it holds nothing, so
    whatever is stored under it can be removed.
    """
    target, scope = {}, set()

    for (from_type, from_value), by_to_type in mappings.items():
        from_value = str(from_value)
        for to_type, entries in by_to_type.items():
            # a rule over the whole identifier, or over the whole type, takes the
            # type out of scope altogether: nothing of it is written or removed
            if ((from_type, from_value) in whole
                    or (from_type, from_value, to_type) in by_type):
                for entry in entries:
                    _log_protected("writing", from_type, from_value, to_type,
                                   _parts(entry)[0])
                continue
            scope.add((from_type, from_value, to_type))
            for entry in entries:
                to_value, start, end = _parts(entry)
                if (from_type, from_value, to_type, to_value) in by_value:
                    _log_protected("writing", from_type, from_value, to_type,
                                   to_value)
                    continue
                target[(from_type, from_value, to_type, to_value, start, end)] = {
                    "from_type": from_type, "from_value": from_value,
                    "to_type": to_type, "to_value": to_value,
                    "start_time": start, "end_time": end}
    return target, scope


def get_mappings(conn: Connection, scope: Scope) -> Mappings:
    """
    The mappings leaving each identifier, of the types asked for.

    Given and returned in the shapes write_mappings uses, so what comes back can be
    changed and handed straight to it. A type with nothing stored comes back empty
    rather than absent, which is both the truthful answer and what makes that round
    trip safe -- an omitted type would keep whatever it had.

    >>> get_mappings(conn, {("ORTHOGONAL_RESEARCH_TOPIC_ID", "40"):
    ...                     ("DOMAIN", "ALIAS")})
    {("ORTHOGONAL_RESEARCH_TOPIC_ID", "40"): {"DOMAIN": ("bathandbodyworks.com",),
                                              "ALIAS": ()}}
    """
    if not scope:
        return {}

    mappings = {(from_type, str(from_value)): {to_type: [] for to_type in to_types}
                for (from_type, from_value), to_types in scope.items()}

    m = mappings_table
    # matched via three array parameters and unnest() rather than a literal tuple
    # IN-list, same reason as _get_protections above: postgres parses one OR term
    # per row and blows its stack past a few thousand of them
    wanted = [(from_type, str(from_value), to_type)
              for (from_type, from_value), to_types in scope.items()
              for to_type in to_types]
    matched = sa.select(
        sa.func.unnest(sa.bindparam("from_types", [x[0] for x in wanted],
                                    type_=ARRAY(sa.String))).label("from_type"),
        sa.func.unnest(sa.bindparam("from_values", [x[1] for x in wanted],
                                    type_=ARRAY(sa.String))).label("from_value"),
        sa.func.unnest(sa.bindparam("to_types", [x[2] for x in wanted],
                                    type_=ARRAY(sa.String))).label("to_type"))
    for r in conn.execute(
            sa.select(m.c.from_type, m.c.from_value, m.c.to_type, m.c.to_value,
                      m.c.start_time, m.c.end_time)
            .where(sa.tuple_(m.c.from_type, m.c.from_value,
                             m.c.to_type).in_(matched))
            .order_by(m.c.from_value, m.c.to_type, m.c.to_value)).mappings():
        entry = (r["to_value"] if r["start_time"] is None and r["end_time"] is None
                 else (r["to_value"], r["start_time"], r["end_time"]))
        mappings[(r["from_type"], r["from_value"])][r["to_type"]].append(entry)

    return {subject: {to_type: tuple(entries)
                      for to_type, entries in by_to_type.items()}
            for subject, by_to_type in mappings.items()}


def write_mappings(conn: Connection, mappings: Mappings, replace: bool = True
                   ) -> Tuple[int, int, int]:
    """
    Writes the mappings a caller has found.

    Each (identifier, to_type) named is a claim about what that identifier's
    mappings of that type now are. With `replace`, the claim is enforced: anything
    stored under that pair and absent from its list is deleted, so an empty list is
    how a caller says a mapping has gone. Without it the mappings are added and
    nothing is removed.

    Nothing outside the pairs named is touched either way, which is what keeps one
    writer from clearing another's rows -- a loader that owns a topic's keywords
    names KEYWORD and leaves its domains alone. The corollary is that a type left
    unnamed keeps whatever it had, so a loader that owns a type has to name it
    every run, empty or not, or the rows it no longer finds will outlive it.

    A row present on both sides is left untouched and keeps its id, so ids are
    stable across re-runs and the two sides are disjoint by construction -- the
    unique constraint cannot fire whichever order the delete and insert run in.

    Hand-maintained mappings are kept out of both sides, so they are neither
    rewritten nor removed and nothing is attempted against them -- row level
    security would refuse it anyway, silently in the case of a delete. Each one is
    logged as it is passed over, whether it was going to be written or removed.

    Returns (inserted, removed, unchanged) -- the last being the mappings asked
    for that were already stored, which keep the ids they had.
    """
    if not mappings:
        return 0, 0, 0

    subjects = {(from_type, str(from_value)) for from_type, from_value in mappings}
    whole, by_type, by_value = _get_protections(conn, subjects)
    target, scope = _get_target(mappings, whole, by_type, by_value)

    m = mappings_table
    inserted = removed = 0
    current = {}

    if scope:
        scope = list(scope)
        # matched via three array parameters and unnest() rather than a literal
        # tuple IN-list, same reason as _get_protections above
        from_types = sa.bindparam(
            "from_types", [x[0] for x in scope], type_=ARRAY(sa.String))
        from_values = sa.bindparam(
            "from_values", [x[1] for x in scope], type_=ARRAY(sa.String))
        to_types = sa.bindparam(
            "to_types", [x[2] for x in scope], type_=ARRAY(sa.String))
        matched = sa.select(sa.func.unnest(from_types).label("from_type"),
                            sa.func.unnest(from_values).label("from_value"),
                            sa.func.unnest(to_types).label("to_type"))
        for r in conn.execute(
                sa.select(m.c.id, m.c.from_type, m.c.from_value, m.c.to_type,
                          m.c.to_value, m.c.start_time, m.c.end_time)
                .where(sa.tuple_(m.c.from_type, m.c.from_value,
                                 m.c.to_type).in_(matched))).mappings():
            identity = (r["from_type"], r["from_value"], r["to_type"],
                        r["to_value"], r["start_time"], r["end_time"])
            # a protected row is kept out of the diff below rather than deleted
            # through it, so nothing is attempted against it. With `replace` it
            # would otherwise have gone, which is worth saying
            if identity[:4] in by_value:
                if replace and identity not in target:
                    _log_protected("removing", *identity[:4])
            else:
                current[identity] = r["id"]

    # what is stored is read either way, so that a mapping already there is left
    # where it is rather than counted as written. Only the removal is `replace`'s
    rows = [row for identity, row in target.items() if identity not in current]
    # asked for and already there: nothing is done to these, and they keep the ids
    # they had. Worth counting, since a run that changes little should say so
    unchanged = len(target) - len(rows)
    if replace:
        stale = [id_ for identity, id_ in current.items() if identity not in target]
        if stale:
            conn.execute(sa.delete(m).where(m.c.id.in_(stale)))
            removed = len(stale)

    if rows:
        # the two sides are disjoint by construction, so the unique constraint
        # cannot fire whichever order the delete and insert run in
        conn.execute(sa.insert(m), rows)
        inserted = len(rows)

    return inserted, removed, unchanged
