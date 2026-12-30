"""Names and positions that turn camera IDs into places people recognise."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from orbit_edge.handover.models import Identifier, Topology

Position = Annotated[float, Field(ge=0, le=100)]
Name = Annotated[str, Field(min_length=1, max_length=60)]


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")


class CameraPlace(Contract):
    camera_id: Identifier
    name: Name
    x: Position
    y: Position


class HiddenArea(Contract):
    """The part of a route that no camera can see."""

    source_camera_id: Identifier
    target_camera_id: Identifier
    name: Name


class Site(Contract):
    name: Name = "Unnamed site"
    cameras: tuple[CameraPlace, ...] = Field(default=(), max_length=128)
    hidden_areas: tuple[HiddenArea, ...] = Field(default=(), max_length=1024)

    @model_validator(mode="after")
    def unique_cameras(self):
        if len({camera.camera_id for camera in self.cameras}) != len(self.cameras):
            raise ValueError("camera placed twice")
        return self

    def camera_name(self, camera_id: str) -> str:
        return next((c.name for c in self.cameras if c.camera_id == camera_id), camera_id)

    def hidden_area(self, source: str, target: str) -> str | None:
        return next(
            (
                area.name
                for area in self.hidden_areas
                if (area.source_camera_id, area.target_camera_id) == (source, target)
            ),
            None,
        )


class SiteFile(Contract):
    """One JSON file holds the routes and, optionally, the site plan."""

    site: Site = Site()

    @classmethod
    def load(cls, text: str) -> tuple[Topology, Site]:
        return Topology.model_validate_json(text), cls.model_validate_json(text).site


def site_view(site: Site, topology: Topology) -> dict:
    return {
        "name": site.name,
        "cameras": [camera.model_dump() for camera in site.cameras],
        "routes": [
            {
                "source": edge.source_camera_id,
                "target": edge.target_camera_id,
                "hidden_area": site.hidden_area(edge.source_camera_id, edge.target_camera_id),
                "max_ms": edge.transit_max_ms,
            }
            for edge in topology.edges
        ],
    }
