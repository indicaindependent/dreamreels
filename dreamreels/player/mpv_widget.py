"""
Embedded mpv render object for DreamReels (v1 technique, proven on GNOME Wayland + Intel UHD 770).
Renders libmpv INTO the QML scene via QQuickFramebufferObject + the mpv render API,
so video and QML controls share ONE window (fixes the black-screen / two-window bug
under mutter/Wayland). Industry-standard Qt+mpv integration.
"""
from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtQuick import QQuickFramebufferObject
import os, sys, logging
if sys.platform == "win32":   # python-mpv loads mpv-2.dll / libmpv-2.dll via PATH; put the bundle and exe folders first
    for _d in (getattr(sys, "_MEIPASS", None), os.path.dirname(sys.executable)):
        if _d and os.path.isdir(_d):
            os.environ["PATH"] = _d + os.pathsep + os.environ.get("PATH", "")
            try: os.add_dll_directory(_d)
            except (AttributeError, OSError): pass
try:
    import mpv
except (OSError, ImportError) as _e:   # surfaced by player/run.py as a toast instead of a crash
    mpv = None; MPV_IMPORT_ERROR = str(_e)
else:
    MPV_IMPORT_ERROR = ""
log = logging.getLogger("dreamreels.player")


def _get_proc_address(_, name):
    # Resolve GL function pointers for libmpv's OpenGL render backend
    from PySide6.QtGui import QOpenGLContext
    ctx = QOpenGLContext.currentContext()
    if ctx is None:
        return 0
    # bytes -> address int
    if isinstance(name, bytes):
        name = name.decode("utf-8")
    return int(ctx.getProcAddress(name.encode("utf-8")))


import os as _os, sys as _sys
_LITE = _os.environ.get("DREAMREELS_VIDEO_PROFILE", "lite" if _sys.platform == "win32" else "tv") != "tv"

def _mpv_log(level, prefix, text):
    try: log.log(40 if level in ("fatal", "error") else 30, "mpv[%s] %s", prefix, str(text).rstrip())
    except Exception: pass

class MpvRenderer(QQuickFramebufferObject.Renderer):
    def __init__(self, obj):
        super().__init__()
        self._obj = obj
        self._ctx = None

    def createFramebufferObject(self, size):
        # (re)create the render context once we have a GL context
        if self._ctx is None:
            try:
                self._ctx = mpv.MpvRenderContext(
                    self._obj.mpv,
                    "opengl",
                    opengl_init_params={"get_proc_address": mpv.MpvGlGetProcAddressFn(_get_proc_address)},
                )
                self._ctx.update_cb = self._obj.on_update
                log.info("mpv render context created (%dx%d)", size.width(), size.height())
            except Exception as e:
                log.error("mpv render context FAILED: %s - video will not draw", e)
        return super().createFramebufferObject(size)

    def render(self):
        if self._ctx is None:
            return
        fbo = self.framebufferObject()
        self._ctx.render(
            flip_y=True,
            opengl_fbo={"w": fbo.width(), "h": fbo.height(), "fbo": fbo.handle()},
        )


class MpvObject(QQuickFramebufferObject):
    onUpdate = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMirrorVertically(True)
        # the actual mpv player — vo=libmpv so it renders through our FBO, not its own window
        from ..core.tools import ytdlp_path
        _yt = None   # v3: YouTube removed; mpv never runs yt-dlp
        self.mpv = mpv.MPV(
            vo="libmpv",
            hwdec="auto-safe",
            ytdl=bool(_yt),  # YouTube lane: mpv resolves via the NEWEST yt-dlp on the machine (stale binaries 403)
            **({"script_opts": f"ytdl_hook-ytdl_path={_yt}"} if _yt else {}),
            user_agent="DreamReels/2.1 (+github.com/indicaindependent/dreamreels)",
            keep_open="no",
            cache="yes",
            demuxer_max_bytes=("64MiB" if _LITE else "150MiB"),
            log_handler=_mpv_log, loglevel="warn",   # v3: libmpv warnings and errors land in player.log
            input_default_bindings=False,
            osc=False,
        )
        # Sep-2026 playback tuning for an Intel iGPU under the libmpv render API. Each option is applied on its
        # own and logged, so an option this libmpv build rejects is a log line, never a dead player.
        tuned = {
            "hwdec": "auto-safe",                 # VA-API on Intel (iHD); measured live as hwdec-current in the observatory
            "hwdec-codecs": "all",                # let AV1/VP9/HEVC/H.264 all take the hardware path
            "vd-lavc-dr": "yes",                  # direct rendering into GPU-visible buffers
            "scale": "ewa_lanczossharp",          # high-quality upscaler for 480p/576p public-domain film
            "cscale": "ewa_lanczossharp",
            "dscale": "mitchell",
            "deband": "yes",                      # old telecine/VHS-era masters band badly
            "deband-iterations": "2",
            "dither-depth": "auto",
            "video-sync": "display-resample",     # lock to the TV refresh, resample audio
            "interpolation": "yes",
            "tscale": "oversample",               # cheap, artefact-free frame timing (no soap-opera blend)
            "demuxer-readahead-secs": "90",
            "cache-secs": "120",
            "stream-buffer-size": "4MiB",
            "audio-channels": "auto-safe",
            "audio-pitch-correction": "yes",
            "ytdl-format": "bestvideo[height<=2160]+bestaudio/best",
            "ytdl-raw-options": "js-runtimes=node",   # Phase D: same runtime fix as core.tools.yt_direct_url
            "background": "color",                    # transparent visualizer output over black, never the checkerboard tiles
            "background-color": "#000000",
        }
        if _LITE:   # v3: Windows desktop profile. The TV profile's scalers, interpolation and display-resample
            # are GPU-heavy and lock timing to the display; on a desktop they cost the most and help the least.
            tuned.update({"scale": "spline36", "cscale": "bilinear", "dscale": "bilinear", "deband": "no",
                          "video-sync": "audio", "interpolation": "no", "demuxer-readahead-secs": "20", "cache-secs": "30"})
            tuned.pop("tscale", None)
        log.info("mpv profile: %s", "lite (desktop)" if _LITE else "tv")
        applied, rejected = [], []
        for k, v in tuned.items():
            try: self.mpv[k] = v; applied.append(k)
            except Exception as e: rejected.append(f"{k}={v} ({e.__class__.__name__})")
        log.info("mpv tuning applied: %s", ", ".join(applied))
        if rejected: log.warning("mpv tuning REJECTED by this libmpv: %s", "; ".join(rejected))
        self.onUpdate.connect(self.update, Qt.QueuedConnection)
        log.info("libmpv %s ready (vo=libmpv, ytdl=%s)", getattr(mpv, "MPV_VERSION", "?"), bool(_yt))
        @self.mpv.event_callback("end-file")
        def _end(ev):
            try: d = ev.as_dict() if hasattr(ev, "as_dict") else {}
            except Exception: d = {}
            log.info("mpv end-file: %s", {k: (v.decode() if isinstance(v, bytes) else v) for k, v in (d.get("event") or d).items()} if isinstance(d, dict) else d)
        @self.mpv.event_callback("file-loaded")
        def _loaded(ev): log.info("mpv file-loaded")
        @self.mpv.property_observer("video-format")
        def _vf(_n, v): log.info("mpv video-format -> %s", v)

    def on_update(self, ctx=None):
        # called from mpv's render thread -> hop to GUI thread to schedule a repaint
        self.onUpdate.emit()

    def createRenderer(self):
        return MpvRenderer(self)
