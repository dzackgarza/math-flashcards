import { afterAll, afterEach, beforeAll, expect, test } from 'bun:test';
import { cp, mkdtemp, mkdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { cwd, getgid, getuid } from 'node:process';
import { z } from 'zod';
import { assetsSchema, generatedSchema, checksSchema, cachedChecksSchema, type Request } from '../src/bridge';

const BRIDGE_MODULES = ['backend.py', 'diagnostics.py', 'rendering.py', 'analysis', 'study'];

const SAGE_RUNTIME = ['sudo', '-n', '/usr/bin/nerdctl', '--namespace', 'sage', '--snapshotter', 'soci', '--insecure-registry'];

let container = '';

beforeAll(() => {
  const image = Bun.spawnSync([...SAGE_RUNTIME, 'inspect', '--format', '{{.Image}}', 'sage-research']);
  expect(image.exitCode, image.stderr.toString()).toBe(0);
  const home = Bun.env.HOME!;
  const started = Bun.spawnSync([
    ...SAGE_RUNTIME,
    'run',
    '--detach',
    '--network',
    'none',
    '--user',
    `${getuid!()}:${getgid!()}`,
    '-v',
    `${home}:${home}`,
    '-v',
    `${tmpdir()}:${tmpdir()}`,
    '-e',
    `HOME=${home}`,
    image.stdout.toString().trim(),
    'sleep',
    'infinity',
  ]);
  expect(started.exitCode, started.stderr.toString()).toBe(0);
  container = started.stdout.toString().trim();
}, 30000);

afterAll(() => {
  const removal = Bun.spawnSync([...SAGE_RUNTIME, 'rm', '--force', container]);
  expect(removal.exitCode, removal.stderr.toString()).toBe(0);
}, 30000);

function offline(environment: Record<string, string>, command: string[]): string[] {
  return [...SAGE_RUNTIME, 'exec', '-i', '-w', cwd(), ...Object.entries(environment).flatMap(([name, value]) => ['-e', `${name}=${value}`]), container, ...command];
}

const temporaryWorkspaces: string[] = [];
afterEach(() => {
  for (const directory of temporaryWorkspaces.splice(0)) {
    const cleanup = Bun.spawnSync(['trash', directory]);
    expect(cleanup.exitCode, cleanup.stderr.toString()).toBe(0);
  }
});

test('package history remains pending until exact inputs are rechecked', async () => {
  const workspace = await mkdtemp(join(tmpdir(), 'flashcards-package-history-'));
  temporaryWorkspaces.push(workspace);
  const backend = resolve(import.meta.dir, '../backend.py');
  const find = Bun.spawnSync(['uv', 'python', 'find', '--script', backend]);
  expect(find.exitCode).toBe(0);
  const source = '---\ntitle: "Study"\n---\n\n::: {.front card-id="proof"}\nA question\n:::\n\n::: {.back card-id="proof"}\nA proof\n:::\n';
  await Bun.write(join(workspace, 'Study.md'), source);
  const environment = {
    XDG_CACHE_HOME: join(workspace, 'cache'),
    UV_OFFLINE: '1',
  };
  function call<T>(payload: Request, schema: z.ZodType<T>, script = backend): T {
    const process = Bun.spawnSync(offline(environment, [find.stdout.toString().trim(), script]), { stdin: Buffer.from(JSON.stringify(payload) + '\n') });
    expect(process.exitCode, process.stderr.toString()).toBe(0);
    return schema.parse(JSON.parse(process.stdout.toString()));
  }
  const assets = call({ action: 'assets' }, assetsSchema);
  const input = {
    workspace,
    generation: 1,
    paths: ['Study.md'],
    assets: assets.identity,
  };
  expect(call({ ...input, action: 'cached-checks' }, cachedChecksSchema).results).toEqual([{ state: 'pending', path: 'Study.md', previous: null }]);
  const generated = call(
    {
      action: 'generate',
      workspace,
      path: 'Study.md',
      assets: assets.identity,
    },
    generatedSchema,
  );
  expect(generated.status).toBe('Up to date');
  const fresh = call({ ...input, action: 'checks' }, checksSchema);
  expect(fresh.cache_errors).toEqual([]);
  const verified = fresh.results[0];
  expect(verified).toMatchObject({
    state: 'ready',
    path: 'Study.md',
    status: 'Up to date',
  });
  if (verified?.state !== 'ready') throw new Error('The package verification did not finish.');
  const bytes = await Bun.file(generated.package).bytes();
  await Bun.write(generated.package, Buffer.concat([bytes, Buffer.from('external edit')]));
  const historical = call({ ...input, generation: 2, action: 'cached-checks' }, cachedChecksSchema);
  expect(historical.session).toEqual({ root: workspace, generation: 2 });
  expect(historical.results).toEqual([{ state: 'pending', path: 'Study.md', previous: verified }]);
  const rechecked = call({ ...input, generation: 2, action: 'checks' }, checksSchema);
  expect(rechecked.results[0]).toMatchObject({
    state: 'ready',
    status: 'Unsynced',
    reasons: ['The Anki package file changed after generation.'],
  });
  const changed = rechecked.results[0];
  if (changed?.state !== 'ready') throw new Error('The changed package verification did not finish.');
  expect(changed.input_identity).not.toBe(verified.input_identity);
  expect(changed.revision).toBe(verified.revision);
  expect(call({ ...input, generation: 3, action: 'cached-checks' }, cachedChecksSchema).results).toEqual([{ state: 'pending', path: 'Study.md', previous: changed }]);
  const damaged = Bun.spawnSync([
    find.stdout.toString().trim(),
    '-c',
    'import sqlite3, sys; connection=sqlite3.connect(sys.argv[1]); connection.execute("UPDATE package_checks SET record = \'damaged\'"); connection.commit()',
    join(workspace, 'cache/math-flashcards/derived.sqlite3'),
  ]);
  expect(damaged.exitCode, damaged.stderr.toString()).toBe(0);
  expect(call({ ...input, action: 'cached-checks' }, cachedChecksSchema).results[0]).toMatchObject({
    state: 'failed',
    path: 'Study.md',
    kind: 'CacheFailure',
    previous: null,
  });
  await Bun.write(generated.package, bytes);
  const resources = join(workspace, 'updated-runtime');
  await mkdir(join(resources, 'asset-sets'), { recursive: true });
  for (const name of [...BRIDGE_MODULES, 'assets.json'])
    await cp(resolve(import.meta.dir, '..', name), join(resources, name), {
      recursive: true,
    });
  const filter = await Bun.file(resolve(import.meta.dir, '../paired-cards.lua')).text();
  await Bun.write(join(resources, 'paired-cards.lua'), filter);
  await Bun.write(join(resources, 'asset-sets', assets.identity + '.json'), Bun.file(join(resources, 'assets.json')));
  const relocated = call({ ...input, action: 'checks' }, checksSchema, join(resources, 'backend.py'));
  expect(relocated.results[0]).toMatchObject({
    state: 'ready',
    status: 'Up to date',
    input_identity: verified.input_identity,
  });
  await Bun.write(join(resources, 'paired-cards.lua'), filter + '\n-- Updated exporter resource.\n');
  const updated = call({ ...input, action: 'checks' }, checksSchema, join(resources, 'backend.py'));
  expect(updated.results[0]).toMatchObject({
    state: 'ready',
    status: 'Unsynced',
    reasons: ['The exporter changed.'],
  });
  expect(await Bun.file(join(workspace, 'Study.md')).text()).toBe(source);
}, 30000);

test('generation bundles the prepared renderer pair without network access', async () => {
  const workspace = await mkdtemp(join(tmpdir(), 'flashcards-offline-export-'));
  temporaryWorkspaces.push(workspace);
  const backend = resolve(import.meta.dir, '../backend.py');
  const find = Bun.spawnSync(['uv', 'python', 'find', '--script', backend]);
  expect(find.exitCode).toBe(0);
  const resources = join(workspace, 'runtime');
  await mkdir(join(resources, 'asset-sets'), { recursive: true });
  for (const name of [...BRIDGE_MODULES, 'paired-cards.lua', 'assets.json'])
    await cp(resolve(import.meta.dir, '..', name), join(resources, name), {
      recursive: true,
    });
  const initialAssets = assetsSchema.parse(await Bun.file(join(resources, 'assets.json')).json());
  await Bun.write(join(resources, 'asset-sets', initialAssets.identity + '.json'), Bun.file(join(resources, 'assets.json')));
  const source = await Bun.file(resolve(import.meta.dir, '../../decks/Analysis/Precalculus.md')).text();
  await Bun.write(join(workspace, 'Study.md'), source);
  const environment = { XDG_CACHE_HOME: join(workspace, 'cache') };
  const call = async (payload: Request) => {
    const process = Bun.spawn(offline(environment, [find.stdout.toString().trim(), join(resources, 'backend.py')]), {
      stdin: new Blob([JSON.stringify(payload) + '\n']),
      stdout: 'pipe',
      stderr: 'pipe',
    });
    const output = await new Response(process.stdout).text();
    const error = await new Response(process.stderr).text();
    expect(await process.exited, error).toBe(0);
    return JSON.parse(output);
  };
  const assets = assetsSchema.parse(await call({ action: 'assets' }));
  const update = Bun.spawnSync(
    [
      find.stdout.toString().trim(),
      '-c',
      "from pathlib import Path; import backend; old=backend.installed_assets(); macros=old.macros | {'flashcardsAssetProof': r'\\mathrm{updated}'}; updated=backend.AssetSet(identity=backend.asset_identity(macros, old.stmaryrd, old.renderer), macros=macros, stmaryrd=old.stmaryrd, renderer=old.renderer); directory=Path('asset-sets'); (directory / (updated.identity + '.json')).write_text(updated.model_dump_json()); Path('assets.json').write_text(updated.model_dump_json())",
    ],
    { cwd: resources },
  );
  expect(update.exitCode, update.stderr.toString()).toBe(0);
  const updated = assetsSchema.parse(await call({ action: 'assets' }));
  expect(updated.identity).not.toBe(assets.identity);
  const result = generatedSchema.parse(
    await call({
      action: 'generate',
      workspace,
      path: 'Study.md',
      assets: assets.identity,
    }),
  );
  expect(result.status).toBe('Up to date');
  const mediaFile = Bun.spawnSync(['unzip', '-p', result.package, 'media']);
  expect(mediaFile.exitCode).toBe(0);
  const media = z.record(z.string(), z.string()).parse(JSON.parse(mediaFile.stdout.toString()));
  const macroFile = Object.entries(media).find(([, name]) => name === '_ankdown_macros.js');
  if (!macroFile) throw new Error('The package did not include its renderer script.');
  const script = Bun.spawnSync(['unzip', '-p', result.package, macroFile[0]]);
  expect(script.exitCode).toBe(0);
  const [stmaryrd, assignment] = z.tuple([z.string(), z.string()]).parse(script.stdout.toString().split('\nwindow.ANKDOWN_MACROS = '));
  expect(stmaryrd).toBe(assets.stmaryrd);
  expect(assignment.endsWith(';')).toBe(true);
  expect(assetsSchema.shape.macros.parse(JSON.parse(assignment.slice(0, -1)))).toEqual(assets.macros);
  const previous = checksSchema.parse(
    await call({
      action: 'checks',
      workspace,
      generation: 1,
      paths: ['Study.md'],
      assets: assets.identity,
    }),
  );
  expect(previous.results[0]).toMatchObject({
    state: 'ready',
    assets: assets.identity,
    status: 'Up to date',
  });
  const current = checksSchema.parse(
    await call({
      action: 'checks',
      workspace,
      generation: 2,
      paths: ['Study.md'],
      assets: updated.identity,
    }),
  );
  expect(current.results[0]).toMatchObject({
    state: 'ready',
    assets: updated.identity,
    status: 'Unsynced',
    reasons: ['The renderer assets changed.'],
  });
  const unavailable = checksSchema.parse(
    await call({
      action: 'checks',
      workspace,
      generation: 3,
      paths: ['Study.md'],
      assets: '0'.repeat(64),
    }),
  );
  expect(unavailable.results[0]).toMatchObject({
    state: 'failed',
    kind: 'InvalidAssets',
  });
  const adopted = generatedSchema.parse(
    await call({
      action: 'generate',
      workspace,
      path: 'Study.md',
      assets: updated.identity,
    }),
  );
  expect(adopted.status).toBe('Up to date');
  const adoptedScript = Bun.spawnSync(['unzip', '-p', adopted.package, macroFile[0]]);
  expect(adoptedScript.exitCode).toBe(0);
  const adoptedAssignment = adoptedScript.stdout.toString().split('\nwindow.ANKDOWN_MACROS = ')[1];
  expect(assetsSchema.shape.macros.parse(JSON.parse(adoptedAssignment.slice(0, -1)))).toEqual(updated.macros);
}, 30000);
