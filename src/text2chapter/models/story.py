"""Story metadata models: characters, locations, world rules, art style."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    UNKNOWN = "unknown"


class Character(BaseModel):
    id: str = Field(..., description="Unique slug, e.g. 'jin-woo'")
    name: str
    aliases: list[str] = []
    gender: Gender = Gender.UNKNOWN
    age: str | None = None
    appearance: str = Field(..., description="Physical description for artist reference")
    personality: str = ""
    abilities: list[str] = []
    relationships: dict[str, str] = {}
    visual_notes: str = ""


class Location(BaseModel):
    id: str
    name: str
    description: str
    visual_reference: str = ""


class WorldRule(BaseModel):
    name: str
    description: str
    visual_manifestation: str = ""


class ArtStyle(BaseModel):
    overall: str = "manhwa"
    color_palette: str = ""
    line_style: str = ""
    reference_works: list[str] = []
    notes: str = ""


class StoryMetadata(BaseModel):
    title: str
    author: str = ""
    genre: list[str] = []
    themes: list[str] = []
    characters: list[Character] = []
    locations: list[Location] = []
    world_rules: list[WorldRule] = []
    art_style: ArtStyle = Field(default_factory=ArtStyle)
    synopsis: str = ""

    def get_character(self, character_id: str) -> Character | None:
        for c in self.characters:
            if c.id == character_id:
                return c
        return None

    def get_location(self, location_id: str) -> Location | None:
        for loc in self.locations:
            if loc.id == location_id:
                return loc
        return None
