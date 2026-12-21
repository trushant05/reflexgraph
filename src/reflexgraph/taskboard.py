"""Physical geometry model for the 3xSFP + 3xSC Datacenter Optics Taskboard.

Encodes exact MSA SFF-8432 SFP/SFP+ cage dimensions (``13.9 x 9.2 mm``) and
IEC 61754-4 keyed SC optical adapter dimensions (``9.4 x 9.4 mm``) across three
progressive bays on a compact ``180 x 120 x 28 mm`` 3D-printed taskboard.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

ConnectorType = Literal["SFP", "SC"]
BayGroup = Literal["bay1_nominal", "bay2_tight_fit", "bay3_crowded"]


@dataclass(frozen=True)
class ConnectorSpec:
    """Physical mechanical spec for a datacenter optical connector."""

    connector: ConnectorType
    standard: str
    width_mm: float
    height_mm: float
    insert_depth_mm: float
    latch_depth_mm: float
    chamfer_bevel_mm: float
    nominal_insert_force_n: float
    module_mass_kg: float
    keyed: bool
    key_tol_nominal_deg: float
    key_tol_tight_deg: float

    def to_dict(self) -> dict[str, Any]:
        """Return dictionary representation."""
        return asdict(self)


SFP_SPEC = ConnectorSpec(
    connector="SFP",
    standard="MSA SFF-8432",
    width_mm=13.9,
    height_mm=9.2,
    insert_depth_mm=14.5,
    latch_depth_mm=14.0,
    chamfer_bevel_mm=0.60,
    nominal_insert_force_n=3.4,
    module_mass_kg=0.032,
    keyed=False,
    key_tol_nominal_deg=4.5,
    key_tol_tight_deg=2.0,
)

SC_SPEC = ConnectorSpec(
    connector="SC",
    standard="IEC 61754-4 Keyed SC",
    width_mm=9.4,
    height_mm=9.4,
    insert_depth_mm=11.0,
    latch_depth_mm=10.6,
    chamfer_bevel_mm=0.45,
    nominal_insert_force_n=2.9,
    module_mass_kg=0.018,
    keyed=True,
    key_tol_nominal_deg=2.5,
    key_tol_tight_deg=1.2,
)

CONNECTOR_SPECS: dict[ConnectorType, ConnectorSpec] = {
    "SFP": SFP_SPEC,
    "SC": SC_SPEC,
}


@dataclass(frozen=True)
class NeighborBBox:
    """Axis-aligned obstacle box representing an adjacent populated optic + fiber boot."""

    label: str
    center_offset_mm: tuple[float, float, float]
    size_mm: tuple[float, float, float]

    def to_dict(self) -> dict[str, Any]:
        """Serialize neighbor bounding box."""
        return {
            "label": self.label,
            "center_offset_mm": list(self.center_offset_mm),
            "size_mm": list(self.size_mm),
        }


@dataclass(frozen=True)
class BaySpec:
    """One physical receptacle bay on the 3xSFP + 3xSC taskboard."""

    bay_id: str
    bay_group: BayGroup
    connector: ConnectorType
    pose_mm: tuple[float, float, float]
    clearance_mm: float
    friction_mu: float
    neighbor_pitch_mm: float
    occupied_neighbors: int = 0
    neighbor_boot_height_mm: float = 22.0
    occupied_neighbor_bboxes: list[NeighborBBox] = field(default_factory=list)

    @property
    def spec(self) -> ConnectorSpec:
        """Return the mechanical connector specification for this bay."""
        return CONNECTOR_SPECS[self.connector]

    @property
    def key_tolerance_deg(self) -> float:
        """Effective angular tolerance for engagement."""
        if self.clearance_mm <= 0.18:
            return self.spec.key_tol_tight_deg
        return self.spec.key_tol_nominal_deg

    def to_dict(self) -> dict[str, Any]:
        """Serialize bay spec to JSON-compatible dictionary."""
        return {
            "bay_id": self.bay_id,
            "bay_group": self.bay_group,
            "connector": self.connector,
            "pose_mm": list(self.pose_mm),
            "clearance_mm": self.clearance_mm,
            "friction_mu": self.friction_mu,
            "neighbor_pitch_mm": self.neighbor_pitch_mm,
            "occupied_neighbors": self.occupied_neighbors,
            "neighbor_boot_height_mm": self.neighbor_boot_height_mm,
            "occupied_neighbor_bboxes": [nb.to_dict() for nb in self.occupied_neighbor_bboxes],
            "aperture_mm": [self.spec.width_mm, self.spec.height_mm],
            "insert_depth_mm": self.spec.insert_depth_mm,
        }


@dataclass
class TaskboardModel:
    """Complete 3xSFP + 3xSC taskboard geometry and captured ZED scene metadata."""

    name: str = "3xSFP + 3xSC AI-for-Industry Datacenter Optics Taskboard"
    dimensions_mm: tuple[float, float, float] = (180.0, 120.0, 28.0)
    bays: dict[str, BaySpec] = field(default_factory=dict)
    sensor_meta: dict[str, Any] = field(default_factory=dict)
    captured_failure_traces: dict[str, dict[str, Any]] = field(default_factory=dict)

    def get_bay(self, bay_id: str) -> BaySpec:
        """Fetch a bay by ID or raise a descriptive KeyError."""
        if bay_id not in self.bays:
            valid = ", ".join(sorted(self.bays))
            raise KeyError(f"Unknown bay_id '{bay_id}'. Valid bays: {valid}")
        return self.bays[bay_id]

    def bay_ids_by_group(self, group: BayGroup) -> list[str]:
        """Return ordered bay IDs belonging to a bay difficulty group."""
        return [bid for bid, bay in self.bays.items() if bay.bay_group == group]

    def to_summary_dict(self) -> dict[str, Any]:
        """Return compact taskboard summary suitable for CLI/agent payloads."""
        return {
            "name": self.name,
            "dimensions_mm": list(self.dimensions_mm),
            "bay_count": len(self.bays),
            "connectors": {
                "SFP": f"{SFP_SPEC.width_mm}x{SFP_SPEC.height_mm} mm (depth {SFP_SPEC.insert_depth_mm} mm)",
                "SC": f"{SC_SPEC.width_mm}x{SC_SPEC.height_mm} mm keyed (depth {SC_SPEC.insert_depth_mm} mm)",
            },
            "bays": [
                {
                    "bay_id": bay.bay_id,
                    "group": bay.bay_group,
                    "connector": bay.connector,
                    "clearance_mm": bay.clearance_mm,
                    "friction_mu": bay.friction_mu,
                    "neighbor_pitch_mm": bay.neighbor_pitch_mm,
                    "occupied_neighbors": bay.occupied_neighbors,
                }
                for bay in self.bays.values()
            ],
        }


def default_scene_asset_path() -> Path:
    """Resolve the bundled captured ZED X Nano 3xSFP+3xSC scene JSON asset."""
    repo_root = Path(__file__).resolve().parents[2]
    return repo_root / "assets" / "sample_zed_taskboard_scene.json"


def build_default_taskboard(scene_path: str | Path | None = None) -> TaskboardModel:
    """Construct a :class:`TaskboardModel` from the bundled or custom ZED scene JSON."""
    path = Path(scene_path) if scene_path is not None else default_scene_asset_path()
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))
        bays: dict[str, BaySpec] = {}
        for item in raw.get("bays", []):
            bboxes = [
                NeighborBBox(
                    label=str(nb["label"]),
                    center_offset_mm=tuple(float(v) for v in nb["center_offset_mm"]),  # type: ignore[arg-type]
                    size_mm=tuple(float(v) for v in nb["size_mm"]),  # type: ignore[arg-type]
                )
                for nb in item.get("occupied_neighbor_bboxes", [])
            ]
            bay = BaySpec(
                bay_id=str(item["bay_id"]),
                bay_group=item["bay_group"],
                connector=item["connector"],
                pose_mm=tuple(float(v) for v in item["pose_mm"]),  # type: ignore[arg-type]
                clearance_mm=float(item["clearance_mm"]),
                friction_mu=float(item["friction_mu"]),
                neighbor_pitch_mm=float(item["neighbor_pitch_mm"]),
                occupied_neighbors=int(item.get("occupied_neighbors", 0)),
                neighbor_boot_height_mm=22.0,
                occupied_neighbor_bboxes=bboxes,
            )
            bays[bay.bay_id] = bay
        dims = raw.get("taskboard", {}).get("dimensions_mm", [180.0, 120.0, 28.0])
        return TaskboardModel(
            name=str(raw.get("taskboard", {}).get("name", TaskboardModel.name)),
            dimensions_mm=(float(dims[0]), float(dims[1]), float(dims[2])),
            bays=bays,
            sensor_meta=dict(raw.get("sensor", {})),
            captured_failure_traces=dict(raw.get("captured_failure_traces", {})),
        )

    # Fallback programmatic taskboard if asset file is absent
    fallback_bays = {
        "bay1_sfp": BaySpec("bay1_sfp", "bay1_nominal", "SFP", (-55.0, 26.0, 28.0), 0.40, 0.42, 28.0, 0),
        "bay1_sc": BaySpec("bay1_sc", "bay1_nominal", "SC", (-55.0, -26.0, 28.0), 0.40, 0.42, 28.0, 0),
        "bay2_sfp": BaySpec("bay2_sfp", "bay2_tight_fit", "SFP", (0.0, 26.0, 28.0), 0.15, 0.16, 24.0, 0),
        "bay2_sc": BaySpec("bay2_sc", "bay2_tight_fit", "SC", (0.0, -26.0, 28.0), 0.15, 0.18, 24.0, 0),
        "bay3_sfp": BaySpec(
            "bay3_sfp",
            "bay3_crowded",
            "SFP",
            (55.0, 26.0, 28.0),
            0.25,
            0.34,
            4.0,
            2,
            22.0,
            [
                NeighborBBox("neighbor_sfp_left", (-17.9, 0.0, 11.0), (13.9, 9.2, 22.0)),
                NeighborBBox("neighbor_sfp_right", (17.9, 0.0, 11.0), (13.9, 9.2, 22.0)),
            ],
        ),
        "bay3_sc": BaySpec(
            "bay3_sc",
            "bay3_crowded",
            "SC",
            (55.0, -26.0, 28.0),
            0.25,
            0.34,
            4.0,
            2,
            22.0,
            [
                NeighborBBox("neighbor_sc_left", (-13.4, 0.0, 11.0), (9.4, 9.4, 22.0)),
                NeighborBBox("neighbor_sc_right", (13.4, 0.0, 11.0), (9.4, 9.4, 22.0)),
            ],
        ),
    }
    return TaskboardModel(bays=fallback_bays)
