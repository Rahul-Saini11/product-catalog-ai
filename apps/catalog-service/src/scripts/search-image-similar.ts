import 'dotenv/config';
import { ImageSimilaritySearchQuerySchema } from '../lib/types.js';
import { runPythonScript } from '../lib/python.js';

function readArgs(): { imageId: string; limit?: number } {
  const [, , imageIdArg, limitArg] = process.argv;
  return {
    imageId: imageIdArg ?? '',
    limit: limitArg ? Number(limitArg) : undefined,
  };
}

function printUsage(): void {
  console.error(
    [
      'Usage:',
      '  npm run search:image-similar -- <imageId> [limit]',
      '',
      'Example:',
      '  npm run search:image-similar -- 6f02b1d7c6d4... 20',
    ].join('\n'),
  );
}

async function main(): Promise<void> {
  const rawArgs = readArgs();
  if (!rawArgs.imageId) {
    printUsage();
    process.exit(1);
  }

  const input = ImageSimilaritySearchQuerySchema.parse(rawArgs);
  await runPythonScript('ml/search_image_similar.py', [
    input.imageId,
    String(input.limit),
  ]);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
