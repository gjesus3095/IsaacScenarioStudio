"""Run an Isaac Scenario Studio YAML scenario inside Isaac Sim."""

from __future__ import annotations

import argparse
from pathlib import Path
import signal
import sys
import traceback

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from isaac_scenario_studio.app.core.scenario_io import load_scenario
from isaac_scenario_studio.app.core.validation import has_errors, validate_scenario

_STOP_REQUESTED = False


def _log(message: str, *args) -> None:
    """Print formatted runner logs."""
    print(message % args if args else message, flush=True)


def _request_stop(signum, _frame) -> None:
    """Handle process termination by asking the simulation loop to exit."""
    global _STOP_REQUESTED
    _STOP_REQUESTED = True
    _log("Received signal %s; stopping scenario loop.", signum)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Run an Isaac Scenario Studio scenario.")
    parser.add_argument("--scenario", required=True, help="Path to scenario YAML file.")
    return parser.parse_args()


def main() -> int:
    """Validate, start Isaac, build the scene, and run the simulation loop."""
    signal.signal(signal.SIGTERM, _request_stop)
    signal.signal(signal.SIGINT, _request_stop)

    args = parse_args()
    scenario = load_scenario(args.scenario)
    messages = validate_scenario(scenario)
    for message in messages:
        _log(message.format())
    if has_errors(messages):
        _log("Scenario validation failed before Isaac startup.")
        return 2

    from isaacsim import SimulationApp

    simulation_app = SimulationApp({"headless": bool(scenario.simulation.headless)})

    try:
        import omni.timeline
        from isaac_scenario_studio.app.isaac.scene_builder import ScenarioSceneBuilder

        builder = ScenarioSceneBuilder(scenario, _log)
        world = builder.build()
        timeline = omni.timeline.get_timeline_interface()
        timeline.play()

        dt = world.get_physics_dt()
        steps = int(float(scenario.simulation.duration_seconds) / dt)
        _log("Running scenario %s for %s steps (dt=%.6f)", scenario.scenario_name, steps, dt)
        is_running = getattr(simulation_app, "is_running", None)
        for _ in range(steps):
            if _STOP_REQUESTED:
                break
            if callable(is_running) and not is_running():
                _log("Simulation app is no longer running; exiting scenario loop.")
                break
            world.step(render=not bool(scenario.simulation.headless))

        timeline.stop()
        return 0
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        try:
            import omni.timeline

            omni.timeline.get_timeline_interface().stop()
        except Exception:
            pass
        simulation_app.close()


if __name__ == "__main__":
    raise SystemExit(main())
