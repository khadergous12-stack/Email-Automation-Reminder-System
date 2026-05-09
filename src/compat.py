"""
compat.py — Compatibility utilities for timezone handling.
Uses pytz when available, falls back to datetime.timezone.utc.
"""
import datetime

try:
    import pytz
    UTC = pytz.UTC
    def localize_utc(dt_obj):
        if dt_obj.tzinfo is None:
            return pytz.UTC.localize(dt_obj)
        return dt_obj
except ImportError:
    UTC = datetime.timezone.utc
    def localize_utc(dt_obj):
        if dt_obj.tzinfo is None:
            return dt_obj.replace(tzinfo=datetime.timezone.utc)
        return dt_obj
