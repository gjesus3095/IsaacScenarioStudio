"""Build an Isaac Sim stage from a ScenarioConfig."""

from __future__ import annotations

import math
from typing import Callable

from isaac_scenario_studio.app.core.scenario_schema import LightConfig, PoseConfig, ScenarioConfig
from isaac_scenario_studio.app.isaac.ros2_rtx_lidar import create_ros2_rtx_lidar_graph, create_rtx_lidar_sensor


LogFn = Callable[..., None]


class ScenarioSceneBuilder:
    """Create Isaac scene content from scenario configuration."""

    def __init__(self, scenario: ScenarioConfig, logger: LogFn = print):
        self.scenario = scenario
        self.logger = logger

    def build(self):
        """Create the world, references, lights, and sensor graphs."""
        from isaacsim.core.api import World
        from isaacsim.core.utils.stage import add_reference_to_stage
        import omni.graph.core as og
        import omni.usd

        world = World(
            stage_units_in_meters=1.0,
            physics_dt=float(self.scenario.simulation.physics_dt),
            rendering_dt=float(self.scenario.simulation.rendering_dt),
        )
        stage = omni.usd.get_context().get_stage()

        add_reference_to_stage(usd_path=self.scenario.robot.usd_path, prim_path=self.scenario.robot.prim_path)
        self._apply_pose(stage, self.scenario.robot.prim_path, self.scenario.robot.pose)
        self.logger("Loaded robot %s at %s", self.scenario.robot.name, self.scenario.robot.prim_path)

        for asset in self.scenario.assets:
            self._add_asset_reference(stage, asset)
            self._apply_pose(stage, asset.prim_path, asset.pose)
            self.logger("Loaded asset %s at %s", asset.name, asset.prim_path)

        for light in self.scenario.lights:
            self._create_light(stage, light)

        if self.scenario.simulation.use_ros2:
            self._enable_required_extensions()

        for sensor in self.scenario.sensors:
            if sensor.type != "rtx_lidar":
                self.logger("Skipping unsupported sensor type %s for %s", sensor.type, sensor.name)
                continue
            create_rtx_lidar_sensor(stage, sensor, self.logger)
            if self.scenario.simulation.use_ros2:
                graph_path = f"/Graph/ROS_RTX_{sensor.name}"
                try:
                    create_ros2_rtx_lidar_graph(og, sensor, graph_path, self.logger)
                except Exception as exc:
                    self.logger("Could not create RTX lidar graph for %s: %s", sensor.name, exc)

        world.reset()
        return world

    def _add_asset_reference(self, stage, asset) -> None:
        """Reference either a whole USD or a source prim from inside that USD."""
        from pxr import Sdf, Usd
        from isaacsim.core.utils.stage import add_reference_to_stage

        source_path = self._resolve_source_prim(asset.usd_path, asset.source_prim_candidates or [asset.source_prim_path])
        if source_path:
            target_prim = stage.DefinePrim(asset.prim_path, "Xform")
            target_prim.GetReferences().AddReference(asset.usd_path, Sdf.Path(source_path))
            self.logger("Referenced USD prim %s from %s at %s", source_path, asset.usd_path, asset.prim_path)
            return

        if asset.source_prim_path or asset.source_prim_candidates:
            self.logger(
                "No source prim candidate matched for asset %s; referencing whole USD at %s",
                asset.name,
                asset.prim_path,
            )
        add_reference_to_stage(usd_path=asset.usd_path, prim_path=asset.prim_path)

    def _resolve_source_prim(self, usd_path: str, candidates: list[str]) -> str:
        """Return the first source prim path that exists in a USD file."""
        from pxr import Usd

        clean_candidates = [candidate for candidate in candidates if candidate]
        if not clean_candidates:
            return ""
        try:
            source_stage = Usd.Stage.Open(usd_path)
        except Exception as exc:
            self.logger("Could not inspect source USD %s: %s", usd_path, exc)
            return ""

        for candidate in clean_candidates:
            prim = source_stage.GetPrimAtPath(candidate)
            if prim and prim.IsValid():
                return candidate
        self.logger("Source prim candidates not found in %s: %s", usd_path, clean_candidates)
        return ""

    def _apply_pose(self, stage, prim_path: str, pose: PoseConfig) -> None:
        """Apply position, RPY rotation, and scale to a prim path."""
        from pxr import UsdGeom

        prim = stage.GetPrimAtPath(prim_path)
        if not prim or not prim.IsValid():
            self.logger("Cannot apply pose; prim not found: %s", prim_path)
            return

        common_api = UsdGeom.XformCommonAPI(prim)
        self._safe_set_translate(common_api, prim_path, pose)
        self._safe_set_rotation(common_api, prim_path, pose)
        self._safe_set_scale(common_api, prim_path, pose)

    def _safe_set_translate(self, common_api, prim_path: str, pose: PoseConfig) -> None:
        """Set translation without failing the whole scene on authored xform quirks."""
        try:
            common_api.SetTranslate(tuple(float(value) for value in pose.position))
        except Exception as exc:
            self.logger("Could not set translation for %s: %s", prim_path, exc)

    def _safe_set_rotation(self, common_api, prim_path: str, pose: PoseConfig) -> None:
        """Set non-zero rotation, skipping authored zero rotations to avoid order conflicts."""
        if all(abs(float(value)) < 1e-12 for value in pose.rotation_rpy):
            return
        try:
            common_api.SetRotate(tuple(math.degrees(float(value)) for value in pose.rotation_rpy))
        except Exception as exc:
            self.logger(
                "Could not set rotation for %s. Existing USD rotation order may differ; "
                "leaving authored rotation unchanged: %s",
                prim_path,
                exc,
            )

    def _safe_set_scale(self, common_api, prim_path: str, pose: PoseConfig) -> None:
        """Set scale without failing the whole scene on authored xform quirks."""
        try:
            common_api.SetScale(tuple(float(value) for value in pose.scale))
        except Exception as exc:
            self.logger("Could not set scale for %s: %s", prim_path, exc)

    def _create_light(self, stage, light: LightConfig) -> None:
        """Create one configured light."""
        from pxr import Gf, UsdLux

        prim_path = light.prim_path or f"/World/Lights/{light.name}"
        if light.type == "dome":
            light_prim = UsdLux.DomeLight.Define(stage, prim_path)
        elif light.type == "sphere":
            light_prim = UsdLux.SphereLight.Define(stage, prim_path)
        elif light.type == "distant":
            light_prim = UsdLux.DistantLight.Define(stage, prim_path)
        else:
            self.logger("Skipping unsupported light type %s for %s", light.type, light.name)
            return

        light_prim.CreateIntensityAttr(float(light.intensity))
        light_prim.CreateColorAttr(Gf.Vec3f(*[float(value) for value in light.color]))
        self.logger("Created %s light %s at %s", light.type, light.name, prim_path)

    def _enable_required_extensions(self) -> None:
        """Enable ROS2/sensor extensions before creating graph nodes."""
        import omni.kit.app

        app = omni.kit.app.get_app()
        ext_mgr = app.get_extension_manager()
        for ext_id in (
            "isaacsim.ros2.bridge",
            "omni.isaac.ros2_bridge",
            "isaacsim.sensors.rtx",
            "omni.isaac.sensor",
        ):
            try:
                ext_mgr.set_extension_enabled_immediate(ext_id, True)
                self.logger("Enabled extension: %s", ext_id)
            except Exception:
                pass
