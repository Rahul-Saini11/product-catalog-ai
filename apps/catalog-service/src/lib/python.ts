import { spawn } from 'node:child_process';
import path from 'node:path';
import { repoRoot } from './filesystem.js';

export async function runPythonScript(
  scriptRelativePath: string,
  args: string[] = [],
): Promise<void> {
  const pythonBin = process.env.PYTHON_BIN ?? 'python3';
  const scriptPath = path.join(repoRoot, scriptRelativePath);

  await new Promise<void>((resolve, reject) => {
    const child = spawn(pythonBin, [scriptPath, ...args], {
      cwd: repoRoot,
      env: process.env,
      stdio: 'inherit',
    });

    child.on('error', reject);
    child.on('exit', (code, signal) => {
      if (code === 0) {
        resolve();
        return;
      }

      reject(
        new Error(
          `${pythonBin} ${scriptRelativePath} failed with ` +
            `${signal ? `signal ${signal}` : `code ${code ?? 'unknown'}`}`,
        ),
      );
    });
  });
}
