"""Helper that imports plugins/ai-dlc/skills/ai-dlc/scripts/aidlc.py by file path (stdlib only)."""
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "scripts" / "aidlc.py"
MODULE_NAME = "aidlc_script"


def load_aidlc() -> ModuleType:
    """Return the aidlc script as a module, loading it once per process."""
    cached = sys.modules.get(MODULE_NAME)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(MODULE_NAME, SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    # Registered before execution: dataclasses look the module up in sys.modules.
    sys.modules[MODULE_NAME] = module
    spec.loader.exec_module(module)
    return module
