"""
LiveKit Voice Interruption Handler

This module provides intelligent filler word filtering for LiveKit voice agents.
It distinguishes between meaningful user interruptions and irrelevant filler sounds
(like "uh", "umm", "hmm") to ensure seamless, natural dialogue.
"""

from .handler import InterruptHandler
from .config import InterruptHandlerConfig

__all__ = ["InterruptHandler", "InterruptHandlerConfig"]
__version__ = "1.0.0"

