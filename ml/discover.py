from __future__ import annotations

from collections import defaultdict
from collections import deque
import json
from typing import Any

from common import (
    DATA_DIR,
    DISCOVERY_NEIGHBOR_LIMIT,
    MIN_CLUSTER_SIZE,
    connect_db,
    write_json_file,
)

def fetch_post_ids(connection: Any) -> list[str]:
    with connection.cursor() as cursor:
        cursor.execute(
            'SELECT DISTINCT "postId" FROM "ImageEmbedding" ORDER BY "postId" ASC'
        )
        rows = cursor.fetchall()

    return [row[0] for row in rows]


def fetch_images(connection: Any) -> list[dict[str, Any]]:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
              "id",
              "postId",
              "imageUrl",
              "position"
            FROM "ImageEmbedding"
            ORDER BY "postId" ASC, "position" ASC
            """
        )
        rows = cursor.fetchall()

    return [
        {
            "imageId": row[0],
            "postId": row[1],
            "imageUrl": row[2],
            "position": int(row[3]),
        }
        for row in rows
    ]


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
        }
        for row in rows
    ]


def build_post_graph(connection: Any) -> dict[str, Any]:
    nodes = fetch_post_ids(connection)
    images = fetch_images(connection)
    best_distance_by_source_post: dict[str, dict[str, float]] = defaultdict(dict)
    edge_map: dict[tuple[str, str], float] = {}

    for image in images:
        neighbors = find_nearest_images(
            connection, image["imageId"], DISCOVERY_NEIGHBOR_LIMIT
        )

        for neighbor in neighbors:
            if neighbor["postId"] == image["postId"]:
                continue

            if neighbor["distance"] > 0.2:
                continue

            current_distance = best_distance_by_source_post[image["postId"]].get(
                neighbor["postId"]
            )
            if current_distance is None or neighbor["distance"] < current_distance:
                best_distance_by_source_post[image["postId"]][neighbor["postId"]] = (
                    neighbor["distance"]
                )

    for source_post_id, target_map in best_distance_by_source_post.items():
        for target_post_id, distance in target_map.items():
            normalized = tuple(sorted((source_post_id, target_post_id)))
            if normalized[0] == normalized[1]:
                continue
            existing = edge_map.get(normalized)
            if existing is None or distance < existing:
                edge_map[normalized] = distance

    edges = [
        {
            "sourcePostId": source_post_id,
            "targetPostId": target_post_id,
            "distance": distance,
        }
        for (source_post_id, target_post_id), distance in sorted(edge_map.items())
    ]
    print("edges:", len(edges))
    print(edges[:20])
    return {"nodes": nodes, "edges": edges}


def cluster_posts(graph: dict[str, Any]) -> list[dict[str, Any]]:
    nodes: list[str] = graph["nodes"]
    if not nodes:
        return []

    adjacency: dict[str, set[str]] = {post_id: set() for post_id in nodes}
    for edge in graph["edges"]:
        source_post_id = str(edge["sourcePostId"])
        target_post_id = str(edge["targetPostId"])

        if source_post_id == target_post_id:
            continue

        if source_post_id not in adjacency:
            adjacency[source_post_id] = set()
        if target_post_id not in adjacency:
            adjacency[target_post_id] = set()

        adjacency[source_post_id].add(target_post_id)
        adjacency[target_post_id].add(source_post_id)

    visited: set[str] = set()
    components: list[list[str]] = []

    for start_post_id in sorted(nodes):
        if start_post_id in visited:
            continue

        queue: deque[str] = deque([start_post_id])
        visited.add(start_post_id)
        component: list[str] = []

        while queue:
            post_id = queue.popleft()
            component.append(post_id)

            for neighbor_post_id in sorted(adjacency.get(post_id, set())):
                if neighbor_post_id in visited:
                    continue

                visited.add(neighbor_post_id)
                queue.append(neighbor_post_id)

        components.append(sorted(component))

    components.sort(key=lambda post_ids: (-len(post_ids), post_ids[0]))

    return [
        {"clusterId": f"cluster-{index + 1}", "postIds": post_ids}
        for index, post_ids in enumerate(components)
    ]


def persist_clusters(connection: Any, clusters: list[dict[str, Any]]) -> None:
    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute('DELETE FROM "ClusterPost"')
            cursor.execute('DELETE FROM "Cluster"')

            for cluster in clusters:
                cursor.execute(
                    'INSERT INTO "Cluster" ("id", "createdAt") VALUES (%s, NOW())',
                    (cluster["clusterId"],),
                )
                for post_id in cluster["postIds"]:
                    cursor.execute(
                        """
                        INSERT INTO "ClusterPost" ("clusterId", "postId")
                        VALUES (%s, %s)
                        """,
                        (cluster["clusterId"], post_id),
                    )


def main() -> None:
    connection = connect_db()
    graph = build_post_graph(connection)
    write_json_file(DATA_DIR / "graph.json", graph)

    raw_clusters = cluster_posts(graph)
    persist_clusters(connection, raw_clusters)

    persisted_clusters = []
    for cluster in raw_clusters:
        size = len(cluster["postIds"])
        persisted_clusters.append(
            {
                "clusterId": cluster["clusterId"],
                "postIds": cluster["postIds"],
                "size": size,
                "candidate": size >= MIN_CLUSTER_SIZE,
            }
        )

    write_json_file(DATA_DIR / "clusters.json", persisted_clusters)

    cluster_sizes = [cluster["size"] for cluster in persisted_clusters]
    total_posts = len(graph["nodes"])
    total_clusters = len(persisted_clusters)
    summary = {
        "totalPosts": total_posts,
        "totalEdges": len(graph["edges"]),
        "totalClusters": total_clusters,
        "candidateClusters": sum(
            1 for cluster in persisted_clusters if cluster["candidate"]
        ),
        "singletonCount": sum(
            1 for cluster in persisted_clusters if cluster["size"] == 1
        ),
        "largestClusterSize": max(cluster_sizes, default=0),
        "averageClusterSize": round(total_posts / total_clusters, 2)
        if total_clusters
        else 0,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
