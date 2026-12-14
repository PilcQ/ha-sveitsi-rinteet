import importlib.util

import pytest

if importlib.util.find_spec("pytest_homeassistant_custom_component"):
    pytest_plugins = "pytest_homeassistant_custom_component"
