"""Shared test fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES_DIR


@pytest.fixture
def sample_metadata_path(fixtures_dir: Path) -> Path:
    return fixtures_dir / "sample_metadata.toml"


@pytest.fixture
def sample_text_path(fixtures_dir: Path) -> Path:
    return fixtures_dir / "sample_novel_excerpt.txt"


@pytest.fixture
def sample_text(sample_text_path: Path) -> str:
    return sample_text_path.read_text(encoding="utf-8")


@pytest.fixture
def sample_metadata(sample_metadata_path: Path):
    import tomli
    from text2chapter.models.story import StoryMetadata

    with open(sample_metadata_path, "rb") as f:
        data = tomli.load(f)
    return StoryMetadata.model_validate(data)
