"""Reading and writing the metrics layer: metric ids, series ids and their values."""
import json
from datetime import datetime
from typing import Collection, Dict, List, Optional, Union

import numpy as np
import pandas as pd
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Connection
from tqdm import tqdm

from sequel.tables.metrics import (metrics_table, series_invalid_periods_table,
                                   series_table, series_values_table)


def _key(labels: Dict[str, str]) -> str:
    """A label set in canonical form, so what postgres returns compares equal."""
    return json.dumps(labels, sort_keys=True)


def get_metric_id(conn: Connection, name: str) -> int:
    """The id of the metric called name, creating it if it isn't already stored."""
    m = metrics_table
    conn.execute(insert(m).on_conflict_do_nothing(index_elements=["name"]),
                 [{"name": name}])
    return conn.execute(sa.select(m.c.id).where(m.c.name == name)).scalar_one()


def get_series_ids(conn: Connection, metric_id: int,
                   labels: Collection[Dict[str, str]]) -> List[int]:
    """Series ids for each label set, in order, creating any not already stored."""
    s = series_table
    wanted = {_key(x): x for x in labels}
    if wanted:
        conn.execute(
            insert(s).on_conflict_do_nothing(index_elements=["metric_id", "labels"]),
            [{"metric_id": metric_id, "labels": x} for x in wanted.values()])
    ids = {_key(r["labels"]): r["id"] for r in conn.execute(
        sa.select(s.c.id, s.c.labels).where(s.c.metric_id == metric_id)).mappings()}
    return [ids[_key(x)] for x in labels]


def _get_matching_series(conn: Connection, metric_id: int,
                         labels: Optional[Dict[str, Union[str, List[str]]]],
                         ) -> Dict[int, Dict[str, str]]:
    """The series of a metric whose labels satisfy every filter, by id."""
    s = series_table
    query = sa.select(s.c.id, s.c.labels).where(s.c.metric_id == metric_id)
    for name, value in (labels or {}).items():
        wanted = value if isinstance(value, list) else [value]
        query = query.where(s.c.labels[name].astext.in_(wanted))
    return {r["id"]: r["labels"] for r in conn.execute(query).mappings()}


def _mask_invalid(conn: Connection, metric_id: int,
                  series: Dict[int, Dict[str, str]], df: pd.DataFrame) -> None:
    """Nulls, in place, whatever series_invalid_periods covers."""
    p = series_invalid_periods_table
    periods = conn.execute(
        sa.select(p.c.labels, p.c.start_time, p.c.end_time)
        .where(p.c.metric_id == metric_id)).mappings().all()
    for period in periods:
        # a period's labels are a subset the series has to carry, and no labels at
        # all matches every series of the metric
        covered = [id_ for id_, x in series.items()
                   if period["labels"] is None
                   or all(x.get(k) == v for k, v in period["labels"].items())]
        mask = df["series_id"].isin(covered)
        if period["start_time"] is not None:
            mask &= df["time"] >= period["start_time"]
        if period["end_time"] is not None:
            mask &= df["time"] < period["end_time"]
        df.loc[mask, "value"] = np.nan


def read_ts(conn: Connection, metric: str,
            labels: Optional[Dict[str, Union[str, List[str]]]] = None, *,
            start_time: Optional[datetime] = None,
            end_time: Optional[datetime] = None,
            mask_invalid: bool = True,
            chunksize: Optional[int] = None) -> pd.Series:
    """
    A metric's values, indexed by time and by the labels its series carry.

    A label filter takes a value on its own, or a list meaning the label may take
    any of them; a label left out is not filtered on. The window is half-open,
    [start_time, end_time), as series_invalid_periods' period is. mask_invalid is
    what applies those periods; turning it off gives the values as they were
    written, which is the only reason the raw value is kept rather than nulled on
    write. chunksize streams the values in chunks with a progress bar, and needs
    conn opened with stream_results=True -- without it the driver fetches the whole
    result before pandas splits it.

    >>> read_ts(conn, "INSTAGRAM_FOLLOWERS_CHANGE", {"username": ["gap", "ysl"]})
    time        username
    2026-07-27  gap          414.0
                ysl         2561.0
    """
    metric_id = conn.execute(
        sa.select(metrics_table.c.id)
        .where(metrics_table.c.name == metric)).scalar_one_or_none()
    empty = pd.Series(dtype=float, name=metric)
    if metric_id is None:
        return empty

    series = _get_matching_series(conn, metric_id, labels)
    if not series:
        return empty

    v = series_values_table
    filters = [v.c.series_id.in_(list(series))]
    if start_time is not None:
        filters.append(v.c.time >= start_time)
    if end_time is not None:
        filters.append(v.c.time < end_time)
    query = sa.select(v.c.series_id, v.c.time, v.c.value).where(*filters)
    if chunksize is None:
        df = pd.read_sql(query, conn)
    else:
        total = conn.execute(
            sa.select(sa.func.count()).select_from(v).where(*filters)).scalar()
        chunks = []
        with tqdm(total=total) as pbar:
            for chunk in pd.read_sql(query, conn, chunksize=chunksize):
                chunks.append(chunk)
                pbar.update(len(chunk))
        if not chunks:
            return empty
        df = pd.concat(chunks, ignore_index=True)
    if df.empty:
        return empty
    df["time"] = pd.to_datetime(df["time"])

    if mask_invalid:
        _mask_invalid(conn, metric_id, series, df)

    # one index level per label any matched series carries, so what comes back is
    # described by the labels rather than by an opaque series id
    names = sorted({name for x in series.values() for name in x})
    index = pd.MultiIndex.from_arrays(
        [df["time"]] + [df["series_id"].map({id_: x.get(name)
                                             for id_, x in series.items()})
                        for name in names],
        names=["time"] + names)
    return pd.Series(df["value"].to_numpy(dtype=float), index=index,
                     name=metric).sort_index()


def delete_series_values(conn: Connection, series_ids: Collection[int],
                         start_time: datetime, end_time: datetime) -> None:
    """Clears [start_time, end_time) for the given series, ahead of a rewrite."""
    if not series_ids:
        return
    v = series_values_table
    conn.execute(sa.delete(v).where(
        v.c.series_id.in_(list(series_ids)),
        v.c.time >= start_time,
        v.c.time < end_time))
