"""Catalog tooling; importing this package never reads or writes source files."""

from importlib.metadata import version

__version__ = version("mandart-catalog")
