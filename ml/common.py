from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse

import psycopg


REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
IMAGE_CACHE_DIR = DATA_DIR / "image-cache"

DATABASE_URL = os.environ["DATABASE_URL"]
OPENCLIP_MODEL = os.environ.get("OPENCLIP_MODEL", "ViT-B-32")
OPENCLIP_PRETRAINED = os.environ.get(
    "OPENCLIP_PRETRAINED", "laion2b_s34b_b79k"
)
DISCOVERY_NEIGHBOR_LIMIT = int(os.environ.get("DISCOVERY_NEIGHBOR_LIMIT", "20"))
DISCOVERY_DISTANCE_THRESHOLD = float(
    os.environ.get("DISCOVERY_DISTANCE_THRESHOLD", "0.2")
)
MIN_CLUSTER_SIZE = int(os.environ.get("MIN_CLUSTER_SIZE", "2"))
IMAGE_REQUEST_TIMEOUT_SECONDS = int(
    os.environ.get("IMAGE_REQUEST_TIMEOUT_SECONDS", "30")
)


def connect_db() -> psycopg.Connection[Any]:
    parsed = urlparse(DATABASE_URL)

    params = dict(parse_qsl(parsed.query))
    params.pop("schema", None)

    clean_url = urlunparse(
        parsed._replace(query=urlencode(params))
    )

    return psycopg.connect(clean_url)


def create_image_embedding_id(post_id: str, position: int) -> str:
    return hashlib.sha256(f"{post_id}:{position}".encode("utf-8")).hexdigest()


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def vector_literal(values: list[float]) -> str:
    return "[" + ",".join(str(value) for value in values) + "]"


def write_json_file(file_path: Path, value: Any) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
