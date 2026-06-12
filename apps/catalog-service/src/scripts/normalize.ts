import 'dotenv/config';
import path from 'node:path';
import { dataDir, readJsonFile, writeJsonFile } from '../lib/filesystem.js';
import {
  type RawPost,
  type NormalizedPost,
  NormalizedPostsSchema,
  RawPostsSchema,
} from '../lib/types.js';

function getImagePaths(post: RawPost): string[] {
  if (post.media_type === 'CAROUSEL_ALBUM' && post.children?.data.length) {
    return post.children.data
      .filter((child) => child.media_type === 'IMAGE')
      .map((child) => child.media_url);
  }

  return [post.media_url];
}

async function main(): Promise<void> {
  const rawPostsPath = path.join(dataDir, 'raw-posts.json');
  const normalizedPostsPath = path.join(dataDir, 'normalized-posts.json');

  const rawPosts = await readJsonFile(rawPostsPath, RawPostsSchema);
  const normalizedPosts: NormalizedPost[] = rawPosts.map((post) => ({
    postId: post.id,
    caption: post.caption ?? '',
    imagePaths: getImagePaths(post),
  }));

  const validated = NormalizedPostsSchema.parse(normalizedPosts);
  await writeJsonFile(normalizedPostsPath, validated);

  console.log(
    `Normalized ${validated.length} posts into ${normalizedPostsPath}`,
  );
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
