CREATE TABLE "Cluster" (
  "id" TEXT NOT NULL,
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "Cluster_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "ClusterPost" (
  "clusterId" TEXT NOT NULL,
  "postId" TEXT NOT NULL,
  CONSTRAINT "ClusterPost_pkey" PRIMARY KEY ("clusterId", "postId")
);

CREATE INDEX "ClusterPost_postId_idx" ON "ClusterPost"("postId");

ALTER TABLE "ClusterPost"
  ADD CONSTRAINT "ClusterPost_clusterId_fkey"
  FOREIGN KEY ("clusterId") REFERENCES "Cluster"("id")
  ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "ClusterPost"
  ADD CONSTRAINT "ClusterPost_postId_fkey"
  FOREIGN KEY ("postId") REFERENCES "Post"("id")
  ON DELETE CASCADE ON UPDATE CASCADE;
