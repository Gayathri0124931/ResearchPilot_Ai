"""What every agent shares during one research run."""

import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from backend.llm.base import Brain
from backend.services.library import Library
from backend.services.verifier import Verifier
from backend.tools.web_search import SearchProvider


def ignore_progress(agent: str, message: str) -> None:
    """Used when nobody is watching the run."""


@dataclass
class RunContext:
    brain: Brain
    library: Library
    search: SearchProvider
    verifier: Verifier
    report_progress: Callable[[str, str], None] = ignore_progress
    lock: threading.Lock = field(default_factory=threading.Lock)
    search_credits: int = 0
    quotes_rejected: int = 0
    sentences_replaced: int = 0
