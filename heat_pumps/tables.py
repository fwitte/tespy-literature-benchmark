"""Long format of reference values and results.

Reference data and model results are wide tables with the index (unit,
item), e.g. (1, "sc_out") with the columns T, p, h, x. For the comparison
both are stacked to one value per row with the index (table, unit, item,
quantity). Unit 0 holds the values of the whole plant.
"""
import pandas as pd

INDEX = ["table", "unit", "item", "quantity"]


def to_long(tables):
    """Stack wide tables {name: DataFrame} to a Series of values."""
    parts = []
    for name, table in tables.items():
        part = table.copy()
        part.index = part.index.set_names(["unit", "item"])
        part = part.melt(ignore_index=False, var_name="quantity", value_name="value")
        part = part.dropna(subset=["value"]).reset_index()
        part["table"] = name
        parts.append(part)
    return pd.concat(parts).set_index(INDEX).sort_index()["value"]
