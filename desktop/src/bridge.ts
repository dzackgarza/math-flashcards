import { invoke, isTauri } from "@tauri-apps/api/core";
import { watch } from "@tauri-apps/plugin-fs";
import type { ValidateFunction } from "ajv";
import { z } from "zod";
import { connected } from "./queues";
import type {
  Request as StudyRequest,
  StudyError as StudyErrorValue,
} from "./generated/study";
import * as validators from "./generated/study-validators";
export type {
  DeckCounts,
  Fit as StudyFit,
  Scope as StudyScope,
  Settings as StudySettings,
  StudyDeck,
  StudyNext,
  StudyOpen,
  SyncResult,
} from "./generated/study";

function contract<Value>(validate: ValidateFunction<Value>) {
  return z.custom<Value>().superRefine((value, context) => {
    if (validate(value)) return;
    for (const error of validate.errors ?? [])
      context.addIssue({
        code: "custom",
        message: error.message,
        path: error.instancePath.split("/").slice(1),
      });
  });
}

const generationSchema = z.number().int().nonnegative();
export const digestSchema = z.string().regex(/^[a-f0-9]{64}$/);
export const deckPathSchema = contract(validators.DeckPath);
export const studyRequestSchema = contract(validators.Request);
export const studySettingsSchema = contract(validators.Settings);
export const studyOpenSchema = contract(validators.StudyOpen);
export const studyNextSchema = contract(validators.StudyNext);
export const studyRereadSchema = contract(validators.StudyReread);
export const studyBegunSchema = contract(validators.Begun);
export const deckCountsSchema = contract(validators.DeckCounts);
export const syncResultSchema = contract(validators.SyncResult);
export const studyViewStartedSchema = contract(validators.ViewStarted);
export const studyFitSchema = contract(validators.Fit);
export const storeCopySchema = contract(validators.StoreCopy);
export const studyErrorSchema = contract(validators.StudyError);
export const studyDoneSchema = contract(validators.Value);
export const sessionSchema = z.object({
  root: z.string().startsWith("/"),
  generation: generationSchema,
});
export type Session = z.infer<typeof sessionSchema>;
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
const revisionKeySchema = z.object({
  path: deckPathSchema,
  revision: digestSchema,
});
const derivedCacheInputSchema = z.object({
  workspace: z.string(),
  generation: generationSchema,
  producer: digestSchema,
});
const problemCacheInputSchema = derivedCacheInputSchema.extend({
  assets: digestSchema,
});
const absentRecordSchema = z.object({
  state: z.enum(["pending", "superseded"]),
  path: deckPathSchema,
});
export const problemCacheRequestSchema = z.discriminatedUnion("action", [
  problemCacheInputSchema.extend({
    action: z.literal("problems"),
    entries: z.array(revisionKeySchema).min(1).max(8),
  }),
  problemCacheInputSchema.extend({
    action: z.literal("store-problems"),
    entries: z
      .array(revisionKeySchema.extend({ problems: z.array(problemSchema) }))
      .min(1)
      .max(8),
  }),
]);
export const problemCacheSchema = z.object({
  session: sessionSchema,
  results: z.array(
    z.discriminatedUnion("state", [
      revisionKeySchema.extend({
        state: z.literal("ready"),
        producer: digestSchema,
        assets: digestSchema,
        problems: z.array(problemSchema),
      }),
      absentRecordSchema,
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
export const searchCacheRequestSchema = z.discriminatedUnion("action", [
  derivedCacheInputSchema.extend({
    action: z.literal("search"),
    entries: z.array(revisionKeySchema).min(1).max(8),
  }),
  derivedCacheInputSchema.extend({
    action: z.literal("store-search"),
    entries: z
      .array(revisionKeySchema.extend({ cards: z.array(searchCardSchema) }))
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
      absentRecordSchema,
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
