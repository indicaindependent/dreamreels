from __future__ import annotations
import logging, logging.handlers
from .paths import LOG_DIR, ensure_dirs

def setup(name: str = "dreamreels") -> logging.Logger:
    ensure_dirs()
    log = logging.getLogger(name)
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    fh = logging.handlers.RotatingFileHandler(LOG_DIR / f"{name.rsplit('.', 1)[-1]}.log", maxBytes=2_000_000, backupCount=5)
    fh.setFormatter(fmt); log.addHandler(fh)
    if getattr(__import__('sys'), 'stderr', None) is not None:   # the windowed Windows exe has no console
        sh = logging.StreamHandler(); sh.setFormatter(fmt); log.addHandler(sh)
    return log


_crash_file = None
def install_crash_handlers(log: logging.Logger) -> None:
    """v3: anything that kills the app leaves a trace in the log folder: Python exceptions (main and worker
    threads) go to the log, and hard crashes (segfaults in Qt, mpv or the GPU driver) are dumped by faulthandler."""
    global _crash_file
    import faulthandler, sys, threading, platform
    try:
        _crash_file = open(LOG_DIR / "crash.log", "a", encoding="utf-8")
        _crash_file.write(f"\n=== start {__import__('datetime').datetime.now().isoformat(timespec='seconds')} "
                          f"{platform.platform()} python {platform.python_version()} ===\n"); _crash_file.flush()
        faulthandler.enable(file=_crash_file, all_threads=True)
    except Exception as e:
        log.warning("crash handler not installed: %s", e)
    def _hook(t, v, tb):
        log.critical("unhandled exception", exc_info=(t, v, tb))
    sys.excepthook = _hook
    threading.excepthook = lambda a: log.critical("unhandled exception in thread %s", a.thread.name if a.thread else "?", exc_info=(a.exc_type, a.exc_value, a.exc_traceback))

def bundle_logs(dest_dir=None):
    """v3: zip the log folder for sending back. Config is NOT included (it can hold API tokens)."""
    import zipfile, datetime, platform
    from pathlib import Path
    from .. import __version__
    dest_dir = Path(dest_dir) if dest_dir else (Path.home() / "Desktop" if (Path.home() / "Desktop").is_dir() else Path.home())
    out = dest_dir / f"DreamReels-logs-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("about.txt", f"DreamReels {__version__}\n{platform.platform()}\npython {platform.python_version()}\n")
        for p in sorted(LOG_DIR.glob("*")):
            if p.is_file(): z.write(p, p.name)
    return out
