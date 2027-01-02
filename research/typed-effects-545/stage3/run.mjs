import { readFileSync } from 'node:fs';
import { runCases } from './fixtures.mjs';
const rows=runCases(JSON.parse(readFileSync(new URL('./cases.json',import.meta.url),'utf8')));
console.log(JSON.stringify(rows,null,2));
