from __future__ import annotations

import json
import sys
from typing import Any

from common import connect_db


def get_image(connection: Any, image_id: str) -> dict[str, Any] | None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
              "id",
              "postId",
              "imageUrl"
            FROM "ImageEmbedding"
            WHERE "id" = %s
            LIMIT 1
            """,
            (image_id,),
        )
        row = cursor.fetchone()

    if row is None:
        return None

    return {
        "imageId": row[0],
        "postId": row[1],
        "imageUrl": row[2],
    }


def find_nearest_images(
    connection: Any, image_id: str, limit: int
) -> list[dict[str, Any]]:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            WITH source AS (
              SELECT "embedding"
              FROM "ImageEmbedding"
              WHERE "id" = %s
            )
            SELECT
              ie."id" AS "imageId",
              ie."postId" AS "postId",
              ie."imageUrl" AS "imageUrl",
              (ie."embedding" <=> source."embedding") AS "distance"
            FROM "ImageEmbedding" ie, source
            WHERE ie."id" <> %s
            ORDER BY ie."embedding" <=> source."embedding" ASC
            LIMIT %s
            """,
            (image_id, image_id, limit),
        )
        rows = cursor.fetchall()

    return [
        {
            "imageId": row[0],
            "postId": row[1],
            "imageUrl": row[2],
            "distance": float(row[3]),
            "similarity": 1 - float(row[3]),
        }
        for row in rows
    ]


def main() -> None:
    if len(sys.argv) < 2 or not sys.argv[1]:
        raise SystemExit(
            "Usage:\n  npm run search:image-similar -- <imageId> [limit]"
        )

    image_id = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    connection = connect_db()

    source = get_image(connection, image_id)
    if source is None:
        raise SystemExit(f"No stored image embedding found for image {image_id}.")

    print(
        json.dumps(
            {
                "queryImageId": image_id,
                "source": source,
                "results": find_nearest_images(connection, image_id, limit),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
