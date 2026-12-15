"""Helpers shared by the platform tests."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.brink_ventilation.const import CONF_HOST, CONF_PORT, DOMAIN

USER_INPUT = {CONF_HOST: "192.168.1.50", CONF_PORT: 502}


async def async_setup_integration(hass: HomeAssistant) -> MockConfigEntry:
    """Set up a TCP entry on the in-memory unit seeded by the test."""
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
