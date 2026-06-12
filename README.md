# Instagram Product Catalog PoC

This repository now focuses on the infrastructure stages for Instagram image similarity and candidate clustering:

```text
Instagram JSON
-> normalize.ts
-> data/normalized-posts.json
-> TypeScript post/image upsert
-> Python OpenCLIP embedding job
-> PostgreSQL + pgvector
-> Python similarity search
-> Python connected-components clustering
-> data/clusters.json
-> future product discovery layer
```

## Stack

- Node.js 20+
- npm 10+
- TypeScript
- Python 3.10+
- Prisma ORM
- PostgreSQL + pgvector
- OpenCLIP image embeddings in Python
- Graph clustering in Python

## Setup

1. Install dependencies:

```bash
npm install
```

2. Create your environment file:

```bash
cp .env.example .env
```

3. Start PostgreSQL + pgvector:

```bash
docker compose up -d
```

4. Generate Prisma client and apply migrations:

```bash
npm run prisma:generate
npm run prisma:migrate
```

5. Install Python dependencies:

```bash
python3 -m pip install -r ml/requirements.txt
```

## Commands

Normalize the Instagram export:

```bash
npm run normalize
```

Persist posts, images, and per-image pgvector embeddings:

```bash
npm run ingest
```

Generate candidate product clusters from existing stored embeddings:

```bash
npm run discover-products
```

Run the end-to-end pipeline:

```bash
npm run pipeline
```

## Notes

- `data/normalized-posts.json` remains the normalize-stage artifact.
- `data/image-embeddings.json` is written as a local inspection artifact after ingest.
- `data/clusters.json` is written as a local inspection artifact after product discovery.
- TypeScript owns normalization, Prisma schema, and post/image metadata upserts.
- Python owns OpenCLIP embeddings, pgvector similarity search, and graph clustering.
- Image embeddings are generated from remote image URLs only, with one embedding stored per image.
- `discover-products` is the primary production POC workflow for Python-driven clustering and candidate cluster generation.
- `search:image-similar` remains available as a developer debugging tool:

```bash
npm run search:image-similar -- <imageId> [limit]
```

- Candidate clustering is generated from image-neighbor-derived post similarity using Python similarity search and connected components.
- GPT-based product discovery and deduplication are intentionally deferred to later phases.
