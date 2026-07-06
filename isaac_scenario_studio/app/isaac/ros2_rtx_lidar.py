"""RTX lidar and ROS2 publisher setup isolated from scene-building code."""

from __future__ import annotations

from isaac_scenario_studio.app.core.scenario_schema import SensorConfig
from isaac_scenario_studio.app.isaac.omnigraph_templates import safe_node_name


def create_rtx_lidar_sensor(stage, sensor: SensorConfig, logger=print) -> None:
    """Create or update a placeholder RTX lidar prim from scenario config.

    Isaac Sim RTX lidar authoring APIs differ by version. The MVP creates an
    `OmniLidar` prim when possible and leaves graph-specific work isolated here.
    """
    prim = stage.GetPrimAtPath(sensor.prim_path)
    if not prim or not prim.IsValid():
        prim = stage.DefinePrim(sensor.prim_path, "OmniLidar")
        logger(f"Defined RTX lidar placeholder: {sensor.prim_path}")

    if sensor.parent_prim:
        logger(
            "TODO: parent RTX lidar %s under %s with correct Isaac-version-specific API.",
            sensor.prim_path,
            sensor.parent_prim,
        )


def create_ros2_rtx_lidar_graph(og, sensor: SensorConfig, graph_path: str, logger=print) -> None:
    """Create a ROS2 RTX lidar publication graph for one sensor.

    This follows the known Isaac pattern of render product + ROS2RtxLidarHelper.
    The exact node registration can vary across Isaac versions, so failures
    should remain isolated to this module.
    """
    keys = og.Controller.Keys
    node_name = safe_node_name(sensor.name)
    render_node = f"RenderProduct_{node_name}"
    helper_nodes = []
    set_values = [
        (f"{render_node}.inputs:cameraPrim", sensor.prim_path),
        (f"{render_node}.inputs:width", 128),
        (f"{render_node}.inputs:height", 128),
    ]
    connections = []

    create_nodes = [
        ("OnPlaybackTick", "omni.graph.action.OnPlaybackTick"),
        ("RunOnce", "isaacsim.core.nodes.OgnIsaacRunOneSimulationFrame"),
        ("Context", "isaacsim.ros2.bridge.ROS2Context"),
        (render_node, "isaacsim.core.nodes.IsaacCreateRenderProduct"),
    ]
    connections.extend(
        [
            ("OnPlaybackTick.outputs:tick", "RunOnce.inputs:execIn"),
            ("RunOnce.outputs:step", f"{render_node}.inputs:execIn"),
        ]
    )

    if sensor.publish_laserscan:
        laser_node = f"LaserScanPublish_{node_name}"
        helper_nodes.append(laser_node)
        create_nodes.append((laser_node, "isaacsim.ros2.bridge.ROS2RtxLidarHelper"))
        set_values.extend(
            [
                (f"{laser_node}.inputs:topicName", sensor.topic),
                (f"{laser_node}.inputs:type", "laser_scan"),
                (f"{laser_node}.inputs:frameId", sensor.frame_id),
                (f"{laser_node}.inputs:resetSimulationTimeOnStop", True),
            ]
        )
        connections.extend(_helper_connections(render_node, laser_node))

    if sensor.publish_pointcloud:
        pcl_node = f"PointCloudPublish_{node_name}"
        helper_nodes.append(pcl_node)
        create_nodes.append((pcl_node, "isaacsim.ros2.bridge.ROS2RtxLidarHelper"))
        set_values.extend(
            [
                (f"{pcl_node}.inputs:topicName", sensor.topic),
                (f"{pcl_node}.inputs:type", "point_cloud"),
                (f"{pcl_node}.inputs:frameId", sensor.frame_id),
                (f"{pcl_node}.inputs:resetSimulationTimeOnStop", True),
            ]
        )
        connections.extend(_helper_connections(render_node, pcl_node))

    if not helper_nodes:
        logger("Sensor %s has no enabled ROS2 outputs; skipping graph.", sensor.name)
        return

    og.Controller.edit(
        {"graph_path": graph_path, "evaluator_name": "execution"},
        {keys.CREATE_NODES: create_nodes, keys.SET_VALUES: set_values, keys.CONNECT: connections},
    )
    logger("Configured ROS2 RTX lidar graph for %s at %s", sensor.name, graph_path)


def _helper_connections(render_node: str, helper_node: str) -> list[tuple[str, str]]:
    """Return standard render-product to ROS2 helper connections."""
    return [
        (f"{render_node}.outputs:execOut", f"{helper_node}.inputs:execIn"),
        (f"{render_node}.outputs:renderProductPath", f"{helper_node}.inputs:renderProductPath"),
        ("Context.outputs:context", f"{helper_node}.inputs:context"),
    ]
