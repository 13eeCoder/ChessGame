import os
import sys


def resource_path(*parts: str) -> str:
    """
    Returns an absolute path to resource file/folder.
    Works in development and PyInstaller builds.
    """
    base_path = getattr(sys, "_MEIPASS", os.path.abspath(os.path.dirname(__file__)))
    return os.path.join(base_path, *parts)
