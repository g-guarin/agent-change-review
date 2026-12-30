"""A record, someone else's tests and a person's signed decision for each change an AI agent proposes.
Author: Giovany Guarín Ramírez. Apache-2.0."""
from .review import ACCEPTABLE, CANNOT_TELL, NOT_ACCEPTABLE, close, decide, head, new_review, read_review, rules_for

__all__ = ["ACCEPTABLE", "CANNOT_TELL", "NOT_ACCEPTABLE", "close", "decide", "head", "new_review", "read_review", "rules_for"]
__version__ = "0.2.8"
