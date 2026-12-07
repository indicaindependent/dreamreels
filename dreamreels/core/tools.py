"""Locate external tools. yt-dlp rots fast; prefer the NEWEST copy on the machine (user-space refreshes in
~/bin or ~/.local/bin beat a stale distro binary), measured by running --version, never by path order."""
from __future__ import annotations
import os, re, shutil, subprocess, sys
from functools import lru_cache
from pathlib import Path





