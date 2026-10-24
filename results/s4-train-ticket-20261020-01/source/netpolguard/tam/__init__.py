"""Offline TAM loading and validation; no Kubernetes API access."""

from .validation import Issue, TamInputError, load_tam, validate_tam

__all__ = ["Issue", "TamInputError", "load_tam", "validate_tam"]
