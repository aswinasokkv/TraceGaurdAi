import sys
import types
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _BACKEND_ROOT.parent

if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))
if (_REPO_ROOT / "core").exists() and str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

# When deployed with root="backend" (e.g. Vercel), "backend" isn't a parent package.
# Alias "backend" -> _BACKEND_ROOT and "backend.app" -> "app" so imports resolve cleanly.
if "backend" not in sys.modules:
    try:
        import backend  # noqa: F401
    except ImportError:
        _pkg = types.ModuleType("backend")
        _pkg.__path__ = [str(_BACKEND_ROOT)]
        sys.modules["backend"] = _pkg
        if "app" in sys.modules:
            sys.modules["backend.app"] = sys.modules["app"]
