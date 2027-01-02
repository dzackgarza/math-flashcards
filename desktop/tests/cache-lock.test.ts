import { afterEach, expect, test } from "bun:test";
import { mkdir, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const temporaryWorkspaces: string[] = [];
afterEach(async () => {
  for (const directory of temporaryWorkspaces.splice(0)) {
    await rm(directory, { recursive: true, force: true });
  }
});

test("a cache read waits while another bridge request holds the cache lock", async () => {
  const workspace = await mkdtemp(join(tmpdir(), "flashcards-cache-lock-"));
  temporaryWorkspaces.push(workspace);
  const backend = resolve(import.meta.dir, "../backend.py");
  const python = Bun.spawnSync(["uv", "python", "find", "--script", backend])
    .stdout.toString()
    .trim();
  const deck =
    '---\ntitle: "Study"\n---\n\n::: {.front card-id="lock"}\nA question\n:::\n\n::: {.back card-id="lock"}\nAn answer\n:::\n';
  await Bun.write(join(workspace, "Study.md"), deck);
  const revision = new Bun.CryptoHasher("sha256").update(deck).digest("hex");
  const env = {
    ...Bun.env,
    XDG_CACHE_HOME: join(workspace, "cache"),
    XDG_STATE_HOME: join(workspace, ".state"),
  };
  const cache = join(workspace, "cache/math-flashcards");
  await mkdir(cache, { recursive: true });
  function search() {
    return Bun.spawnSync([python, backend], {
      stdin: Buffer.from(
        JSON.stringify({
          action: "search",
          workspace,
          generation: 1,
          producer: "0".repeat(64),
          entries: [{ path: "Study.md", revision }],
        }) + "\n",
      ),
      env,
    });
  }
  expect(search().exitCode).toBe(0);
  const holder = Bun.spawn(
    [
      python,
      "-c",
      "import sys, time; from filelock import FileLock; lock = FileLock(sys.argv[1]); lock.acquire(); print('held', flush=True); time.sleep(1.0); lock.release()",
      join(cache, "derived.lock"),
    ],
    { stdout: "pipe", env },
  );
  const reader = holder.stdout.getReader();
  expect(new TextDecoder().decode((await reader.read()).value)).toContain(
    "held",
  );
  const request = search();
  expect(request.exitCode, request.stderr.toString()).toBe(0);
  expect(await holder.exited).toBe(0);
  expect(JSON.parse(request.stdout.toString()).results).toEqual([
    { path: "Study.md", state: "pending" },
  ]);
});
