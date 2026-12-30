"""CORE-17: look slowly at quiet cameras and wake them before someone arrives."""

from .policy import Pace, PaceConfig, Pacer

__all__ = ["Pace", "PaceConfig", "Pacer"]
