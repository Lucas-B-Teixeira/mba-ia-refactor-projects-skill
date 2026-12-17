from datetime import datetime, timezone


def utcnow():
    """UTC atual sem tzinfo, compatível com colunas DateTime ingênuas do SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
