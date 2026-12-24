import { afterEach, expect, test } from "bun:test";
import { mkdir, mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import {
  deckCountsSchema,
  deckPathSchema,
  storeCopySchema,
  studyBegunSchema,
  studyDoneSchema,
  studyErrorSchema,
  studyFitSchema,
  studyNextSchema,
  studyOpenSchema,
  studyRequestSchema,
  studyRereadSchema,
  studySettingsSchema,
  studyViewStartedSchema,
  syncResultSchema,
} from "../src/bridge";

const desktop = resolve(import.meta.dir, "..");
const python = (await Bun.file(join(desktop, "runtime.txt")).text()).trim();
const largest = Number.MAX_SAFE_INTEGER;
const directories: string[] = [];

afterEach(() => {
  for (const directory of directories.splice(0)) {
    const cleanup = Bun.spawnSync(["trash", directory]);
    expect(cleanup.exitCode, cleanup.stderr.toString()).toBe(0);
  }
});

test("the window accepts each message that it exchanges with the Study host", async () => {
  const root = await mkdtemp(join(tmpdir(), "flashcards-contract-"));
  directories.push(root);
  const workspace = join(root, "workspace");
  const other = join(root, "other");
  const copies = join(root, "copies");
  for (const directory of [workspace, join(workspace, "Nested"), other, copies])
    await mkdir(directory);
  const { identity } = await Bun.file(join(desktop, "assets.json")).json();
  const paths = ["Nested/Été.md", "Second.md", "Third.md"];
  const decks = [];
  for (const [index, path] of paths.entries()) {
    const source = `Source of ${path}\n`;
    await Bun.write(join(workspace, path), source);
    decks.push({
      path,
      source_hash: new Bun.CryptoHasher("sha256").update(source).digest("hex"),
      title: path,
      tags: ["tag"],
      cards: [
        {
          id: index === 2 ? "first" : ["first", "second"][index],
          front: "Front",
          back: "Back",
          tags: [],
          media: [],
          references: {},
        },
      ],
    });
  }
  const timing = { reveal_ms: 10, grade_ms: 20, unfocused_ms: 0 };
  const scope = { kind: "workspace" };
  const settings = {
    new_per_day: 20,
    reviews_per_day: 200,
    desired_retention: 0.9,
  };
  const exchanges = [
    [{ action: "study-open", workspace }, studyOpenSchema],
    [{ action: "study-open", workspace: other }, studyOpenSchema],
    [{ action: "study-counts", workspace: other }, studyErrorSchema],
    [
      { action: "study-attach", workspace: other, choice: { kind: "new" } },
      studyOpenSchema,
    ],
    [
      {
        action: "study-attach",
        workspace: other,
        choice: { kind: "existing", store: "absent" },
      },
      studyErrorSchema,
    ],
    [
      { action: "study-sync", workspace, assets: identity, decks, paths },
      syncResultSchema,
    ],
    [{ action: "study-counts", workspace }, deckCountsSchema],
    [
      {
        action: "study-begin",
        workspace,
        scope: { kind: "deck", path: "Absent.md" },
      },
      studyErrorSchema,
    ],
    [
      {
        action: "study-finished",
        workspace,
        scope: { kind: "folder", path: "Nested" },
      },
      studyRereadSchema,
    ],
    [{ action: "study-begin", workspace, scope }, studyBegunSchema],
    [
      { action: "study-reveal", workspace, presentation: 1, reveal_ms: 10 },
      studyDoneSchema,
    ],
    [
      {
        action: "study-answer",
        workspace,
        session: 1,
        presentation: 1,
        grade: "easy",
        timing,
      },
      studyNextSchema,
    ],
    [
      {
        action: "study-answer",
        workspace,
        session: 1,
        presentation: 1,
        grade: "easy",
        timing,
      },
      studyErrorSchema,
    ],
    [{ action: "study-undo", workspace, session: 1 }, studyNextSchema],
    [{ action: "study-next", workspace, session: 1 }, studyNextSchema],
    [
      {
        action: "study-presentation-end",
        workspace,
        presentation: 3,
        reveal_ms: null,
        unfocused_ms: 0,
      },
      studyDoneSchema,
    ],
    [{ action: "study-end", workspace, session: 1 }, studyDoneSchema],
    [
      {
        action: "study-view-start",
        workspace,
        card_id: "first",
        deck: "Nested/Été.md",
      },
      studyViewStartedSchema,
    ],
    [
      {
        action: "study-viewed",
        workspace,
        view: 1,
        shown_ms: 5,
        unfocused_ms: 0,
      },
      studyDoneSchema,
    ],
    [
      { action: "study-set-settings", workspace, settings },
      studySettingsSchema,
    ],
    [{ action: "study-fit", workspace }, studyErrorSchema],
    [{ action: "study-close-fit", workspace }, studyDoneSchema],
    [
      { action: "study-apply-fit", workspace, parameters: [0.5] },
      studyErrorSchema,
    ],
    [{ action: "study-copy", workspace, directory: copies }, storeCopySchema],
  ] as const;
  const host = Bun.spawnSync(
    [
      python,
      "-I",
      join(desktop, "backend.py"),
      "study-host",
      "--release",
      "contract",
    ],
    {
      stdin: Buffer.from(
        exchanges
          .map(
            ([payload]) =>
              `${JSON.stringify(studyRequestSchema.parse(payload))}\n`,
          )
          .join(""),
      ),
      env: {
        ...Bun.env,
        HOME: root,
        XDG_DATA_HOME: join(root, "data"),
        XDG_STATE_HOME: join(root, "state"),
        XDG_CACHE_HOME: join(root, "cache"),
        XDG_CONFIG_HOME: join(root, "config"),
      },
    },
  );
  expect(host.exitCode, host.stderr.toString()).toBe(0);
  const replies = host.stdout.toString().trim().split("\n");
  expect(replies).toHaveLength(exchanges.length);
  const states: string[] = [];
  for (const [index, [payload, schema]] of exchanges.entries()) {
    const reply = JSON.parse(replies[index]);
    const failed = schema === studyErrorSchema;
    expect(reply.ok, `${payload.action}: ${replies[index]}`).toBe(!failed);
    const message = reply.ok ? reply.result : reply.error;
    expect(schema.parse(message)).toEqual(message);
    states.push(message.state ?? message.next?.state ?? message.kind ?? "");
    for (const name of Object.keys(message)) {
      const { [name]: _, ...missing } = message;
      expect(schema.safeParse(missing).success, name).toBe(false);
    }
    expect(schema.safeParse({ ...message, extra: 1 }).success).toBe(false);
  }
  expect(states.filter(Boolean)).toEqual([
    "Open",
    "Unattached",
    "UnknownStore",
    "Open",
    "UnknownStore",
    "workspace",
    "UnknownScope",
    "Ready",
    "Card",
    "Card",
    "StaleCard",
    "Card",
    "Card",
    "NotEnoughHistory",
    "InvalidSettings",
  ]);
  const synced = syncResultSchema.parse(JSON.parse(replies[5]).result);
  expect(synced.duplicates).toEqual([
    {
      path: "Third.md",
      card_id: "first",
      paths: ["Nested/Été.md", "Third.md"],
    },
  ]);
  const counts = deckCountsSchema.parse(JSON.parse(replies[6]).result);
  const broken = structuredClone(counts);
  broken.children[0].children[0].counts.new = 0.5;
  expect(deckCountsSchema.safeParse(broken).success).toBe(false);
});

test("the window rejects a request outside the Study contract", () => {
  const workspace = "/workspace";
  const digest = "a".repeat(64);
  const deck = {
    path: "Deck.md",
    source_hash: digest,
    title: "Deck",
    tags: [],
    cards: [],
  };
  const answer = {
    action: "study-answer",
    workspace,
    session: largest,
    presentation: 1,
    grade: "good",
    timing: { reveal_ms: 0, grade_ms: largest, unfocused_ms: 0 },
  };
  const sync = {
    action: "study-sync",
    workspace,
    assets: digest,
    decks: Array(8).fill(deck),
    paths: [],
  };
  const settings = {
    action: "study-set-settings",
    workspace,
    settings: {
      new_per_day: 0,
      reviews_per_day: 9999,
      desired_retention: 0.99,
    },
  };
  for (const accepted of [answer, sync, settings])
    expect(studyRequestSchema.parse(accepted)).toEqual(accepted);
  const rejected = [
    { action: "study-erase", workspace },
    { action: "study-open" },
    { action: "study-open", workspace, session: 1 },
    { action: "study-next", workspace, session: "1" },
    { ...answer, session: 0 },
    { ...answer, session: largest + 1 },
    { ...answer, presentation: null },
    { ...answer, grade: "Good" },
    { ...answer, timing: { ...answer.timing, reveal_ms: -1 } },
    { ...answer, timing: { ...answer.timing, reveal_ms: 0.5 } },
    { ...answer, timing: { ...answer.timing, grade_ms: largest + 1 } },
    { ...sync, assets: digest.toUpperCase() },
    { ...sync, assets: `${digest}\n` },
    { ...sync, decks: Array(9).fill(deck) },
    { ...sync, decks: [{ ...deck, path: "/Deck.md" }] },
    { ...sync, paths: ["../Deck.md"] },
    { ...settings, settings: { ...settings.settings, new_per_day: -1 } },
    { ...settings, settings: { ...settings.settings, new_per_day: 10000 } },
    {
      ...settings,
      settings: { ...settings.settings, desired_retention: 0.995 },
    },
    { action: "study-apply-fit", workspace, parameters: [Number.NaN] },
    { action: "study-apply-fit", workspace, parameters: [Infinity] },
    { action: "study-begin", workspace, scope: { kind: "deck" } },
    {
      action: "study-begin",
      workspace,
      scope: { kind: "workspace", path: "" },
    },
  ];
  for (const payload of rejected)
    expect(
      studyRequestSchema.safeParse(payload).success,
      JSON.stringify(payload),
    ).toBe(false);
});

test("the window rejects a number that JavaScript cannot hold exactly", () => {
  const counts = (value: number) => ({
    path: "",
    kind: "workspace",
    counts: { new: value, learning: 0, review: 0 },
    children: [],
  });
  const fit = (reviews: number) => ({
    parameters: [0.1],
    current: [],
    reviews,
    log_loss: 0.3,
    rmse_bins: 0.1,
    current_log_loss: 0.4,
    current_rmse_bins: 0.2,
  });
  for (const value of [largest, -largest]) {
    expect(deckCountsSchema.safeParse(counts(value)).success).toBe(true);
    expect(studyFitSchema.safeParse(fit(value)).success).toBe(true);
  }
  for (const value of [largest + 1, -largest - 1]) {
    expect(deckCountsSchema.safeParse(counts(value)).success).toBe(false);
    expect(studyFitSchema.safeParse(fit(value)).success).toBe(false);
  }
  expect(studyViewStartedSchema.safeParse({ view: largest }).success).toBe(
    true,
  );
  expect(studyViewStartedSchema.safeParse({ view: largest + 1 }).success).toBe(
    false,
  );
});

test("each invalid setting is reported at its own field", () => {
  const parsed = studySettingsSchema.safeParse({
    new_per_day: Number.NaN,
    reviews_per_day: 1.5,
    desired_retention: 0.5,
  });
  expect(parsed.error?.issues.map((issue) => issue.path)).toEqual([
    ["new_per_day"],
    ["reviews_per_day"],
    ["desired_retention"],
  ]);
});

test("the window and the Study host accept the same deck paths", () => {
  const accepted = [
    "Deck.md",
    ".md",
    "...md",
    ".hidden/Deck.md",
    "..a/Deck.md",
    "a../Deck.md",
    ".../Deck.md",
    "Nested/apkg/Deck.md",
    "apkg.md",
    "apkgs/Deck.md",
    "Algèbre/Théorème 🎓.md",
    "With space/line\nbreak.md",
    "line\u2028separator.md",
  ];
  const rejected = [
    "",
    "Deck",
    "Deck.MD",
    "Deck.md\n",
    "Deck.md\u2028",
    "Deck.md/",
    "/Deck.md",
    "//Deck.md",
    "./Deck.md",
    "../Deck.md",
    "Nested/./Deck.md",
    "Nested/../Deck.md",
    "Nested//Deck.md",
    "apkg/Deck.md",
    "Nested\\Deck.md",
  ];
  const host = Bun.spawnSync(
    [
      python,
      "-c",
      [
        "import json, sys",
        "from pydantic import TypeAdapter, ValidationError",
        "from study.values import DeckPath",
        "def accepts(path):",
        "    try:",
        "        return TypeAdapter(DeckPath).validate_python(path) == path",
        "    except ValidationError:",
        "        return False",
        "print(json.dumps([accepts(path) for path in json.load(sys.stdin)]))",
      ].join("\n"),
    ],
    {
      cwd: desktop,
      stdin: Buffer.from(JSON.stringify([...accepted, ...rejected])),
    },
  );
  expect(host.exitCode, host.stderr.toString()).toBe(0);
  const expected = [...accepted.map(() => true), ...rejected.map(() => false)];
  expect(JSON.parse(host.stdout.toString())).toEqual(expected);
  expect(
    [...accepted, ...rejected].map(
      (path) => deckPathSchema.safeParse(path).success,
    ),
  ).toEqual(expected);
});
