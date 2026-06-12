CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE "Post" (
  "id" TEXT NOT NULL,
  "caption" TEXT NOT NULL,
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "Post_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "PostImage" (
  "id" TEXT NOT NULL,
  "postId" TEXT NOT NULL,
  "url" TEXT NOT NULL,
  "position" INTEGER NOT NULL,
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "PostImage_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "PostEmbedding" (
  "postId" TEXT NOT NULL,
  "modelName" TEXT NOT NULL,
  "imageCount" INTEGER NOT NULL,
  "embedding" vector(512) NOT NULL,
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "PostEmbedding_pkey" PRIMARY KEY ("postId")
);

CREATE INDEX "PostImage_postId_idx" ON "PostImage"("postId");
CREATE UNIQUE INDEX "PostImage_postId_position_key" ON "PostImage"("postId", "position");
CREATE INDEX "PostEmbedding_embedding_idx"
  ON "PostEmbedding"
  USING ivfflat ("embedding" vector_cosine_ops)
  WITH (lists = 100);

ALTER TABLE "PostImage"
  ADD CONSTRAINT "PostImage_postId_fkey"
  FOREIGN KEY ("postId") REFERENCES "Post"("id")
  ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "PostEmbedding"
  ADD CONSTRAINT "PostEmbedding_postId_fkey"
  FOREIGN KEY ("postId") REFERENCES "Post"("id")
  ON DELETE CASCADE ON UPDATE CASCADE;
