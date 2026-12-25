"""The API's models use only what the next major release of Pydantic keeps."""

import subprocess
import sys

LOAD_MODELS = """
import warnings
import pydantic
warnings.simplefilter("error", pydantic.warnings.PydanticDeprecationWarning)
import folio_api.models
"""


def test_models_load_without_deprecated_arguments():
    # A new process, because the warnings appear only while the classes are built.
    loaded = subprocess.run([sys.executable, "-c", LOAD_MODELS], capture_output=True, text=True)
    assert loaded.returncode == 0, loaded.stderr
