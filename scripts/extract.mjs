// Export the tables and file list needed for the comparison.
//   node scripts/extract.mjs poe2 [steam dir]
//   node scripts/extract.mjs poe1 [patch version]
import { SCHEMA_URL, SCHEMA_VERSION, ValidFor } from 'pathofexile-dat-schema';
import { readDatFile, readColumn, getHeaderLength } from 'pathofexile-dat/dat.js';
import { FileLoader, readIndexBundle, decompressSliceInBundle, decompressedBundleSize } from 'pathofexile-dat/bundles.js';
import { CachingBundleLoader, CdnBundleLoader, SteamBundleLoader } from '../node_modules/pathofexile-dat/dist/cli/bundle-loaders.js';
import { unpackPaths } from '../node_modules/pathofexile-dat/dist/bundles/index-paths.js';
import * as fs from 'node:fs/promises';
import * as path from 'node:path';

const TABLES = [
  'MtxTypes',
  'MtxTypeGameSpecific',
  'MicrotransactionCategory',
  'Pet',
  'ItemClasses',
  'ItemVisualIdentity',
  'ItemisedVisualEffect',
];

const DEFAULT_STEAM = 'C:\\Program Files (x86)\\Steam\\steamapps\\common\\Path of Exile 2';
const LATEST_URL = 'https://raw.githubusercontent.com/poe-tool-dev/latest-patch-version/main/latest.txt';

const game = process.argv[2];
if (game !== 'poe1' && game !== 'poe2') {
  console.error('usage: node scripts/extract.mjs <poe1|poe2> [steam dir | patch version]');
  process.exit(1);
}

const outDir = path.join('data', game);
await fs.mkdir(path.join(outDir, 'tables'), { recursive: true });

let bundles;
if (game === 'poe2') {
  const dir = process.argv[3] || process.env.POE2_DIR || DEFAULT_STEAM;
  console.log(`Reading PoE 2 from ${dir}`);
  bundles = new CachingBundleLoader(new SteamBundleLoader(dir));
} else {
  const patch = process.argv[3] || (await (await fetch(LATEST_URL)).text()).trim();
  console.log(`Downloading PoE 1 patch ${patch} from the patch CDN`);
  bundles = new CachingBundleLoader(await CdnBundleLoader.create(path.join('data', '.cache'), patch));
  await fs.writeFile(path.join(outDir, 'patch.txt'), patch);
}

const loader = await FileLoader.create(bundles);

// Full file list, used to check that model files actually exist.
{
  const unpack = bin => {
    const out = new Uint8Array(decompressedBundleSize(bin));
    decompressSliceInBundle(bin, 0, out);
    return out;
  };
  const index = readIndexBundle(unpack(await bundles.fetchFile('_.index.bin')));
  const reps = unpack(index.pathRepsBundle);
  const dirs = new DataView(index.dirsInfo.buffer, index.dirsInfo.byteOffset, index.dirsInfo.byteLength);
  const files = [];
  for (let i = 0; i < index.dirsInfo.byteLength / 20; i++) {
    const offset = dirs.getInt32(i * 20 + 8, true);
    const size = dirs.getInt32(i * 20 + 12, true);
    files.push(...unpackPaths(reps.subarray(offset, offset + size)));
  }
  await fs.writeFile(path.join(outDir, 'paths.txt'), files.join('\n'));
  console.log(`Listed ${files.length} files`);
}

// Tables, every column. Unnamed columns are called _<n>.
const schema = await (await fetch(SCHEMA_URL)).json();
if (schema.version !== SCHEMA_VERSION) {
  console.error('Schema format changed, update pathofexile-dat.');
  process.exit(1);
}
const validFor = game === 'poe2' ? ValidFor.PoE2 : ValidFor.PoE1;
const dataDir = game === 'poe2' ? 'Data/Balance' : 'Data';

function headersFor(name, dat) {
  const found = schema.tables.filter(t => t.name === name);
  const sch = found.find(t => t.validFor & validFor) ?? found[0];
  if (!sch) throw new Error(`No schema for ${name}`);
  const headers = [];
  let offset = 0;
  sch.columns.forEach((c, i) => {
    headers.push({
      name: c.name || `_${i}`,
      offset,
      type: {
        array: c.array,
        interval: c.interval,
        integer: c.type === 'u16' ? { unsigned: true, size: 2 }
          : c.type === 'u32' ? { unsigned: true, size: 4 }
          : c.type === 'i16' ? { unsigned: false, size: 2 }
          : (c.type === 'i32' || c.type === 'enumrow') ? { unsigned: false, size: 4 }
          : undefined,
        decimal: c.type === 'f32' ? { size: 4 } : undefined,
        string: c.type === 'string' ? {} : undefined,
        boolean: c.type === 'bool' ? {} : undefined,
        key: (c.type === 'row' || c.type === 'foreignrow') ? { foreign: c.type === 'foreignrow' } : undefined,
      },
    });
    offset += getHeaderLength(headers[headers.length - 1], dat);
  });
  return headers;
}

for (const name of TABLES) {
  const dat = readDatFile('.datc64', await loader.getFileContents(`${dataDir}/${name}.datc64`));
  const cols = headersFor(name, dat).map(h => ({ name: h.name, data: readColumn(h, dat) }));
  const rows = Array.from({ length: dat.rowCount }, (_, i) => Object.fromEntries(cols.map(c => [c.name, c.data[i]])));
  await fs.writeFile(path.join(outDir, 'tables', `${name}.json`), JSON.stringify(rows));
  console.log(`${name}: ${rows.length} rows`);
}
