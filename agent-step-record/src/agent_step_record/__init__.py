"""Was each step of an agent allowed, and does the record match what really changed? Author: Giovany Guarín Ramírez. Apache-2.0."""
from .record import BadPolicy, BadRecord, Result, check, check_policy, check_record, load_json, snapshot

__all__ = ["BadPolicy", "BadRecord", "Result", "check", "check_policy", "check_record", "load_json", "snapshot"]
__version__ = "0.2.2"
