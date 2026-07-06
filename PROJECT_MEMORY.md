# Isaac Scenario Studio Project Memory

## Current State

Isaac Scenario Studio is an MVP config-driven helper app built inside this repo:

```text
/home/gmeza/isaac-sim/robee_r20_031526/scripts/IsaacScenarioStudio
```

The source of truth is a scenario YAML file. The PySide6 GUI edits/generates YAML, and Isaac Sim runs scenarios directly from YAML through `scripts/run_isaac_scenario.py`.

## Implemented Structure

```text
isaac_scenario_studio/
  app/
    main.py
    gui/
      main_window.py
      scenario_editor.py
      launch_panel.py
      log_panel.py
    core/
      scenario_schema.py
      scenario_io.py
      validation.py
      launcher.py
      process_manager.py
    isaac/
      scene_builder.py
      runtime_controller.py
      omnigraph_templates.py
      ros2_rtx_lidar.py
examples/scenarios/
  minimal_robot.yaml
  robot_with_lidar.yaml
  new_scenario.yaml
scripts/
  run_gui.py
  run_gui.sh
  run_isaac_scenario.py
```

## Key Features

- Dataclass scenario schema for simulation, robot, assets, lights, sensors, poses, and reset behavior.
- YAML load/save through PyYAML.
- Scenario validation before GUI launch and before Isaac `SimulationApp` startup.
- PySide6 GUI skeleton:
  - robot USD picker/path fields
  - robot pose fields
  - simulation settings
  - asset table
  - light table
  - one RTX lidar editor
  - Start, Stop, Pause, Reset Scene, Save, Load, Validate buttons
  - log panel
- Process launcher:
  - resolves Isaac path from GUI field or `ISAAC_SIM_PATH`
  - launches `${ISAAC_SIM_PATH}/python.sh scripts/run_isaac_scenario.py --scenario <yaml>`
  - streams stdout/stderr into GUI log panel
  - saves process logs under `logs/`
  - clean terminate, then force kill if needed
- Isaac runner:
  - validates YAML before starting Isaac
  - starts `SimulationApp({"headless": scenario.simulation.headless})`
  - builds scene from YAML
  - handles SIGTERM/SIGINT for cleaner Stop behavior
  - stops timeline and closes `simulation_app`

## Important Design Decisions

- The GUI is only a frontend; it must not contain scene-building logic.
- Isaac scene-building logic is isolated under `isaac_scenario_studio/app/isaac/`.
- Existing Robee-specific scripts in the parent directory remain separate.
- Runtime Pause and Reset Scene buttons are placeholders until a live runtime transport is added.
- PySide6 is a Python dependency, but Qt/X11 system libraries are OS dependencies.

## Asset Source Prim Handling

Assets support both destination and source prim paths:

```yaml
assets:
  - name: environment
    usd_path: /path/to/scene.usd
    prim_path: /World/Environment
    source_prim_candidates:
      - /Environment
      - /root/Environment
```

`prim_path` is the destination in the live stage. `source_prim_path` or `source_prim_candidates` is the prim inside the referenced USD.

This was added because the Robee USD sometimes exposes environment and ground at either:

```python
("/Environment", "/root/Environment")
("/GroundPlane", "/root/GroundPlane")
```

Also remember: a one-item Python tuple requires a trailing comma:

```python
("/root/Environment",)
```

Without the comma, `("/root/Environment")` is just a string.

## Fixes Applied During Development

- Avoided generic module names like `config` and `utils` in parent Robee work because Isaac/OpenCV can shadow them.
- Added `run_gui.sh` to handle Qt system dependency checks.
- `libxcb-cursor0` cannot be installed via `pyproject.toml`; it is an OS package.
- `run_gui.sh` now:
  - checks `dpkg-query` for `libxcb-cursor0`
  - accepts `libxcb-cursor.so.0`
  - auto-installs with apt when missing
  - prefers Wayland when `WAYLAND_DISPLAY` is set
- Fixed Python scoping bug in `run_gui.py` by importing `ctypes` at module scope.
- Added traceback printing in `run_isaac_scenario.py` so scene build failures appear in GUI logs.
- Fixed USD xform rotation-order crash by skipping zero rotations and wrapping translate/rotate/scale separately in `scene_builder.py`.

## Current Limitations

- No 3D preview.
- Pause and Reset Scene are GUI placeholders.
- RTX lidar creation and OmniGraph generation are isolated but may need Isaac-version-specific refinement.
- GUI asset table uses comma-separated text fields for vectors and source candidates.
- Example scenarios contain placeholder USD paths except `new_scenario.yaml`, which was generated for the local Robee USD.

## Useful Commands

Install dependencies:

```bash
uv sync
```

Run GUI:

```bash
./scripts/run_gui.sh
```

Manual scenario run:

```bash
$ISAAC_SIM_PATH/python.sh scripts/run_isaac_scenario.py --scenario examples/scenarios/new_scenario.yaml
```

Compile project files:

```bash
python3 -m py_compile $(find isaac_scenario_studio scripts -name '*.py')
```

Check staged changes:

```bash
git status --short
git diff --cached --stat
```

Suggested commit message:

```bash
git commit -m "Add Isaac Scenario Studio MVP"
```
