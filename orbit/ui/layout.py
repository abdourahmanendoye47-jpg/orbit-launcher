from __future__ import annotations

import math
from dataclasses import dataclass


VALID_LAYOUTS = frozenset({"radial", "orbit", "tree"})


@dataclass(frozen=True)
class LayoutConfig:
    engine: str = "radial"
    anchor: str = "center"
    margin: float = 60.0
    radius: float = 185.0
    start_angle: float = -90.0
    angular_velocity: float = 24.0
    tree_direction: str = "right"
    tree_indent: float = 165.0
    tree_gap: float = 104.0
    tree_child_indent: float = 135.0
    tree_child_gap: float = 52.0
    compact_enabled: bool = True
    compact_modifier: str = "CTRL"
    compact_behavior: str = "hub"
    animation_seconds: float = 0.26
    leave_delay_ms: int = 120
    child_stagger: float = 0.08

    def normalized_engine(self) -> str:
        return self.engine if self.engine in VALID_LAYOUTS else "radial"


class LayoutEngine:
    """Compute hub, menu and child geometry without owning GTK widgets."""

    def __init__(self, config: LayoutConfig, width: float, height: float):
        self.config = config
        self.width = width
        self.height = height
        self.phase = 0.0

    @property
    def engine(self) -> str:
        return self.config.normalized_engine()

    def hub_center(self, hub_size: float) -> tuple[float, float]:
        margin = self.config.margin
        anchor = self.config.anchor.replace("-", "_").lower()
        cx = self.width / 2
        cy = self.height / 2
        if anchor in {"top_left", "topleft"}:
            return margin + hub_size / 2, margin + hub_size / 2
        if anchor in {"top_right", "topright"}:
            return self.width - margin - hub_size / 2, margin + hub_size / 2
        if anchor in {"bottom_left", "bottomleft"}:
            return margin + hub_size / 2, self.height - margin - hub_size / 2
        if anchor in {"bottom_right", "bottomright"}:
            return self.width - margin - hub_size / 2, self.height - margin - hub_size / 2
        return cx, cy

    def menu_center(
        self,
        menu,
        index: int,
        total: int,
        hub_size: float,
        node_w: float,
        node_h: float,
    ) -> tuple[float, float]:
        hx, hy = self.hub_center(hub_size)

        if self.engine == "orbit":
            if total <= 0:
                return hx, hy
            angle = math.radians(self.config.start_angle + self.phase + (360.0 / total) * index)
            return (
                hx + self.config.radius * math.cos(angle),
                hy + self.config.radius * math.sin(angle),
            )

        if self.engine == "tree":
            direction = -1 if self.config.tree_direction.lower() == "left" else 1
            center_offset = (index - (total - 1) / 2) * self.config.tree_gap
            return (
                hx + direction * self.config.tree_indent,
                hy + center_offset,
            )

        # Radial is also the fallback and preserves Orbit's familiar triangular layout.
        angles = (-90.0, 30.0, 150.0)
        if total <= len(angles):
            angle = angles[index]
        else:
            angle = -90.0 + (360.0 / total) * index
        radius = self.config.radius
        rad = math.radians(angle)
        return (
            hx + radius * math.cos(rad),
            hy + radius * math.sin(rad),
        )

    def child_center(
        self,
        menu,
        menu_index: int,
        menu_total: int,
        child_index: int,
        child_total: int,
        hub_size: float,
        node_w: float,
        node_h: float,
        child_w: float,
        child_h: float,
        progress: float,
        compact: bool,
    ) -> tuple[float, float]:
        menu_cx, menu_cy = self.menu_center(
            menu, menu_index, menu_total, hub_size, node_w, node_h
        )

        if compact and self.config.compact_behavior == "hub":
            return self.hub_center(hub_size)

        if self.engine == "tree":
            direction = -1 if self.config.tree_direction.lower() == "left" else 1
            offset = (child_index - (child_total - 1) / 2) * self.config.tree_child_gap
            return (
                menu_cx + direction * self.config.tree_child_indent * progress,
                menu_cy + offset,
            )

        if child_total <= 1:
            relative_angle = 0.0
        else:
            spread = 64.0
            relative_angle = -spread + (2 * spread) * child_index / (child_total - 1)

        if self.engine == "orbit":
            angle = math.atan2(menu_cy - self.hub_center(hub_size)[1], menu_cx - self.hub_center(hub_size)[0])
            angle += math.radians(relative_angle)
        elif self.engine == "compact":
            angle = math.radians(-90 + (360.0 / max(child_total, 1)) * child_index)
        else:
            # Children point away from the hub. Add a small fan around that direction.
            hx, hy = self.hub_center(hub_size)
            angle = math.atan2(menu_cy - hy, menu_cx - hx) + math.radians(relative_angle)

        distance = menu.radius * progress
        return (
            menu_cx + distance * math.cos(angle),
            menu_cy + distance * math.sin(angle),
        )
