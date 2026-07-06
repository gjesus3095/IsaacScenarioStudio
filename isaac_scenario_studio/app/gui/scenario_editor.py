"""Form widgets for editing ScenarioConfig objects."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from isaac_scenario_studio.app.core.scenario_schema import (
    AssetConfig,
    LightConfig,
    PoseConfig,
    ResetBehaviorConfig,
    RobotConfig,
    ScenarioConfig,
    SensorConfig,
    SimulationConfig,
)


class ScenarioEditor(QWidget):
    """Edit a scenario in form and table widgets."""

    ASSET_COLUMNS = [
        "name",
        "usd_path",
        "prim_path",
        "source_prim",
        "position",
        "rotation_rpy",
        "scale",
        "reset_enabled",
        "reset_mode",
    ]
    LIGHT_COLUMNS = ["name", "type", "intensity", "color"]

    def __init__(self):
        super().__init__()
        self.scenario_name_edit = QLineEdit("test_scene")
        self.headless_check = QCheckBox()
        self.use_ros2_check = QCheckBox()
        self.use_sim_time_check = QCheckBox()
        self.physics_dt_edit = QLineEdit("0.005")
        self.rendering_dt_edit = QLineEdit("0.05")
        self.duration_edit = QLineEdit("10000.0")

        self.robot_name_edit = QLineEdit("robee")
        self.robot_usd_edit = QLineEdit()
        self.robot_prim_edit = QLineEdit("/World/Robot")
        self.robot_position_edit = QLineEdit("0.0, 0.0, 0.0")
        self.robot_rotation_edit = QLineEdit("0.0, 0.0, 0.0")

        self.asset_table = QTableWidget(0, len(self.ASSET_COLUMNS))
        self.asset_table.setHorizontalHeaderLabels(self.ASSET_COLUMNS)
        self.asset_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.light_table = QTableWidget(0, len(self.LIGHT_COLUMNS))
        self.light_table.setHorizontalHeaderLabels(self.LIGHT_COLUMNS)
        self.light_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.sensor_name_edit = QLineEdit("front_lidar")
        self.sensor_parent_edit = QLineEdit("/World/Robot/base_link")
        self.sensor_prim_edit = QLineEdit("/World/Robot/front_lidar")
        self.sensor_frame_edit = QLineEdit("laser_frame_HF")
        self.sensor_topic_edit = QLineEdit("/scanHF")
        self.sensor_laserscan_check = QCheckBox()
        self.sensor_pointcloud_check = QCheckBox()
        self.sensor_position_edit = QLineEdit("0.3, 0.0, 0.8")
        self.sensor_rotation_edit = QLineEdit("0.0, 0.0, 0.0")

        self._build_layout()
        self.set_scenario(ScenarioConfig())

    def get_scenario(self) -> ScenarioConfig:
        """Build a ScenarioConfig from the current widget state."""
        return ScenarioConfig(
            scenario_name=self.scenario_name_edit.text().strip() or "test_scene",
            simulation=SimulationConfig(
                headless=self.headless_check.isChecked(),
                use_ros2=self.use_ros2_check.isChecked(),
                use_sim_time=self.use_sim_time_check.isChecked(),
                physics_dt=_to_float(self.physics_dt_edit.text(), 0.005),
                rendering_dt=_to_float(self.rendering_dt_edit.text(), 0.05),
                duration_seconds=_to_float(self.duration_edit.text(), 10000.0),
            ),
            robot=RobotConfig(
                name=self.robot_name_edit.text().strip() or "robot",
                usd_path=self.robot_usd_edit.text().strip(),
                prim_path=self.robot_prim_edit.text().strip(),
                pose=PoseConfig(
                    position=_parse_float_list(self.robot_position_edit.text(), [0.0, 0.0, 0.0]),
                    rotation_rpy=_parse_float_list(self.robot_rotation_edit.text(), [0.0, 0.0, 0.0]),
                ),
            ),
            assets=self._assets_from_table(),
            lights=self._lights_from_table(),
            sensors=self._sensors_from_form(),
        )

    def set_scenario(self, scenario: ScenarioConfig) -> None:
        """Populate widgets from a ScenarioConfig."""
        self.scenario_name_edit.setText(scenario.scenario_name)
        self.headless_check.setChecked(bool(scenario.simulation.headless))
        self.use_ros2_check.setChecked(bool(scenario.simulation.use_ros2))
        self.use_sim_time_check.setChecked(bool(scenario.simulation.use_sim_time))
        self.physics_dt_edit.setText(str(scenario.simulation.physics_dt))
        self.rendering_dt_edit.setText(str(scenario.simulation.rendering_dt))
        self.duration_edit.setText(str(scenario.simulation.duration_seconds))

        self.robot_name_edit.setText(scenario.robot.name)
        self.robot_usd_edit.setText(scenario.robot.usd_path)
        self.robot_prim_edit.setText(scenario.robot.prim_path)
        self.robot_position_edit.setText(_format_list(scenario.robot.pose.position))
        self.robot_rotation_edit.setText(_format_list(scenario.robot.pose.rotation_rpy))

        self.asset_table.setRowCount(0)
        for asset in scenario.assets:
            self._append_asset(asset)

        self.light_table.setRowCount(0)
        for light in scenario.lights:
            self._append_light(light)

        sensor = scenario.sensors[0] if scenario.sensors else SensorConfig()
        self.sensor_name_edit.setText(sensor.name)
        self.sensor_parent_edit.setText(sensor.parent_prim)
        self.sensor_prim_edit.setText(sensor.prim_path)
        self.sensor_frame_edit.setText(sensor.frame_id)
        self.sensor_topic_edit.setText(sensor.topic)
        self.sensor_laserscan_check.setChecked(bool(sensor.publish_laserscan))
        self.sensor_pointcloud_check.setChecked(bool(sensor.publish_pointcloud))
        self.sensor_position_edit.setText(_format_list(sensor.pose.position))
        self.sensor_rotation_edit.setText(_format_list(sensor.pose.rotation_rpy))

    def _build_layout(self) -> None:
        """Create the editor layout."""
        root = QVBoxLayout(self)
        root.addWidget(self._simulation_group())
        root.addWidget(self._robot_group())
        root.addWidget(self._asset_group())
        root.addWidget(self._light_group())
        root.addWidget(self._sensor_group())

    def _simulation_group(self) -> QGroupBox:
        group = QGroupBox("Scenario and simulation")
        form = QFormLayout(group)
        form.addRow("Scenario name", self.scenario_name_edit)
        form.addRow("Headless", self.headless_check)
        form.addRow("Use ROS 2", self.use_ros2_check)
        form.addRow("Use sim time", self.use_sim_time_check)
        form.addRow("Physics dt", self.physics_dt_edit)
        form.addRow("Rendering dt", self.rendering_dt_edit)
        form.addRow("Duration seconds", self.duration_edit)
        return group

    def _robot_group(self) -> QGroupBox:
        group = QGroupBox("Robot")
        form = QFormLayout(group)
        pick_button = QPushButton("Browse")
        pick_button.clicked.connect(lambda: self._pick_file(self.robot_usd_edit))
        row = QHBoxLayout()
        row.addWidget(self.robot_usd_edit)
        row.addWidget(pick_button)
        form.addRow("Name", self.robot_name_edit)
        form.addRow("USD path", row)
        form.addRow("Prim path", self.robot_prim_edit)
        form.addRow("Position x,y,z", self.robot_position_edit)
        form.addRow("Rotation r,p,y", self.robot_rotation_edit)
        return group

    def _asset_group(self) -> QGroupBox:
        group = QGroupBox("Assets")
        add_button = QPushButton("Add Asset")
        remove_button = QPushButton("Remove Selected")
        add_button.clicked.connect(lambda: self._append_asset(AssetConfig()))
        remove_button.clicked.connect(lambda: self.asset_table.removeRow(self.asset_table.currentRow()))
        buttons = QHBoxLayout()
        buttons.addWidget(add_button)
        buttons.addWidget(remove_button)
        layout = QVBoxLayout(group)
        layout.addLayout(buttons)
        layout.addWidget(self.asset_table)
        return group

    def _light_group(self) -> QGroupBox:
        group = QGroupBox("Lights")
        add_button = QPushButton("Add Light")
        remove_button = QPushButton("Remove Selected")
        add_button.clicked.connect(lambda: self._append_light(LightConfig()))
        remove_button.clicked.connect(lambda: self.light_table.removeRow(self.light_table.currentRow()))
        buttons = QHBoxLayout()
        buttons.addWidget(add_button)
        buttons.addWidget(remove_button)
        layout = QVBoxLayout(group)
        layout.addLayout(buttons)
        layout.addWidget(self.light_table)
        return group

    def _sensor_group(self) -> QGroupBox:
        group = QGroupBox("RTX lidar")
        grid = QGridLayout(group)
        grid.addWidget(self.sensor_name_edit, 0, 1)
        grid.addWidget(self.sensor_parent_edit, 1, 1)
        grid.addWidget(self.sensor_prim_edit, 2, 1)
        grid.addWidget(self.sensor_frame_edit, 3, 1)
        grid.addWidget(self.sensor_topic_edit, 4, 1)
        grid.addWidget(self.sensor_laserscan_check, 5, 1)
        grid.addWidget(self.sensor_pointcloud_check, 6, 1)
        grid.addWidget(self.sensor_position_edit, 7, 1)
        grid.addWidget(self.sensor_rotation_edit, 8, 1)
        for row, label in enumerate(
            [
                "Name",
                "Parent prim",
                "Prim path",
                "Frame ID",
                "Topic",
                "Publish LaserScan",
                "Publish PointCloud",
                "Position x,y,z",
                "Rotation r,p,y",
            ]
        ):
            label_edit = QLineEdit(label)
            label_edit.setReadOnly(True)
            grid.addWidget(label_edit, row, 0)
        return group

    def _append_asset(self, asset: AssetConfig) -> None:
        row = self.asset_table.rowCount()
        self.asset_table.insertRow(row)
        values = [
            asset.name,
            asset.usd_path,
            asset.prim_path,
            asset.source_prim_path or ", ".join(asset.source_prim_candidates),
            _format_list(asset.pose.position),
            _format_list(asset.pose.rotation_rpy),
            _format_list(asset.pose.scale),
            str(asset.reset_behavior.enabled),
            asset.reset_behavior.mode,
        ]
        for col, value in enumerate(values):
            self.asset_table.setItem(row, col, QTableWidgetItem(value))

    def _append_light(self, light: LightConfig) -> None:
        row = self.light_table.rowCount()
        self.light_table.insertRow(row)
        values = [light.name, light.type, str(light.intensity), _format_list(light.color)]
        for col, value in enumerate(values):
            self.light_table.setItem(row, col, QTableWidgetItem(value))

    def _assets_from_table(self) -> list[AssetConfig]:
        assets: list[AssetConfig] = []
        for row in range(self.asset_table.rowCount()):
            values = [self._table_text(self.asset_table, row, col) for col in range(len(self.ASSET_COLUMNS))]
            assets.append(
                AssetConfig(
                    name=values[0] or "asset",
                    usd_path=values[1],
                    prim_path=values[2],
                    source_prim_path=_first_csv_value(values[3]),
                    source_prim_candidates=_parse_string_list(values[3]),
                    pose=PoseConfig(
                        position=_parse_float_list(values[4], [0.0, 0.0, 0.0]),
                        rotation_rpy=_parse_float_list(values[5], [0.0, 0.0, 0.0]),
                        scale=_parse_float_list(values[6], [1.0, 1.0, 1.0]),
                    ),
                    reset_behavior=ResetBehaviorConfig(
                        enabled=values[7].lower() in ("true", "1", "yes", "y"),
                        mode=values[8] or "delete_and_respawn",
                    ),
                )
            )
        return assets

    def _lights_from_table(self) -> list[LightConfig]:
        lights: list[LightConfig] = []
        for row in range(self.light_table.rowCount()):
            values = [self._table_text(self.light_table, row, col) for col in range(len(self.LIGHT_COLUMNS))]
            lights.append(
                LightConfig(
                    name=values[0] or "light",
                    type=values[1] or "dome",
                    intensity=_to_float(values[2], 500.0),
                    color=_parse_float_list(values[3], [1.0, 1.0, 1.0]),
                )
            )
        return lights

    def _sensors_from_form(self) -> list[SensorConfig]:
        if not self.sensor_name_edit.text().strip() and not self.sensor_prim_edit.text().strip():
            return []
        return [
            SensorConfig(
                name=self.sensor_name_edit.text().strip() or "front_lidar",
                parent_prim=self.sensor_parent_edit.text().strip(),
                prim_path=self.sensor_prim_edit.text().strip(),
                frame_id=self.sensor_frame_edit.text().strip(),
                topic=self.sensor_topic_edit.text().strip(),
                publish_laserscan=self.sensor_laserscan_check.isChecked(),
                publish_pointcloud=self.sensor_pointcloud_check.isChecked(),
                pose=PoseConfig(
                    position=_parse_float_list(self.sensor_position_edit.text(), [0.0, 0.0, 0.0]),
                    rotation_rpy=_parse_float_list(self.sensor_rotation_edit.text(), [0.0, 0.0, 0.0]),
                ),
            )
        ]

    @staticmethod
    def _table_text(table: QTableWidget, row: int, col: int) -> str:
        item = table.item(row, col)
        return item.text().strip() if item is not None else ""

    def _pick_file(self, target: QLineEdit) -> None:
        selected, _ = QFileDialog.getOpenFileName(self, "Select USD file", str(Path.home()), "USD files (*.usd *.usda *.usdc);;All files (*)")
        if selected:
            target.setText(selected)


def _parse_float_list(value: str, default: list[float]) -> list[float]:
    """Parse comma-separated floats with a fallback default."""
    try:
        parts = [float(part.strip()) for part in value.replace("[", "").replace("]", "").split(",") if part.strip()]
    except ValueError:
        return list(default)
    return parts if parts else list(default)


def _format_list(values: list[float]) -> str:
    """Format a numeric list for line edits and table cells."""
    return ", ".join(str(value) for value in values)


def _to_float(value: str, default: float) -> float:
    """Parse a float field with fallback."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_string_list(value: str) -> list[str]:
    """Parse comma-separated strings, preserving only non-empty values."""
    return [part.strip() for part in value.split(",") if part.strip()]


def _first_csv_value(value: str) -> str:
    """Return the first comma-separated value for backward-compatible scalar use."""
    values = _parse_string_list(value)
    return values[0] if values else ""
