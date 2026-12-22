"""Labels and row names shared by the case reports and the website."""

KINDS = {"network": "Network", "component": "Components", "connection": "Connections"}


def short_names(rows):
    """Row names without the table name, unless that makes two names equal."""
    names = [" ".join(v for v in list(r["key"].values())[1:] if v != "0") for r in rows]
    if len(set(names)) == len(names) and all(names):
        return names
    return [r["name"] for r in rows]

