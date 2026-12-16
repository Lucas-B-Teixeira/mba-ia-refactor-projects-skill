from datetime import datetime, timezone


def utcnow():
    """UTC atual sem tzinfo, compatível com as colunas DateTime ingênuas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
