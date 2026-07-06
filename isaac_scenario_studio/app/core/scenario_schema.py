"""Dataclass scenario schema used by the GUI and Isaac runner."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


def _list3(value: Any, default: list[float]) -> list[float]:
    """Return a three-element list from arbitrary YAML input."""
    if value is None:
        return list(default)
    if isinstance(value, (list, tuple)):
        return list(value)
    return list(default)


@dataclass
class PoseConfig:
    """Position, Euler rotation, and optional scale for a scenario object."""

    position: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    rotation_rpy: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    scale: list[float] = field(default_factory=lambda: [1.0, 1.0, 1.0])

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "PoseConfig":
        data = data or {}
        return cls(
            position=_list3(data.get("position"), [0.0, 0.0, 0.0]),
            rotation_rpy=_list3(data.get("rotation_rpy"), [0.0, 0.0, 0.0]),
            scale=_list3(data.get("scale"), [1.0, 1.0, 1.0]),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ResetBehaviorConfig:
    """How an asset should be restored by future runtime reset controls."""

    enabled: bool = True
    mode: str = "delete_and_respawn"

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "ResetBehaviorConfig":
        data = data or {}
        return cls(
            enabled=data.get("enabled", True),
            mode=str(data.get("mode", "delete_and_respawn")),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SimulationConfig:
    """Simulation profile and ROS/headless settings."""

    headless: bool = False
    use_ros2: bool = True
    use_sim_time: bool = True
    physics_dt: float = 0.005
    rendering_dt: float = 0.05
    duration_seconds: float = 10000.0

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "SimulationConfig":
        data = data or {}
        return cls(
            headless=data.get("headless", False),
            use_ros2=data.get("use_ros2", True),
            use_sim_time=data.get("use_sim_time", True),
            physics_dt=data.get("physics_dt", 0.005),
            rendering_dt=data.get("rendering_dt", 0.05),
            duration_seconds=data.get("duration_seconds", 10000.0),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RobotConfig:
    """Robot USD reference and initial pose."""

    name: str = "robot"
    usd_path: str = ""
    prim_path: str = "/World/Robot"
    pose: PoseConfig = field(default_factory=PoseConfig)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "RobotConfig":
        data = data or {}
        return cls(
            name=str(data.get("name", "robot")),
            usd_path=str(data.get("usd_path", "")),
            prim_path=str(data.get("prim_path", "/World/Robot")),
            pose=PoseConfig.from_dict(data.get("pose")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "usd_path": self.usd_path,
            "prim_path": self.prim_path,
            "pose": self.pose.to_dict(),
        }


@dataclass
class AssetConfig:
    """Additional USD asset reference and reset behavior."""

    name: str = "asset"
    usd_path: str = ""
    prim_path: str = "/World/Asset"
    source_prim_path: str = ""
    source_prim_candidates: list[str] = field(default_factory=list)
    pose: PoseConfig = field(default_factory=PoseConfig)
    reset_behavior: ResetBehaviorConfig = field(default_factory=ResetBehaviorConfig)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "AssetConfig":
        data = data or {}
        return cls(
            name=str(data.get("name", "asset")),
            usd_path=str(data.get("usd_path", "")),
            prim_path=str(data.get("prim_path", "/World/Asset")),
            source_prim_path=str(data.get("source_prim_path", "")),
            source_prim_candidates=[str(item) for item in data.get("source_prim_candidates", []) or []],
            pose=PoseConfig.from_dict(data.get("pose")),
            reset_behavior=ResetBehaviorConfig.from_dict(data.get("reset_behavior")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "usd_path": self.usd_path,
            "prim_path": self.prim_path,
            "source_prim_path": self.source_prim_path,
            "source_prim_candidates": list(self.source_prim_candidates),
            "pose": self.pose.to_dict(),
            "reset_behavior": self.reset_behavior.to_dict(),
        }


@dataclass
class LightConfig:
    """Simple scene light definition."""

    name: str = "dome_light"
    type: str = "dome"
    intensity: float = 500.0
    color: list[float] = field(default_factory=lambda: [1.0, 1.0, 1.0])
    prim_path: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "LightConfig":
        data = data or {}
        return cls(
            name=str(data.get("name", "dome_light")),
            type=str(data.get("type", "dome")),
            intensity=data.get("intensity", 500.0),
            color=_list3(data.get("color"), [1.0, 1.0, 1.0]),
            prim_path=str(data.get("prim_path", "")),
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if not self.prim_path:
            data.pop("prim_path", None)
        return data


@dataclass
class SensorConfig:
    """RTX lidar sensor and ROS publishing settings."""

    name: str = "front_lidar"
    type: str = "rtx_lidar"
    parent_prim: str = ""
    prim_path: str = "/World/Robot/front_lidar"
    frame_id: str = "laser_frame"
    topic: str = "/scan"
    publish_laserscan: bool = True
    publish_pointcloud: bool = False
    pose: PoseConfig = field(default_factory=PoseConfig)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "SensorConfig":
        data = data or {}
        return cls(
            name=str(data.get("name", "front_lidar")),
            type=str(data.get("type", "rtx_lidar")),
            parent_prim=str(data.get("parent_prim", "")),
            prim_path=str(data.get("prim_path", "/World/Robot/front_lidar")),
            frame_id=str(data.get("frame_id", "laser_frame")),
            topic=str(data.get("topic", "/scan")),
            publish_laserscan=data.get("publish_laserscan", True),
            publish_pointcloud=data.get("publish_pointcloud", False),
            pose=PoseConfig.from_dict(data.get("pose")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "parent_prim": self.parent_prim,
            "prim_path": self.prim_path,
            "frame_id": self.frame_id,
            "topic": self.topic,
            "publish_laserscan": self.publish_laserscan,
            "publish_pointcloud": self.publish_pointcloud,
            "pose": self.pose.to_dict(),
        }


@dataclass
class ScenarioConfig:
    """Top-level scenario configuration."""

    scenario_name: str = "test_scene"
    simulation: SimulationConfig = field(default_factory=SimulationConfig)
    robot: RobotConfig = field(default_factory=RobotConfig)
    assets: list[AssetConfig] = field(default_factory=list)
    lights: list[LightConfig] = field(default_factory=lambda: [LightConfig()])
    sensors: list[SensorConfig] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "ScenarioConfig":
        data = data or {}
        return cls(
            scenario_name=str(data.get("scenario_name", "test_scene")),
            simulation=SimulationConfig.from_dict(data.get("simulation")),
            robot=RobotConfig.from_dict(data.get("robot")),
            assets=[AssetConfig.from_dict(item) for item in data.get("assets", []) or []],
            lights=[LightConfig.from_dict(item) for item in data.get("lights", []) or []],
            sensors=[SensorConfig.from_dict(item) for item in data.get("sensors", []) or []],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_name": self.scenario_name,
            "simulation": self.simulation.to_dict(),
            "robot": self.robot.to_dict(),
            "assets": [asset.to_dict() for asset in self.assets],
            "lights": [light.to_dict() for light in self.lights],
            "sensors": [sensor.to_dict() for sensor in self.sensors],
        }
