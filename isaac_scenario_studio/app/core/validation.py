"""Scenario validation rules shared by the GUI and Isaac runner."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from isaac_scenario_studio.app.core.scenario_schema import PoseConfig, ScenarioConfig


SUPPORTED_LIGHT_TYPES = {"dome", "sphere", "distant"}
SUPPORTED_SENSOR_TYPES = {"rtx_lidar"}
SUPPORTED_RESET_MODES = {"delete_and_respawn", "restore_pose", "none"}


@dataclass(frozen=True)
class ValidationError:
    """One validation issue found in a scenario."""

    path: str
    message: str
    severity: str = "error"

    def format(self) -> str:
        """Return a readable one-line validation message."""
        return f"{self.severity.upper()} {self.path}: {self.message}"


def validate_scenario(scenario: ScenarioConfig) -> list[ValidationError]:
    """Validate all supported MVP scenario fields."""
    errors: list[ValidationError] = []
    _validate_simulation(scenario, errors)
    _validate_robot(scenario, errors)
    _validate_assets(scenario, errors)
    _validate_lights(scenario, errors)
    _validate_sensors(scenario, errors)
    _validate_unique_prim_paths(scenario, errors)
    return errors


def has_errors(messages: Iterable[ValidationError]) -> bool:
    """Return True when any validation message is an error."""
    return any(message.severity == "error" for message in messages)


def _validate_simulation(scenario: ScenarioConfig, errors: list[ValidationError]) -> None:
    sim = scenario.simulation
    _require_bool(sim.headless, "simulation.headless", errors)
    _require_bool(sim.use_ros2, "simulation.use_ros2", errors)
    _require_bool(sim.use_sim_time, "simulation.use_sim_time", errors)
    _require_positive_number(sim.physics_dt, "simulation.physics_dt", errors)
    _require_positive_number(sim.rendering_dt, "simulation.rendering_dt", errors)
    _require_positive_number(sim.duration_seconds, "simulation.duration_seconds", errors)


def _validate_robot(scenario: ScenarioConfig, errors: list[ValidationError]) -> None:
    robot = scenario.robot
    _require_non_empty(robot.name, "robot.name", errors)
    _require_existing_path(robot.usd_path, "robot.usd_path", errors)
    _require_prim_path(robot.prim_path, "robot.prim_path", errors)
    _validate_pose(robot.pose, "robot.pose", errors)


def _validate_assets(scenario: ScenarioConfig, errors: list[ValidationError]) -> None:
    for index, asset in enumerate(scenario.assets):
        base = f"assets[{index}]"
        _require_non_empty(asset.name, f"{base}.name", errors)
        _require_existing_path(asset.usd_path, f"{base}.usd_path", errors)
        _require_prim_path(asset.prim_path, f"{base}.prim_path", errors)
        if asset.source_prim_path:
            _require_prim_path(asset.source_prim_path, f"{base}.source_prim_path", errors)
        for candidate_index, candidate in enumerate(asset.source_prim_candidates):
            _require_prim_path(candidate, f"{base}.source_prim_candidates[{candidate_index}]", errors)
        _validate_pose(asset.pose, f"{base}.pose", errors)
        _require_bool(asset.reset_behavior.enabled, f"{base}.reset_behavior.enabled", errors)
        if asset.reset_behavior.mode not in SUPPORTED_RESET_MODES:
            errors.append(
                ValidationError(
                    f"{base}.reset_behavior.mode",
                    f"must be one of {sorted(SUPPORTED_RESET_MODES)}",
                )
            )


def _validate_lights(scenario: ScenarioConfig, errors: list[ValidationError]) -> None:
    for index, light in enumerate(scenario.lights):
        base = f"lights[{index}]"
        _require_non_empty(light.name, f"{base}.name", errors)
        if light.type not in SUPPORTED_LIGHT_TYPES:
            errors.append(ValidationError(f"{base}.type", f"must be one of {sorted(SUPPORTED_LIGHT_TYPES)}"))
        _require_number(light.intensity, f"{base}.intensity", errors)
        _require_numeric_list(light.color, f"{base}.color", errors, expected_len=3)


def _validate_sensors(scenario: ScenarioConfig, errors: list[ValidationError]) -> None:
    topics: set[str] = set()
    for index, sensor in enumerate(scenario.sensors):
        base = f"sensors[{index}]"
        _require_non_empty(sensor.name, f"{base}.name", errors)
        if sensor.type not in SUPPORTED_SENSOR_TYPES:
            errors.append(ValidationError(f"{base}.type", f"must be one of {sorted(SUPPORTED_SENSOR_TYPES)}"))
        _require_prim_path(sensor.prim_path, f"{base}.prim_path", errors)
        _require_non_empty(sensor.frame_id, f"{base}.frame_id", errors)
        _require_bool(sensor.publish_laserscan, f"{base}.publish_laserscan", errors)
        _require_bool(sensor.publish_pointcloud, f"{base}.publish_pointcloud", errors)
        if not sensor.topic:
            errors.append(ValidationError(f"{base}.topic", "must not be empty"))
        elif not sensor.topic.startswith("/"):
            errors.append(ValidationError(f"{base}.topic", "ROS topic must start with '/'"))
        elif sensor.topic in topics:
            errors.append(ValidationError(f"{base}.topic", f"duplicate ROS topic: {sensor.topic}"))
        topics.add(sensor.topic)
        _validate_pose(sensor.pose, f"{base}.pose", errors)


def _validate_unique_prim_paths(scenario: ScenarioConfig, errors: list[ValidationError]) -> None:
    seen: dict[str, str] = {}
    prims = [("robot.prim_path", scenario.robot.prim_path)]
    prims.extend((f"assets[{index}].prim_path", asset.prim_path) for index, asset in enumerate(scenario.assets))
    prims.extend((f"sensors[{index}].prim_path", sensor.prim_path) for index, sensor in enumerate(scenario.sensors))
    for field_path, prim_path in prims:
        if not prim_path:
            continue
        if prim_path in seen:
            errors.append(ValidationError(field_path, f"duplicates {seen[prim_path]}: {prim_path}"))
        else:
            seen[prim_path] = field_path


def _validate_pose(pose: PoseConfig, base: str, errors: list[ValidationError]) -> None:
    _require_numeric_list(pose.position, f"{base}.position", errors, expected_len=3)
    _require_numeric_list(pose.rotation_rpy, f"{base}.rotation_rpy", errors, expected_len=3)
    _require_numeric_list(pose.scale, f"{base}.scale", errors, expected_len=3, positive=True)


def _require_existing_path(value: str, path: str, errors: list[ValidationError]) -> None:
    if not value:
        errors.append(ValidationError(path, "must not be empty"))
        return
    if not Path(value).expanduser().exists():
        errors.append(ValidationError(path, f"file does not exist: {value}"))


def _require_prim_path(value: str, path: str, errors: list[ValidationError]) -> None:
    if not value:
        errors.append(ValidationError(path, "must not be empty"))
    elif not value.startswith("/"):
        errors.append(ValidationError(path, "USD prim path must start with '/'"))


def _require_non_empty(value: str, path: str, errors: list[ValidationError]) -> None:
    if not str(value).strip():
        errors.append(ValidationError(path, "must not be empty"))


def _require_bool(value: object, path: str, errors: list[ValidationError]) -> None:
    if not isinstance(value, bool):
        errors.append(ValidationError(path, "must be boolean"))


def _require_number(value: object, path: str, errors: list[ValidationError]) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        errors.append(ValidationError(path, "must be numeric"))


def _require_positive_number(value: object, path: str, errors: list[ValidationError]) -> None:
    _require_number(value, path, errors)
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 0:
        errors.append(ValidationError(path, "must be greater than zero"))


def _require_numeric_list(
    value: object,
    path: str,
    errors: list[ValidationError],
    *,
    expected_len: int,
    positive: bool = False,
) -> None:
    if not isinstance(value, list):
        errors.append(ValidationError(path, "must be a list"))
        return
    if len(value) != expected_len:
        errors.append(ValidationError(path, f"must contain exactly {expected_len} values"))
        return
    for index, item in enumerate(value):
        item_path = f"{path}[{index}]"
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            errors.append(ValidationError(item_path, "must be numeric"))
        elif positive and item <= 0:
            errors.append(ValidationError(item_path, "must be greater than zero"))
