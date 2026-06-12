DROP INDEX IF EXISTS "PostEmbedding_embedding_idx";
ALTER TABLE "PostEmbedding" DROP CONSTRAINT IF EXISTS "PostEmbedding_postId_fkey";
DROP TABLE IF EXISTS "PostEmbedding";

CREATE TABLE "ImageEmbedding" (
  "id" TEXT NOT NULL,
  "postId" TEXT NOT NULL,
  "imageUrl" TEXT NOT NULL,
  "position" INTEGER NOT NULL,
  "modelName" TEXT NOT NULL,
  "embedding" vector(512) NOT NULL,
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "ImageEmbedding_pkey" PRIMARY KEY ("id")
);

CREATE INDEX "ImageEmbedding_postId_idx" ON "ImageEmbedding"("postId");
CREATE UNIQUE INDEX "ImageEmbedding_postId_position_key" ON "ImageEmbedding"("postId", "position");
CREATE INDEX "ImageEmbedding_embedding_idx"
  ON "ImageEmbedding"
  USING ivfflat ("embedding" vector_cosine_ops)
  WITH (lists = 100);

ALTER TABLE "ImageEmbedding"
  ADD CONSTRAINT "ImageEmbedding_postId_fkey"
  FOREIGN KEY ("postId") REFERENCES "Post"("id")
  ON DELETE CASCADE ON UPDATE CASCADE;
