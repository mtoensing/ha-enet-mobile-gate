"""Scenes can be switched off in the integration options."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

from custom_components.enet_mobile_gate import scene

PROJECT = {
    "ITEMS": [
        {"NUMBER": 0, "NAME": "Szene 1", "TYPE": "Scene"},
        {"NUMBER": 41, "NAME": "Alles Aus", "TYPE": "Scene"},
        {"NUMBER": 16, "NAME": "SchlaZi", "TYPE": "Jalousie"},
    ]
}


def entry(options):
    coordinator = SimpleNamespace(
        gateway_device_id="gw",
        config_entry=SimpleNamespace(unique_id="test", data={}, options=options),
        project=PROJECT,
    )
    return SimpleNamespace(
        entry_id="e1", unique_id="test", options=options, runtime_data=coordinator
    )


async def test_scenes_imported_by_default():
    added = []
    await scene.async_setup_entry(Mock(), entry({}), lambda ents: added.extend(ents))
    assert [e.number for e in added] == [0, 41]


async def test_scenes_disabled_removes_entities_and_devices():
    entities = Mock()
    existing = [
        SimpleNamespace(domain="scene", entity_id="scene.szene_1"),
        SimpleNamespace(domain="cover", entity_id="cover.schlazi"),
    ]
    devices = Mock()
    scene_devices = {
        "test_0": SimpleNamespace(id="dev0"),
        "test_41": SimpleNamespace(id="dev41"),
    }
    devices.async_get_device_by_identifier.side_effect = lambda identifier, config_entry_id: (
        scene_devices.get(identifier[1]) if config_entry_id == "e1" else None
    )
    # dev41 still has another entity attached and must be kept.
    remaining = {"dev0": [], "dev41": [SimpleNamespace(entity_id="sensor.other")]}
    added = []
    with (
        patch.object(scene.er, "async_get", return_value=entities),
        patch.object(scene.er, "async_entries_for_config_entry", return_value=existing),
        patch.object(
            scene.er,
            "async_entries_for_device",
            side_effect=lambda reg, device_id, include_disabled_entities: remaining[device_id],
        ),
        patch.object(scene.dr, "async_get", return_value=devices),
    ):
        await scene.async_setup_entry(
            Mock(), entry({"import_scenes": False}), lambda ents: added.extend(ents)
        )
    assert added == []
    entities.async_remove.assert_called_once_with("scene.szene_1")
    devices.async_remove_device.assert_called_once_with("dev0")
    devices.async_get_device.assert_not_called()  # deprecated in HA 2026.11
