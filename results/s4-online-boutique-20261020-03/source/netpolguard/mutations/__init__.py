"""Versioned, spec-derived mutation fixtures; never a source of planner input labels."""

from .corpus import build_corpus, verify_corpus, write_corpus

__all__ = ['build_corpus', 'verify_corpus', 'write_corpus']
