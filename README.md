# Isaac Scenario Studio

Isaac Scenario Studio is a config-driven helper app for building and launching
Isaac Sim scenarios without rewriting Python scene setup scripts for every
experiment.

The scenario YAML file is the source of truth. The GUI edits YAML, and the Isaac
runner can execute that YAML directly without the GUI.

## Quick Start

From the repo root:

```bash
cd IsaacScenarioStudio
uv sync
export ISAAC_SIM_PATH=/isaac-sim
./scripts/run_gui.sh
```

Use `./scripts/run_gui.sh` as the normal way to launch the GUI on Linux. It
checks the Qt/X11 system dependency, installs it automatically on Debian/Ubuntu
when missing, selects Wayland when appropriate, and then runs:

```bash
uv run python scripts/run_gui.py
```

## Installation Details

This project targets Python 3.10 for compatibility with Isaac Sim and ROS
workflows.

Using `uv`:

```bash
uv sync
```

Without `uv`, install the dependencies in your preferred environment:

```bash
python3 -m pip install PySide6 PyYAML
```

On Ubuntu/X11, Qt 6.5+ also needs the system xcb cursor package. The recommended
launcher script handles this automatically when `apt` is available:

```bash
./scripts/run_gui.sh
```

Manual install:

```bash
sudo apt update
sudo apt install libxcb-cursor0
```

`pyproject.toml` cannot install this dependency because it is an OS package, not
a Python package.

If the script is not executable yet:

```bash
chmod +x scripts/run_gui.sh
```

If you are on Wayland and Qt tries to use X11/xcb, launch with:

```bash
QT_QPA_PLATFORM=wayland ./scripts/run_gui.sh
```

## Isaac Sim Path

Set `ISAAC_SIM_PATH` to the root of your Isaac Sim installation:

```bash
export ISAAC_SIM_PATH=/isaac-sim
```

The GUI also has an Isaac Sim path field. If that field is filled, it is used
instead of `ISAAC_SIM_PATH`.

## Launch The GUI

Recommended:

```bash
./scripts/run_gui.sh
```

Direct Python entrypoint, after dependencies and system Qt packages are ready:

```bash
uv run python scripts/run_gui.py
```

If you are not using `uv`:

```bash
python3 scripts/run_gui.py
```

The GUI can:

- edit robot USD path, prim path, and pose
- edit simulation profile settings
- add/remove asset rows
- add/remove light rows
- edit one RTX lidar definition
- save/load scenario YAML
- validate scenario YAML
- start/stop Isaac through `${ISAAC_SIM_PATH}/python.sh`
- stream process stdout/stderr into the log panel

## Run A Scenario Manually

The GUI starts Isaac by running:

```bash
$ISAAC_SIM_PATH/python.sh scripts/run_isaac_scenario.py --scenario <scenario.yaml>
```

You can run the same command yourself without the GUI.

GUI mode is controlled by YAML:

```yaml
simulation:
  headless: false
```

Headless mode:

```yaml
simulation:
  headless: true
```

Manual command:

```bash
$ISAAC_SIM_PATH/python.sh scripts/run_isaac_scenario.py --scenario examples/scenarios/minimal_robot.yaml
```

Replace placeholder USD paths in the example YAML before launching.

Local Robee example generated during development:

```bash
$ISAAC_SIM_PATH/python.sh scripts/run_isaac_scenario.py --scenario examples/scenarios/new_scenario.yaml
```

## Scenario YAML

Example:

```yaml
scenario_name: test_scene

simulation:
  headless: false
  use_ros2: true
  use_sim_time: true
  physics_dt: 0.005
  rendering_dt: 0.05
  duration_seconds: 10000.0

robot:
  name: robee
  usd_path: /absolute/path/to/robot.usd
  prim_path: /World/Robot
  pose:
    position: [0.0, 0.0, 0.0]
    rotation_rpy: [0.0, 0.0, 0.0]
    scale: [1.0, 1.0, 1.0]

assets:
  - name: table
    usd_path: /absolute/path/to/table.usd
    prim_path: /World/Table
    source_prim_path: ''
    source_prim_candidates: []
    pose:
      position: [1.0, 0.0, 0.0]
      rotation_rpy: [0.0, 0.0, 0.0]
      scale: [1.0, 1.0, 1.0]
    reset_behavior:
      enabled: true
      mode: delete_and_respawn

lights:
  - name: dome_light
    type: dome
    intensity: 500.0
    color: [1.0, 1.0, 1.0]

sensors:
  - name: front_lidar
    type: rtx_lidar
    parent_prim: /World/Robot/base_link
    prim_path: /World/Robot/front_lidar
    frame_id: laser_frame_HF
    topic: /scanHF
    publish_laserscan: true
    publish_pointcloud: false
    pose:
      position: [0.3, 0.0, 0.8]
      rotation_rpy: [0.0, 0.0, 0.0]
      scale: [1.0, 1.0, 1.0]
```

Pose rotations are interpreted as roll/pitch/yaw in radians. The scene builder
converts them to degrees for `UsdGeom.XformCommonAPI`.

For assets, `prim_path` is the destination path in the live Isaac stage. If you
need to reference only a sub-prim from a USD, use `source_prim_path` or
`source_prim_candidates`. For example:

```yaml
assets:
  - name: environment
    usd_path: /path/to/scene.usd
    prim_path: /World/Environment
    source_prim_candidates: [/Environment, /root/Environment]
```

In Python, a one-item candidate tuple must include a trailing comma:
`("/root/Environment",)`. Without the comma, `("/root/Environment")` is just a
string, so iteration happens character-by-character.

## Validation

Validation checks:

- robot USD path exists
- asset USD paths exist
- prim paths are not empty and start with `/`
- robot, asset, and sensor prim paths are unique
- frame IDs are not empty
- ROS topics start with `/`
- no duplicate sensor topic names
- simulation booleans are booleans
- dt and duration values are positive
- pose values are numeric and have three values
- light, sensor, and reset modes are supported

Validation runs before GUI launch and before the Isaac runner starts
`SimulationApp`.

## Current Limitations

- No 3D preview.
- Pause and Reset Scene buttons are placeholders until a runtime command
  transport is implemented.
- RTX lidar prim authoring and OmniGraph node creation can vary by Isaac Sim
  version. The code is isolated in `isaac_scenario_studio/app/isaac/` so those
  details can be refined without changing the GUI or schema.
- Example scenarios contain placeholder USD paths and will fail validation until
  you replace them with real local files.

## TODO

- Add live runtime command transport using one of:
  - ROS 2 service
  - WebSocket
  - ZeroMQ
  - local command file watcher
- Expand RTX lidar templates with version-specific tested graph builders.
- Add multiple lidar editor rows.
- Add richer asset editing and scenario templates.
- Add automated tests for schema round-trip, validation, and launcher command
  construction.
