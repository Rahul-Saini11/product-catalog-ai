import 'dotenv/config';
import { runPythonScript } from '../lib/python.js';

async function main(): Promise<void> {
  await runPythonScript('ml/discover.py');
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
