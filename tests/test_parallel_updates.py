"""Every platform limits how many entity updates and actions run at once."""

import importlib

import pytest

READ_ONLY = ["binary_sensor", "sensor"]
ACTIONS = ["button", "fan", "number", "select", "switch"]


@pytest.mark.parametrize("platform", READ_ONLY)
def test_read_only_platforms_leave_polling_to_the_coordinator(platform: str) -> None:
    module = importlib.import_module(f"custom_components.brink_ventilation.{platform}")
    assert module.PARALLEL_UPDATES == 0


@pytest.mark.parametrize("platform", ACTIONS)
def test_action_platforms_write_one_at_a_time(platform: str) -> None:
    module = importlib.import_module(f"custom_components.brink_ventilation.{platform}")
    assert module.PARALLEL_UPDATES == 1
