import { invoke, isTauri } from "@tauri-apps/api/core";
import { watch } from "@tauri-apps/plugin-fs";
import { z } from "zod";
import { connected } from "./queues";

const generationSchema = z.number().int().nonnegative();
export const digestSchema = z.string().regex(/^[a-f0-9]{64}$/);
export const deckPathSchema = z
  .string()
  .refine(
    (path) =>
      path.endsWith(".md") &&
      !path.startsWith("/") &&
      !path.includes("\\") &&
      path
        .split("/")
        .every((part) => part !== ".." && part !== "." && part !== "") &&
      path.split("/")[0] !== "apkg",
    "Use a relative Markdown deck path outside apkg/.",
  );
export const sessionSchema = z.object({
  root: z.string().startsWith("/"),
  generation: generationSchema,
});
const batchSchema = z.object({
  workspace: z.string(),
  generation: generationSchema,
  paths: z.array(deckPathSchema).min(1).max(8),
});
export const discoveryRequestSchema = z.discriminatedUnion("action", [
  z.object({
    action: z.literal("manifest"),
    workspace: z.string(),
    generation: generationSchema,
  }),
  batchSchema.extend({ action: z.enum(["sources", "saved-sources"]) }),
  batchSchema.extend({ action: z.literal("checks"), assets: digestSchema }),
  batchSchema.extend({
    action: z.literal("cached-checks"),
    assets: digestSchema,
  }),
]);
export const manifestSchema = z.object({
  session: sessionSchema,
  entries: z.array(z.object({ path: deckPathSchema })),
});
export const manifestCacheRequestSchema = z.object({
  action: z.enum(["cached-manifest", "cache-manifest"]),
  workspace: z.string(),
  generation: generationSchema,
});
export const cachedManifestSchema = z.discriminatedUnion("state", [
  manifestSchema.extend({ state: z.literal("cached") }),
  z.object({ session: sessionSchema, state: z.literal("pending") }),
  z.object({
    session: sessionSchema,
    state: z.literal("failed"),
    kind: z.literal("CacheFailure"),
    message: z.string(),
  }),
]);
export const sourceSchema = z.object({
  path: deckPathSchema,
  source: z.string(),
  revision: digestSchema,
});
const pathFailureSchema = z.object({
  state: z.literal("failed"),
  path: deckPathSchema,
  kind: z.enum([
    "UnreadablePath",
    "InvalidDeck",
    "InvalidAssets",
    "BackendFailure",
    "CacheFailure",
  ]),
  message: z.string(),
});
export type CheckErrorKind = z.infer<typeof pathFailureSchema>["kind"];
export const sourcesSchema = z.object({
  session: sessionSchema,
  results: z.array(
    z.discriminatedUnion("state", [
      sourceSchema.extend({ state: z.literal("ready") }),
      pathFailureSchema,
    ]),
  ),
});

export const packageOperationRequestSchema = z.discriminatedUnion("action", [
  z.object({
    action: z.literal("generate"),
    workspace: z.string(),
    path: deckPathSchema,
    assets: digestSchema,
  }),
  z.object({
    action: z.literal("review"),
    workspace: z.string(),
    assets: digestSchema,
  }),
]);

export type Request =
  | StudyRequest
  | { action: "analysis-list" }
  | { action: "analysis-run"; record: string; name: string }
  | z.infer<typeof packageOperationRequestSchema>
  | z.infer<typeof discoveryRequestSchema>
  | z.infer<typeof problemCacheRequestSchema>
  | z.infer<typeof manifestCacheRequestSchema>
  | z.infer<typeof searchCacheRequestSchema>
  | { action: "assets" | "asset-version" }
  | { action: "rebuild-cache"; workspace: string; generation: number }
  | { action: "list"; workspace: string }
  | {
      action: "compile-diagrams";
      workspace: string;
      shown: { path: string; source: string }[];
    }
  | {
      action: "render-diagram";
      workspace: string;
      path: string;
      source: string;
    }
  | {
      action: "load" | "validate";
      workspace: string;
      path: string;
      generation: number;
    }
  | { action: "organize"; workspace: string; changes: Change[] }
  | {
      action: "save";
      workspace: string;
      path: string;
      source: string;
      expected: string;
      generation: number;
    };

export interface Change {
  path: string;
  source: string | null;
  expected: string | null;
}

export const organizedSchema = z.object({
  changed: z.array(z.object({ path: z.string(), hash: z.string().nullable() })),
});

export const statusSchema = z.enum(["Up to date", "Unsynced", "Empty"]);
export const packageResultSchema = z.object({
  path: deckPathSchema,
  assets: digestSchema,
  revision: digestSchema,
  input_identity: digestSchema,
  checked_at: z.string().datetime({ offset: true }),
  dependencies: z.array(z.string().startsWith("/")),
  status: statusSchema,
  reasons: z.array(z.string()),
  built: z.string().nullable(),
});
const readyPackageSchema = packageResultSchema.extend({
  state: z.literal("ready"),
});
const pendingPackageSchema = z.object({
  state: z.enum(["pending", "checking"]),
  path: deckPathSchema,
  previous: readyPackageSchema.nullable(),
});
const failedPackageSchema = pathFailureSchema.extend({
  previous: readyPackageSchema.nullable(),
});
export const packageCheckSchema = z.discriminatedUnion("state", [
  readyPackageSchema,
  pendingPackageSchema,
  failedPackageSchema,
]);
export type PackageCheck = z.infer<typeof packageCheckSchema>;
export const cachedChecksSchema = z.object({
  session: sessionSchema,
  results: z.array(
    z.discriminatedUnion("state", [
      pendingPackageSchema.extend({ state: z.literal("pending") }),
      failedPackageSchema,
    ]),
  ),
});
export const checksSchema = z.object({
  session: sessionSchema,
  cache_errors: z.array(pathFailureSchema),
  results: z.array(
    z.discriminatedUnion("state", [readyPackageSchema, pathFailureSchema]),
  ),
});
export const problemSchema = z.object({
  path: deckPathSchema,
  card: z.string().nullable(),
  label: z.string().nullable(),
  side: z.enum(["front", "back"]).nullable(),
  kind: z.enum(["LaTeX", "Card structure", "Empty answer", "Duplicate card"]),
  message: z.string(),
  source: z.string().nullable(),
});
const problemKeySchema = z.object({
  path: deckPathSchema,
  revision: digestSchema,
});
const problemCacheInputSchema = z.object({
  workspace: z.string(),
  generation: generationSchema,
  producer: digestSchema,
  assets: digestSchema,
});
export const problemCacheRequestSchema = z.discriminatedUnion("action", [
  problemCacheInputSchema.extend({
    action: z.literal("problems"),
    entries: z.array(problemKeySchema).min(1).max(8),
  }),
  problemCacheInputSchema.extend({
    action: z.literal("store-problems"),
    entries: z
      .array(problemKeySchema.extend({ problems: z.array(problemSchema) }))
      .min(1)
      .max(8),
  }),
]);
export const problemCacheSchema = z.object({
  session: sessionSchema,
  results: z.array(
    z.discriminatedUnion("state", [
      problemKeySchema.extend({
        state: z.literal("ready"),
        producer: digestSchema,
        assets: digestSchema,
        problems: z.array(problemSchema),
      }),
      z.object({ state: z.literal("pending"), path: deckPathSchema }),
      z.object({ state: z.literal("superseded"), path: deckPathSchema }),
      pathFailureSchema,
    ]),
  ),
});
export const problemStoredSchema = z.object({
  session: sessionSchema,
  results: z.array(
    z.discriminatedUnion("state", [
      z.object({ state: z.literal("stored"), path: deckPathSchema }),
      z.object({ state: z.literal("superseded"), path: deckPathSchema }),
      pathFailureSchema,
    ]),
  ),
});
export const searchCardSchema = z.object({
  id: z.string().min(1),
  label: z.string(),
  front: z.string(),
  back: z.string(),
  tags: z.string(),
});
const searchKeySchema = sourceSchema.pick({ path: true, revision: true });
const searchCacheInputSchema = z.object({
  workspace: z.string(),
  generation: generationSchema,
  producer: digestSchema,
});
export const searchCacheRequestSchema = z.discriminatedUnion("action", [
  searchCacheInputSchema.extend({
    action: z.literal("search"),
    entries: z.array(searchKeySchema).min(1).max(8),
  }),
  searchCacheInputSchema.extend({
    action: z.literal("store-search"),
    entries: z
      .array(searchKeySchema.extend({ cards: z.array(searchCardSchema) }))
      .min(1)
      .max(8),
  }),
]);
export const searchCacheSchema = z.object({
  session: sessionSchema,
  results: z.array(
    z.discriminatedUnion("state", [
      sourceSchema.extend({
        state: z.literal("ready"),
        producer: digestSchema,
        cards: z.array(searchCardSchema),
      }),
      z.object({
        state: z.enum(["pending", "superseded"]),
        path: deckPathSchema,
      }),
      pathFailureSchema,
    ]),
  ),
});
export type SearchCard = z.infer<typeof searchCardSchema>;
export type Problem = z.infer<typeof problemSchema>;
export const cacheRebuiltSchema = z.object({
  session: sessionSchema,
  rebuilt: z.literal(true),
});
const summarySchema = z.object({
  path: z.string(),
  status: statusSchema,
  reasons: z.array(z.string()),
  source: z.string(),
});
export const workspaceSchema = z.object({
  root: z.string(),
  decks: z.array(summarySchema),
  macros: z.record(
    z.string(),
    z.union([
      z.string(),
      z.tuple([z.string(), z.number()]),
      z.tuple([z.string(), z.number(), z.string()]),
    ]),
  ),
  stmaryrd: z.string(),
});
export const documentSchema = z.object({
  session: sessionSchema,
  path: deckPathSchema,
  source: z.string(),
  hash: digestSchema,
  cards: z.number().int().nonnegative().nullable(),
  status: statusSchema.nullable(),
  reasons: z.array(z.string()),
  built: z.string().nullable(),
  package: z.string(),
});
export const assetsSchema = workspaceSchema
  .pick({ macros: true, stmaryrd: true })
  .extend({
    identity: digestSchema,
    renderer: z.string().min(1),
  });
export type Manifest = z.infer<typeof manifestSchema>;
export const assetVersionSchema = assetsSchema.pick({ identity: true });
export type Entry = Manifest["entries"][number];
export type SourceResult = z.infer<typeof sourcesSchema>["results"][number];
export type PackageResult = z.infer<typeof checksSchema>["results"][number];
export const reviewSchema = z.object({
  decks: z.array(summarySchema.extend({ built: z.string().nullable() })),
});
export const generatedSchema = z.object({
  status: statusSchema,
  package: z.string(),
  log: z.string(),
});
export const renderedDiagramSchema = z.object({
  path: deckPathSchema,
  source: z.string(),
  svg: z.string().startsWith("<svg").nullable(),
});
export const diagramsCompiledSchema = z.object({
  diagrams: z.array(
    z.object({
      path: deckPathSchema,
      source: z.string(),
      svg: z.string().startsWith("<svg"),
    }),
  ),
  failures: z.array(z.object({ path: deckPathSchema, message: z.string() })),
});
export type Summary = z.infer<typeof summarySchema>;
export type Pending = z.infer<typeof reviewSchema>["decks"][number];
export type Document = z.infer<typeof documentSchema> & {
  path: string;
  saved: string;
};
export type Macros = z.infer<typeof workspaceSchema>["macros"];

const rowIdSchema = z.number().int().positive();
const millisecondsSchema = z.number().int().nonnegative();
const cardIdSchema = z.string().min(1);
const gradeSchema = z.enum(["again", "hard", "good", "easy"]);
export const studyCardSourceSchema = z.strictObject({
  id: cardIdSchema,
  front: z.string(),
  back: z.string(),
  tags: z.array(z.string()),
  media: z.array(z.string()),
  references: z.record(z.string(), z.string()),
});
export const studyDeckSchema = z.strictObject({
  path: deckPathSchema,
  source_hash: digestSchema,
  title: z.string(),
  tags: z.array(z.string()),
  cards: z.array(studyCardSourceSchema),
});
export const studyScopeSchema = z.discriminatedUnion("kind", [
  z.strictObject({ kind: z.literal("workspace") }),
  z.strictObject({ kind: z.literal("folder"), path: z.string() }),
  z.strictObject({ kind: z.literal("deck"), path: deckPathSchema }),
]);
export const timingSchema = z.strictObject({
  reveal_ms: millisecondsSchema,
  grade_ms: millisecondsSchema,
  unfocused_ms: millisecondsSchema,
});
export const studySettingsSchema = z.strictObject({
  new_per_day: z.number().int().min(0).max(9999),
  reviews_per_day: z.number().int().min(0).max(9999),
  desired_retention: z.number().min(0.7).max(0.99),
});
export const studyCountsSchema = z.strictObject({
  new: z.number().int(),
  learning: z.number().int(),
  review: z.number().int(),
});
export const deckCountsSchema = z.strictObject({
  path: z.string(),
  kind: z.enum(["workspace", "folder", "deck"]),
  counts: studyCountsSchema,
  get children(): z.ZodArray<typeof deckCountsSchema> {
    return z.array(deckCountsSchema);
  },
});
export const gradeLabelsSchema = z.strictObject({
  again: z.string(),
  hard: z.string(),
  good: z.string(),
  easy: z.string(),
});
const studyFinishedSchema = z.strictObject({
  state: z.literal("Finished"),
  studied_today: z.string(),
  next_learning_seconds: z.number().int().nullable(),
  learning_later: z.number().int(),
  review_limit_reached: z.boolean(),
  new_limit_reached: z.boolean(),
  leech: z.boolean(),
  counts: studyCountsSchema,
  undoable: z.boolean(),
});
export const studyNextSchema = z.discriminatedUnion("state", [
  z.strictObject({
    state: z.literal("Card"),
    presentation: rowIdSchema,
    card_id: cardIdSchema,
    deck: deckPathSchema,
    front: z.string(),
    back: z.string(),
    assets: digestSchema,
    media: z.record(z.string(), z.string()),
    references: z.record(z.string(), z.string()),
    labels: gradeLabelsSchema,
    counts: studyCountsSchema,
    queue: z.enum(["new", "learning", "review"]),
    leech: z.boolean(),
    undoable: z.boolean(),
  }),
  studyFinishedSchema,
]);
export const studyRereadSchema = z.discriminatedUnion("state", [
  studyFinishedSchema,
  z.strictObject({ state: z.literal("Ready") }),
]);
export const syncResultSchema = z.strictObject({
  changed_cards: z.array(cardIdSchema),
  added: z.number().int(),
  updated: z.number().int(),
  moved: z.number().int(),
  removed: z.number().int(),
  restored: z.number().int(),
  pending: z.number().int(),
  failed: z.array(
    z.strictObject({ path: deckPathSchema, message: z.string() }),
  ),
  duplicates: z.array(
    z.strictObject({ card_id: cardIdSchema, paths: z.array(deckPathSchema) }),
  ),
});
export const studyViewStartedSchema = z.strictObject({ view: rowIdSchema });
export const studyBegunSchema = z.strictObject({
  session: rowIdSchema,
  next: studyNextSchema,
});
export const storeSummarySchema = z.strictObject({
  store: z.string(),
  paths: z.array(z.string()),
  path_exists: z.boolean(),
  created: z.string(),
  last_used: z.string(),
  cards: z.number().int(),
  responses: z.number().int(),
});
export const studyFitSchema = z.strictObject({
  parameters: z.array(z.number()),
  current: z.array(z.number()),
  reviews: z.number().int(),
  log_loss: z.number(),
  rmse_bins: z.number(),
  current_log_loss: z.number(),
  current_rmse_bins: z.number(),
});
export const studyOpenSchema = z.discriminatedUnion("state", [
  z.strictObject({
    state: z.literal("Open"),
    store: z.string(),
    media: z.string(),
    record: z.string(),
    settings: studySettingsSchema,
    counts: deckCountsSchema,
    fit: studyFitSchema.nullable(),
  }),
  z.strictObject({
    state: z.literal("Unattached"),
    stores: z.array(storeSummarySchema),
  }),
]);
export const storeCopySchema = z.strictObject({ path: z.string() });
export const analysisSchema = z.strictObject({
  name: z.string(),
  title: z.string(),
  summary: z.string(),
  failure: z.string().nullable(),
});
export const analysisListSchema = z.array(analysisSchema);
export const analysisTableSchema = z.strictObject({
  analysis: analysisSchema,
  columns: z.array(
    z.strictObject({ name: z.string(), unit: z.string().nullable() }),
  ),
  rows: z.array(z.array(z.union([z.string(), z.number(), z.null()]))),
});
export const analysisErrorSchema = z.strictObject({
  kind: z.enum(["UnknownAnalysis", "AnalysisFailed", "RecordUnreadable"]),
  message: z.string(),
});
export const analysisResultSchema = z.union([
  analysisTableSchema,
  analysisErrorSchema,
]);
export type Analysis = z.infer<typeof analysisSchema>;
export type AnalysisTable = z.infer<typeof analysisTableSchema>;
export const studyErrorSchema = z.strictObject({
  kind: z.enum([
    "StoreUnreadable",
    "StaleCard",
    "InvalidSettings",
    "UnknownScope",
    "UnknownStore",
    "NotEnoughHistory",
    "CopyFailed",
  ]),
  message: z.string(),
});
export const studyRequestSchema = z.discriminatedUnion("action", [
  z.strictObject({
    action: z.enum([
      "study-open",
      "study-counts",
      "study-fit",
      "study-close-fit",
    ]),
    workspace: z.string(),
  }),
  z.strictObject({
    action: z.literal("study-attach"),
    workspace: z.string(),
    choice: z.discriminatedUnion("kind", [
      z.strictObject({ kind: z.literal("existing"), store: z.string() }),
      z.strictObject({ kind: z.literal("new") }),
    ]),
  }),
  z.strictObject({
    action: z.literal("study-sync"),
    workspace: z.string(),
    assets: digestSchema,
    decks: z.array(studyDeckSchema).max(8),
    paths: z.array(deckPathSchema),
  }),
  z.strictObject({
    action: z.enum(["study-begin", "study-finished"]),
    workspace: z.string(),
    scope: studyScopeSchema,
  }),
  z.strictObject({
    action: z.enum(["study-next", "study-undo", "study-end"]),
    workspace: z.string(),
    session: rowIdSchema,
  }),
  z.strictObject({
    action: z.literal("study-answer"),
    workspace: z.string(),
    session: rowIdSchema,
    presentation: rowIdSchema,
    grade: gradeSchema,
    timing: timingSchema,
  }),
  z.strictObject({
    action: z.literal("study-set-settings"),
    workspace: z.string(),
    settings: studySettingsSchema,
  }),
  z.strictObject({
    action: z.literal("study-apply-fit"),
    workspace: z.string(),
    parameters: z.array(z.number()),
  }),
  z.strictObject({
    action: z.literal("study-copy"),
    workspace: z.string(),
    directory: z.string(),
  }),
  z.strictObject({
    action: z.literal("study-presentation-end"),
    workspace: z.string(),
    presentation: rowIdSchema,
    reveal_ms: millisecondsSchema.nullable(),
    unfocused_ms: millisecondsSchema,
  }),
  z.strictObject({
    action: z.literal("study-reveal"),
    workspace: z.string(),
    presentation: rowIdSchema,
    reveal_ms: millisecondsSchema,
  }),
  z.strictObject({
    action: z.literal("study-view-start"),
    workspace: z.string(),
    card_id: cardIdSchema,
    deck: deckPathSchema,
  }),
  z.strictObject({
    action: z.literal("study-viewed"),
    workspace: z.string(),
    view: rowIdSchema,
    shown_ms: millisecondsSchema,
    unfocused_ms: millisecondsSchema,
  }),
]);
export type StudyRequest = z.infer<typeof studyRequestSchema>;
export type StudyOpen = z.infer<typeof studyOpenSchema>;
export type StudyNext = z.infer<typeof studyNextSchema>;
export type StudyDeck = z.infer<typeof studyDeckSchema>;
export type StudyScope = z.infer<typeof studyScopeSchema>;
export type StudySettings = z.infer<typeof studySettingsSchema>;
export type DeckCounts = z.infer<typeof deckCountsSchema>;
export type SyncResult = z.infer<typeof syncResultSchema>;
export type StudyFit = z.infer<typeof studyFitSchema>;
export type StudyErrorValue = z.infer<typeof studyErrorSchema>;

export class StudyError extends Error {
  readonly kind: StudyErrorValue["kind"];
  constructor(value: StudyErrorValue) {
    super(value.message);
    this.name = "StudyError";
    this.kind = value.kind;
  }
}

export async function request<Schema extends z.ZodType>(
  payload: Request,
  schema: Schema,
): Promise<z.output<Schema>> {
  if (payload.action.startsWith("study-")) studyRequestSchema.parse(payload);
  const body = JSON.stringify(payload);
  if (isTauri()) {
    let result: string;
    try {
      result = await invoke<string>("request", { payload: body });
    } catch (error) {
      if (typeof error !== "string" || !payload.action.startsWith("study-"))
        throw error;
      try {
        throw new StudyError(studyErrorSchema.parse(JSON.parse(error)));
      } catch (parsed) {
        if (parsed instanceof SyntaxError) throw new Error(error);
        throw parsed;
      }
    }
    return schema.parse(JSON.parse(result));
  }
  return connected(payload.action, async () => {
    const response = await fetch("/api/request", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-flashcards": "1" },
      body,
    });
    if (!response.ok) {
      if (payload.action.startsWith("study-") && response.status === 422)
        throw new StudyError(studyErrorSchema.parse(await response.json()));
      throw new Error(await response.text());
    }
    return schema.parse(await response.json());
  });
}

export async function watchWorkspace(
  root: string,
  changed: (paths: string[]) => void,
): Promise<() => void> {
  if (isTauri())
    return watch(
      root,
      (event) => {
        if (
          event.type !== "any" &&
          event.type !== "other" &&
          "access" in event.type
        )
          return;
        changed(event.paths);
      },
      { recursive: true, delayMs: 300 },
    );
  const hot = import.meta.hot;
  if (!hot) throw new Error("The development server must provide HMR.");
  const listener = (data: { root: string; path: string }) => {
    if (data.root === root) changed([data.path]);
  };
  hot.on("flashcards:changed", listener);
  const response = await fetch("/api/watch", {
    method: "POST",
    headers: { "x-flashcards": "1" },
    body: root,
  });
  if (!response.ok) throw new Error(await response.text());
  return () => hot.off("flashcards:changed", listener);
}
