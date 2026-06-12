import { promises as fs } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { z } from "zod";

const currentFile = fileURLToPath(import.meta.url);
const currentDir = path.dirname(currentFile);

export const repoRoot = path.resolve(currentDir, "../../../../");
export const dataDir = path.join(repoRoot, "data");
export const imageCacheDir = path.join(dataDir, 'image-cache');

export function resolveRepoPath(relativePath: string): string {
  return path.resolve(repoRoot, relativePath);
}

export function isRemoteAssetPath(assetPath: string): boolean {
  return /^https?:\/\//i.test(assetPath);
}

export function resolveAssetPath(assetPath: string): string {
  if (isRemoteAssetPath(assetPath)) {
    return assetPath;
  }

  return path.isAbsolute(assetPath) ? assetPath : path.resolve(repoRoot, assetPath);
}

export async function readJsonFile<T>(
  filePath: string,
  schema: z.ZodType<T>,
): Promise<T> {
  const raw = await fs.readFile(filePath, "utf8");
  const parsed = JSON.parse(raw) as unknown;
  return schema.parse(parsed);
}

export async function writeJsonFile(filePath: string, value: unknown): Promise<void> {
  await fs.mkdir(path.dirname(filePath), { recursive: true });
  await fs.writeFile(filePath, `${JSON.stringify(value, null, 2)}\n`, "utf8");
}
