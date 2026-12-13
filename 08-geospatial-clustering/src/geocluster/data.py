"""US airports (3,375) from the vega_datasets package (bundled locally; no download needed)."""

from __future__ import annotations

import pandas as pd


def load_airports() -> pd.DataFrame:
    from vega_datasets import data

    df = data.airports()
    df = df[df["country"] != "Thailand"].copy()  # one stray foreign record in the source
    df["state"] = df["state"].fillna(df["country"])
    df["region"] = "Contiguous US"
    df.loc[df["state"] == "AK", "region"] = "Alaska"
    df.loc[df["state"] == "HI", "region"] = "Hawaii"
    df.loc[~df["state"].str.fullmatch(r"[A-Z]{2}") | df["state"].isin(["PR", "VI", "GU", "AS", "MP"]), "region"] = (
        "Territories & Pacific"
    )
    return df.reset_index(drop=True)
