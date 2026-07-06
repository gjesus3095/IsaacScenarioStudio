"""Reusable OmniGraph helper templates for Isaac Scenario Studio."""

from __future__ import annotations


def safe_node_name(value: str) -> str:
    """Convert user-provided names into OmniGraph-safe node fragments."""
    clean = "".join(ch if ch.isalnum() else "_" for ch in value)
    clean = clean.strip("_")
    return clean or "node"


def create_ros2_context_graph(og, graph_path: str) -> str:
    """Create a basic ROS2 context graph and return the context node path.

    The exact node type names vary slightly across Isaac Sim versions. This MVP
    centralizes the template so version-specific fixes do not leak into GUI code.
    """
    keys = og.Controller.Keys
    og.Controller.edit(
        {"graph_path": graph_path, "evaluator_name": "execution"},
        {keys.CREATE_NODES: [("OnPlaybackTick", "omni.graph.action.OnPlaybackTick"), ("Context", "isaacsim.ros2.bridge.ROS2Context")]},
    )
    return f"{graph_path}/Context"
