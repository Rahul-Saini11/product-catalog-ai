import type { Prisma } from '@prisma/client';
import { prisma } from './prisma.js';
import type { NormalizedPost } from './types.js';

export async function upsertPostWithImages(
  post: NormalizedPost,
): Promise<void> {
  await prisma.$transaction(async (tx: Prisma.TransactionClient) => {
    await tx.post.upsert({
      where: { id: post.postId },
      create: {
        id: post.postId,
        caption: post.caption,
      },
      update: {
        caption: post.caption,
      },
    });

    await tx.postImage.deleteMany({
      where: { postId: post.postId },
    });

    await tx.postImage.createMany({
      data: post.imagePaths.map((url, position) => ({
        postId: post.postId,
        url,
        position,
      })),
    });
  });
}
