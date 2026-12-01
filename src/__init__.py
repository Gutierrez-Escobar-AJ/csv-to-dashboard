"""
csv-to-dashboard: Zero-dependency CSV profiler and single-file HTML dashboard generator.
"""

from .builder import THEMES, build_dashboard_html, write_dashboard
from .profiler import profile_csv

__all__ = [
    "THEMES",
    "build_dashboard_html",
    "profile_csv",
    "write_dashboard",
]
