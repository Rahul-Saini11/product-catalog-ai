import 'dotenv/config';
import path from 'node:path';
import { dataDir, readJsonFile } from '../lib/filesystem.js';
import { runPythonScript } from '../lib/python.js';
import { upsertPostWithImages } from '../lib/storage.js';
import { NormalizedPostsSchema } from '../lib/types.js';

async function main(): Promise<void> {
  const normalizedPostsPath = path.join(dataDir, 'normalized-posts.json');
  const normalizedPosts = await readJsonFile(
    normalizedPostsPath,
    NormalizedPostsSchema,
  );

  for (const post of normalizedPosts) {
    await upsertPostWithImages(post);
  }

  console.log(
    `Upserted ${normalizedPosts.length} posts and image references. Starting Python embedding job...`,
  );
  await runPythonScript('ml/embed.py');
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
