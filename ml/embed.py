from __future__ import annotations

import io
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

import numpy as np
import open_clip
import requests
import torch
from PIL import Image

from common import (
    DATA_DIR,
    IMAGE_CACHE_DIR,
    IMAGE_REQUEST_TIMEOUT_SECONDS,
    OPENCLIP_MODEL,
    OPENCLIP_PRETRAINED,
    connect_db,
    create_image_embedding_id,
    sha256,
    vector_literal,
    write_json_file,
)


@dataclass
class PostImageRecord:
    post_id: str
    image_url: str
    position: int


@dataclass
class StoredEmbeddingRecord:
    image_id: str
    post_id: str
    image_url: str
    position: int
    model_name: str
    embedding: list[float]


def fetch_posts_with_images(connection: Any) -> list[PostImageRecord]:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
              pi."postId",
              pi."url",
              pi."position"
            FROM "PostImage" pi
            ORDER BY pi."postId" ASC, pi."position" ASC
            """
        )
        rows = cursor.fetchall()

    return [
        PostImageRecord(
            post_id=row[0],
            image_url=row[1],
            position=int(row[2]),
        )
        for row in rows
    ]


def load_cached_or_remote_image(
    session: requests.Session, image_url: str
) -> Image.Image | None:
    cache_path = IMAGE_CACHE_DIR / sha256(image_url)

    if cache_path.exists():
        try:
            return Image.open(cache_path).convert("RGB")
        except Exception as error:
            print(f"Failed to decode cached image {image_url}: {error}")

    try:
        response = session.get(image_url, timeout=IMAGE_REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
    except Exception as error:
        print(f"Failed to download image {image_url}: {error}")
        return None

    try:
        image = Image.open(io.BytesIO(response.content)).convert("RGB")
    except Exception as error:
        print(f"Failed to decode image {image_url}: {error}")
        return None

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_bytes(response.content)
    return image


def replace_post_embeddings(
    connection: Any, post_id: str, records: list[StoredEmbeddingRecord]
) -> None:
    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute(
                'DELETE FROM "ImageEmbedding" WHERE "postId" = %s',
                (post_id,),
            )

            for record in records:
                cursor.execute(
                    """
                    INSERT INTO "ImageEmbedding"
                      ("id", "postId", "imageUrl", "position", "modelName", "embedding", "createdAt")
                    VALUES
                      (%s, %s, %s, %s, %s, %s::vector, NOW())
                    """,
                    (
                        record.image_id,
                        record.post_id,
                        record.image_url,
                        record.position,
                        record.model_name,
                        vector_literal(record.embedding),
                    ),
                )


def delete_post_embeddings(connection: Any, post_id: str) -> None:
    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute(
                'DELETE FROM "ImageEmbedding" WHERE "postId" = %s',
                (post_id,),
            )


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _, preprocess = open_clip.create_model_and_transforms(
        OPENCLIP_MODEL,
        pretrained=OPENCLIP_PRETRAINED,
    )
    model = model.to(device)
    model.eval()

    connection = connect_db()
    rows = fetch_posts_with_images(connection)
    grouped: dict[str, list[PostImageRecord]] = defaultdict(list)
    for row in rows:
        grouped[row.post_id].append(row)

    stored_records: list[dict[str, Any]] = []
    skipped_posts = 0
    stored_images = 0
    model_name = f"{OPENCLIP_MODEL}:{OPENCLIP_PRETRAINED}"

    with requests.Session() as session:
        for post_id, post_images in grouped.items():
            valid_images: list[tuple[PostImageRecord, Image.Image]] = []
            for post_image in post_images:
                image = load_cached_or_remote_image(session, post_image.image_url)
                if image is not None:
                    valid_images.append((post_image, image))

            if not valid_images:
                skipped_posts += 1
                delete_post_embeddings(connection, post_id)
                print(
                    f"Skipping post {post_id}: all image downloads or decodes failed."
                )
                continue

            image_tensor = torch.stack(
                [preprocess(image) for _, image in valid_images]
            ).to(device)

            with torch.no_grad():
                features = model.encode_image(image_tensor)
                features = features / features.norm(dim=-1, keepdim=True)

            vectors = features.cpu().numpy().astype(np.float32)
            records = [
                StoredEmbeddingRecord(
                    image_id=create_image_embedding_id(
                        post_image.post_id, post_image.position
                    ),
                    post_id=post_image.post_id,
                    image_url=post_image.image_url,
                    position=post_image.position,
                    model_name=model_name,
                    embedding=vector.tolist(),
                )
                for (post_image, _), vector in zip(valid_images, vectors, strict=True)
            ]

            replace_post_embeddings(connection, post_id, records)
            stored_images += len(records)
            print(f"Stored {len(records)} image embeddings for post {post_id}.")

            for record in records:
                stored_records.append(
                    {
                        "imageId": record.image_id,
                        "postId": record.post_id,
                        "imageUrl": record.image_url,
                        "position": record.position,
                        "modelName": record.model_name,
                        "embedding": record.embedding,
                    }
                )

    write_json_file(DATA_DIR / "image-embeddings.json", stored_records)
    print(
        f"Stored {stored_images} image embeddings in pgvector and wrote "
        f"{DATA_DIR / 'image-embeddings.json'}. Skipped {skipped_posts} posts."
    )


if __name__ == "__main__":
    main()
