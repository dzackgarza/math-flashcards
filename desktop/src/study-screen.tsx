import {
  Fragment,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  Alert,
  Button,
  Divider,
  Group,
  Kbd,
  Modal,
  Stack,
  Table,
  Text,
  TextInput,
  Title,
} from "@mantine/core";
import { useForm } from "@mantine/form";
import { z } from "zod";
import { useHotkeys } from "@mantine/hooks";
import {
  request,
  studyNextSchema,
  studyOpenSchema,
  studySettingsSchema,
  studyFitSchema,
  storeCopySchema,
  StudyError,
  type StudyFit,
  type StudyNext,
  type StudyOpen,
} from "./bridge";
import { SideEditor } from "./editor";
import { endPresentation, recordReveal } from "./study";
import type { MathJaxRuntime } from "./math";
import { isTauri } from "@tauri-apps/api/core";
import { revealItemInDir } from "@tauri-apps/plugin-opener";
import { dirname, isAbsolute } from "pathe";
import { open } from "@tauri-apps/plugin-dialog";

type Grade = "again" | "hard" | "good" | "easy";
const grades: Grade[] = ["again", "hard", "good", "easy"];
const gradeNames: Record<Grade, string> = {
  again: "Again",
  hard: "Hard",
  good: "Good",
  easy: "Easy",
};

type DialogAction = "load" | "save" | "fit" | "apply" | "copy";

function failureText(failure: unknown) {
  return failure instanceof Error ? failure.message : String(failure);
}

function shortest(value: number) {
  for (let digits = 1; digits < 17; digits += 1) {
    const text = value.toPrecision(digits);
    if (Math.fround(Number(text)) === Math.fround(value))
      return String(Number(text));
  }
  return String(value);
}

function StudySettings({
  workspace,
  onSaved,
  onClose,
  onCopied,
}: {
  workspace: string;
  onSaved: () => Promise<void>;
  onClose: () => void;
  onCopied: () => Promise<void>;
}) {
  const form = useForm({
    initialValues: {
      new_per_day: "",
      reviews_per_day: "",
      desired_retention: "",
    },
  });
  const [ready, setReady] = useState(false);
  const [fit, setFit] = useState<StudyFit | null>(null);
  const [fitting, setFitting] = useState(false);
  const [destination, setDestination] = useState("");
  const [destinationError, setDestinationError] = useState("");
  const [copying, setCopying] = useState(false);
  const [copied, setCopied] = useState("");
  const copyStatus = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    if (copied && !copying)
      copyStatus.current?.scrollIntoView({ block: "nearest" });
  }, [copied, copying]);
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<{
    action: DialogAction;
    text: string;
  } | null>(null);
  const fail = (action: DialogAction, cause: unknown) =>
    setFailure({ action, text: failureText(cause) });
  const failed = (action: DialogAction) =>
    failure?.action === action && <Alert color="red">{failure.text}</Alert>;
  useHotkeys(
    [
      [
        "Escape",
        (event) => {
          event.stopPropagation();
          if (!pending) onClose();
        },
      ],
    ],
    [],
    true,
  );
  useEffect(() => {
    let active = true;
    request({ action: "study-open", workspace }, studyOpenSchema)
      .then((opened) => {
        if (!active) return;
        if (opened.state !== "Open")
          throw new Error("Attach a study store before changing settings.");
        const values = {
          new_per_day: shortest(opened.settings.new_per_day),
          reviews_per_day: shortest(opened.settings.reviews_per_day),
          desired_retention: shortest(opened.settings.desired_retention),
        };
        form.setValues(values);
        form.resetDirty(values);
        setFit(opened.fit);
        setReady(true);
      })
      .catch((cause) => {
        if (active) fail("load", cause);
      });
    return () => {
      active = false;
    };
  }, [workspace]);
  async function save(values: typeof form.values) {
    const parsed = studySettingsSchema.safeParse({
      new_per_day: values.new_per_day.trim() ? Number(values.new_per_day) : NaN,
      reviews_per_day: values.reviews_per_day.trim()
        ? Number(values.reviews_per_day)
        : NaN,
      desired_retention: values.desired_retention.trim()
        ? Number(values.desired_retention)
        : NaN,
    });
    if (!parsed.success) {
      form.setErrors(
        Object.fromEntries(
          parsed.error.issues.map((issue) => [
            issue.path[0],
            issue.path[0] === "desired_retention"
              ? "Enter a target from 0.70 to 0.99."
              : "Enter a whole number from 0 to 9999.",
          ]),
        ),
      );
      return;
    }
    setPending(true);
    setFailure(null);
    try {
      await request(
        { action: "study-set-settings", workspace, settings: parsed.data },
        studySettingsSchema,
      );
      await onSaved();
      onClose();
    } catch (cause) {
      fail("save", cause);
    } finally {
      setPending(false);
    }
  }

  async function fitScheduler() {
    setPending(true);
    setFitting(true);
    setFit(null);
    setFailure(null);
    try {
      setFit(await request({ action: "study-fit", workspace }, studyFitSchema));
    } catch (cause) {
      fail("fit", cause);
    } finally {
      setPending(false);
      setFitting(false);
    }
  }

  async function applyFit() {
    if (!fit) return;
    setPending(true);
    setFailure(null);
    try {
      await request(
        { action: "study-apply-fit", workspace, parameters: fit.parameters },
        studySettingsSchema,
      );
      await onSaved();
      onClose();
    } catch (cause) {
      fail("apply", cause);
    } finally {
      setPending(false);
    }
  }

  async function closeFit() {
    setPending(true);
    setFailure(null);
    try {
      await request(
        { action: "study-close-fit", workspace },
        z.strictObject({}),
      );
      setFit(null);
    } catch (cause) {
      fail("apply", cause);
    } finally {
      setPending(false);
    }
  }

  async function saveCopy() {
    if (!isAbsolute(destination.trim())) {
      setDestinationError("Enter an absolute folder path.");
      return;
    }
    setDestinationError("");
    setPending(true);
    setCopying(true);
    setCopied("");
    setFailure(null);
    try {
      const result = await request(
        { action: "study-copy", workspace, directory: destination.trim() },
        storeCopySchema,
      );
      setCopied(result.path);
      await onCopied();
    } catch (cause) {
      fail("copy", cause);
    } finally {
      setPending(false);
      setCopying(false);
    }
  }
  const retained =
    fit !== null &&
    fit.parameters.length === fit.current.length &&
    fit.parameters.every(
      (value, index) => Math.fround(value) === Math.fround(fit.current[index]),
    );
  return (
    <Modal
      opened
      title="Study settings"
      onClose={onClose}
      closeOnEscape={false}
      closeOnClickOutside={!pending}
      withCloseButton={!pending}
    >
      <form onSubmit={form.onSubmit(save)}>
        <Stack>
          <Text size="sm">
            These settings apply to the whole workspace. Initial values are Anki
            defaults.
          </Text>
          {failed("load")}
          <TextInput
            label="New cards per day"
            description="Whole number from 0 to 9999"
            inputMode="numeric"
            disabled={!ready || pending}
            {...form.getInputProps("new_per_day")}
          />
          <TextInput
            label="Reviews per day"
            description="Whole number from 0 to 9999"
            inputMode="numeric"
            disabled={!ready || pending}
            {...form.getInputProps("reviews_per_day")}
          />
          <TextInput
            label="Target recall"
            description="0.70 to 0.99. A higher target schedules reviews sooner."
            inputMode="decimal"
            disabled={!ready || pending}
            {...form.getInputProps("desired_retention")}
          />
          <Button type="submit" disabled={!ready || pending}>
            Save settings
          </Button>
          {failed("save")}
          {form.isDirty() && (
            <Text size="sm">Save changed settings before fitting.</Text>
          )}
          <Button
            variant="default"
            disabled={!ready || pending || form.isDirty()}
            loading={fitting}
            onClick={() => void fitScheduler()}
          >
            Fit scheduler
          </Button>
          {failed("fit")}
          {fitting && (
            <Text role="status">Fitting scheduler to stored reviews…</Text>
          )}
          {fit && (
            <Stack component="section" aria-label="Scheduler fit">
              <Title order={3}>Scheduler fit</Title>
              <Text size="sm">Review observations used: {fit.reviews}</Text>
              <Text size="sm">
                Lower log loss and RMSE mean closer predictions of the stored
                self-graded recall. These measures describe the history used for
                fitting.
              </Text>
              <Table>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>Measure</Table.Th>
                    <Table.Th>Current</Table.Th>
                    <Table.Th>Fitted</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  <Table.Tr>
                    <Table.Th>Log loss</Table.Th>
                    <Table.Td>{fit.current_log_loss.toPrecision(6)}</Table.Td>
                    <Table.Td>{fit.log_loss.toPrecision(6)}</Table.Td>
                  </Table.Tr>
                  <Table.Tr>
                    <Table.Th>RMSE</Table.Th>
                    <Table.Td>{fit.current_rmse_bins.toPrecision(6)}</Table.Td>
                    <Table.Td>{fit.rmse_bins.toPrecision(6)}</Table.Td>
                  </Table.Tr>
                </Table.Tbody>
              </Table>
              {retained && (
                <Text size="sm">Anki retained the current parameters.</Text>
              )}
              <details>
                <summary>Current parameters</summary>
                <Text size="xs" style={{ overflowWrap: "anywhere" }}>
                  {fit.current.map(shortest).join(", ")}
                </Text>
              </details>
              <details>
                <summary>Fitted parameters</summary>
                <Text size="xs" style={{ overflowWrap: "anywhere" }}>
                  {fit.parameters.map(shortest).join(", ")}
                </Text>
              </details>
              <Group>
                {!retained && (
                  <Button
                    disabled={pending || form.isDirty()}
                    onClick={() => void applyFit()}
                  >
                    Apply fit
                  </Button>
                )}
                <Button
                  variant="default"
                  disabled={pending}
                  onClick={() => void closeFit()}
                >
                  Close fit
                </Button>
              </Group>
              {failed("apply")}
            </Stack>
          )}
          <Title order={3}>Save a copy</Title>
          <Text size="sm">
            Copy the complete study store to a chosen folder. This includes
            scheduling, recorded history, and retained images.
          </Text>
          <TextInput
            label="Copy destination"
            value={destination}
            error={destinationError || undefined}
            onChange={(event) => {
              setDestination(event.currentTarget.value);
              setDestinationError("");
            }}
            disabled={pending}
          />
          {isTauri() && (
            <Button
              variant="default"
              disabled={pending}
              onClick={async () => {
                try {
                  const directory = await open({
                    directory: true,
                    multiple: false,
                    title: "Choose a destination for the study store",
                  });
                  if (directory) setDestination(directory);
                } catch (cause) {
                  fail("copy", cause);
                }
              }}
            >
              Choose copy folder
            </Button>
          )}
          <Button
            disabled={pending || !destination.trim()}
            loading={copying}
            onClick={() => void saveCopy()}
          >
            Save a copy
          </Button>
          {failed("copy")}
          {copying && <Text role="status">Saving the study store…</Text>}
          {copied && !copying && (
            <Text
              ref={copyStatus}
              role="status"
              size="sm"
              style={{ overflowWrap: "anywhere" }}
            >
              Copy saved: {copied}
            </Text>
          )}
        </Stack>
      </form>
    </Modal>
  );
}

function nextLearning(seconds: number | null, later: number) {
  if (seconds === null || seconds >= 86400) return "";
  const [size, one, many] =
    seconds < 60
      ? [1, "second", "seconds"]
      : seconds < 3600
        ? [60, "minute", "minutes"]
        : [3600, "hour", "hours"];
  const amount = Math.round(seconds / size);
  const remaining =
    later === 1
      ? "There is one remaining learning card due later today."
      : `There are ${later} learning cards due later today.`;
  return `The next learning card will be ready in ${amount} ${amount === 1 ? one : many}. ${remaining}`;
}

function overlayKey(event: KeyboardEvent) {
  if (!(event.target instanceof Element)) return false;
  if (event.target.closest("[role=dialog]")) return true;
  return event.key === "Escape" && event.target.closest("[role=menu]") !== null;
}

export function StudyStoreChoice({
  workspace,
  stores,
  onAttached,
  onClose,
}: {
  workspace: string;
  stores: Extract<StudyOpen, { state: "Unattached" }>["stores"];
  onAttached: () => void;
  onClose: () => void;
}) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function attach(store: string | null) {
    if (pending) return;
    setPending(true);
    setError("");
    try {
      const opened = await request(
        {
          action: "study-attach",
          workspace,
          choice:
            store === null ? { kind: "new" } : { kind: "existing", store },
        },
        studyOpenSchema,
      );
      if (opened.state !== "Open")
        throw new Error("The study store did not attach.");
      onAttached();
    } catch (failure) {
      setError(String(failure));
    } finally {
      setPending(false);
    }
  }
  return (
    <Modal
      opened
      title="Choose a study store"
      onClose={onClose}
      size="lg"
      closeOnClickOutside={!pending}
      closeOnEscape={!pending}
      withCloseButton={!pending}
    >
      <Stack>
        <Text>
          Attach the learning history for this workspace, or start a new store.
        </Text>
        {error && <Alert color="red">{error}</Alert>}
        {stores.map((store) => (
          <Stack
            key={store.store}
            gap="xs"
            component="section"
            aria-label={store.paths.at(-1)}
          >
            <Text fw={600} style={{ overflowWrap: "anywhere" }}>
              {store.paths.at(-1)}
            </Text>
            <Text size="sm">
              {store.path_exists
                ? "Folder exists"
                : "Folder moved or unavailable"}
            </Text>
            <Text size="sm">
              Last used: {new Date(store.last_used).toLocaleString()}
            </Text>
            <Group>
              <Text>Cards: {store.cards}</Text>
              <Text>Grades: {store.responses}</Text>
            </Group>
            {store.paths.length > 1 && (
              <Text size="sm" c="dimmed">
                Earlier paths: {store.paths.slice(0, -1).join(", ")}
              </Text>
            )}
            <Button
              variant="default"
              aria-label={`Attach ${store.paths.at(-1)}`}
              disabled={pending}
              onClick={() => void attach(store.store)}
            >
              Attach
            </Button>
          </Stack>
        ))}
        <Group justify="space-between">
          <Button variant="subtle" disabled={pending} onClick={onClose}>
            Keep editing
          </Button>
          <Button disabled={pending} onClick={() => void attach(null)}>
            Start new
          </Button>
        </Group>
      </Stack>
    </Modal>
  );
}

const countNames = ["new", "learning", "review"] as const;

function RemainingCounts({
  counts,
  queue,
}: {
  counts: StudyNext["counts"];
  queue: Extract<StudyNext, { state: "Card" }>["queue"];
}) {
  return (
    <Text size="sm" className="study-remaining" aria-label="Remaining cards">
      {countNames.map((name, index) => (
        <Fragment key={name}>
          {index > 0 && " + "}
          <span
            className={[
              counts[name] ? `count-${name}` : "count-zero",
              name === queue ? "count-current" : "",
            ].join(" ")}
          >
            {counts[name]}
          </span>
        </Fragment>
      ))}
    </Text>
  );
}

function Presentation({
  workspace,
  session,
  card,
  mathjax,
  onNext,
  onGrading,
  onStopped,
  onRecordFailed,
  stopped,
  shortcuts,
  edit,
}: {
  workspace: string;
  session: number;
  card: Extract<StudyNext, { state: "Card" }>;
  mathjax: MathJaxRuntime | null;
  onNext: (next: StudyNext) => void;
  onGrading: (grading: boolean) => void;
  onStopped: (message: string) => void;
  onRecordFailed: (message: string) => void;
  stopped: boolean;
  shortcuts: boolean;
  edit: ReactNode;
}) {
  const clock = useRef({
    started: 0,
    revealed: null as number | null,
    away: null as number | null,
    unfocused: 0,
  });
  const sending = useRef(false);
  const answered = useRef(false);
  const ending = useRef<number | null>(null);
  const area = useRef<HTMLDivElement>(null);
  const rule = useRef<HTMLDivElement>(null);
  const [revealed, setRevealed] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  useLayoutEffect(() => {
    if (ending.current !== null) window.clearTimeout(ending.current);
    ending.current = null;
    const started = performance.now();
    clock.current = {
      started,
      revealed: null,
      away: document.hidden || !document.hasFocus() ? started : null,
      unfocused: 0,
    };
    function focus(event: Event) {
      const timing = clock.current;
      const now = Math.max(timing.started, event.timeStamp);
      if (document.hidden || !document.hasFocus()) timing.away ??= now;
      else if (timing.away !== null) {
        timing.unfocused += now - timing.away;
        timing.away = null;
      }
    }
    window.addEventListener("focus", focus);
    window.addEventListener("blur", focus);
    document.addEventListener("visibilitychange", focus);
    return () => {
      window.removeEventListener("focus", focus);
      window.removeEventListener("blur", focus);
      document.removeEventListener("visibilitychange", focus);
      if (answered.current) return;
      const timing = clock.current;
      const now = performance.now();
      const reveal_ms =
        timing.revealed === null
          ? null
          : Math.round(timing.revealed - timing.started);
      const unfocused_ms = Math.round(
        timing.unfocused + (timing.away === null ? 0 : now - timing.away),
      );
      ending.current = window.setTimeout(() => {
        void endPresentation(
          workspace,
          card.presentation,
          reveal_ms,
          unfocused_ms,
        ).catch((failure) => onRecordFailed(String(failure)));
      }, 0);
    };
  }, []);
  useEffect(() => {
    if (!revealed) return;
    let active = true;
    const images = Array.from(area.current?.querySelectorAll("img") ?? []);
    void Promise.all(
      images.map((image) =>
        image.complete
          ? Promise.resolve()
          : new Promise<void>((resolve) => {
              image.addEventListener("load", () => resolve(), { once: true });
              image.addEventListener("error", () => resolve(), { once: true });
            }),
      ),
    ).then(() => {
      if (active) rule.current?.scrollIntoView({ block: "start" });
    });
    return () => {
      active = false;
    };
  }, [revealed]);
  function reveal(at: number) {
    if (clock.current.revealed !== null || sending.current) return;
    const revealed = Math.max(clock.current.started, at);
    clock.current.revealed = revealed;
    setRevealed(true);
    void recordReveal(
      workspace,
      card.presentation,
      Math.round(revealed - clock.current.started),
    ).catch((failure) => onRecordFailed(String(failure)));
  }
  async function grade(value: Grade, at: number) {
    const timing = clock.current;
    if (timing.revealed === null || sending.current) return;
    sending.current = true;
    setPending(true);
    onGrading(true);
    setError("");
    try {
      const next = await request(
        {
          action: "study-answer",
          workspace,
          session,
          presentation: card.presentation,
          grade: value,
          timing: {
            reveal_ms: Math.round(timing.revealed - timing.started),
            grade_ms: Math.round(
              Math.max(timing.revealed, at) - timing.revealed,
            ),
            unfocused_ms: Math.round(
              timing.unfocused + (timing.away === null ? 0 : at - timing.away),
            ),
          },
        },
        studyNextSchema,
      );
      answered.current = true;
      onNext(next);
    } catch (failure) {
      if (failure instanceof StudyError && failure.kind === "StaleCard") {
        try {
          onNext(
            await request(
              { action: "study-next", workspace, session },
              studyNextSchema,
            ),
          );
        } catch (currentFailure) {
          setError(String(currentFailure));
          if (
            currentFailure instanceof StudyError &&
            currentFailure.kind === "StaleCard"
          )
            onStopped(String(currentFailure));
        }
      } else setError(String(failure));
    } finally {
      sending.current = false;
      setPending(false);
      onGrading(false);
    }
  }
  useEffect(() => {
    function key(event: KeyboardEvent) {
      if (
        shortcuts &&
        event.repeat &&
        (event.key === " " || event.key === "Enter")
      )
        event.preventDefault();
      if (
        !shortcuts ||
        event.repeat ||
        event.altKey ||
        event.ctrlKey ||
        event.metaKey ||
        sending.current ||
        stopped ||
        overlayKey(event)
      )
        return;
      if (event.key === " " || event.key === "Enter") {
        if (
          event.target instanceof Element &&
          event.target.closest("button, a, input, textarea, select")
        )
          return;
        event.preventDefault();
        if (clock.current.revealed === null) reveal(event.timeStamp);
        else void grade("good", event.timeStamp);
      } else if (
        ["1", "2", "3", "4"].includes(event.key) &&
        clock.current.revealed !== null
      ) {
        event.preventDefault();
        void grade(grades[Number(event.key) - 1], event.timeStamp);
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });
  return (
    <>
      {error && (
        <Alert color="red" title="Study could not continue">
          {error}
        </Alert>
      )}
      <div ref={area} className="study-card-area">
        <Text c="dimmed" size="sm">
          {card.deck}
        </Text>
        <SideEditor
          key={card.presentation + "front"}
          minHeight="0"
          media={card.media}
          references={card.references}
          side="front"
          value={card.front}
          mathjax={mathjax}
          editable={false}
          onChange={() => {}}
          workspace={workspace}
          path={card.deck}
        />
        {revealed && (
          <>
            <Divider ref={rule} my="md" />
            <SideEditor
              key={card.presentation + "back"}
              minHeight="0"
              media={card.media}
              references={card.references}
              side="back"
              value={card.back}
              mathjax={mathjax}
              editable={false}
              onChange={() => {}}
              workspace={workspace}
              path={card.deck}
            />
          </>
        )}
      </div>
      <div className="study-bottom">
        <div className="study-bottom-left">{edit}</div>
        {revealed ? (
          <div className="study-grades">
            {grades.map((value, index) => (
              <div key={value} className="study-grade">
                <Text size="sm">{card.labels[value]}</Text>
                <Button
                  variant="default"
                  fullWidth
                  autoFocus={value === "good"}
                  disabled={pending || stopped}
                  onClick={(event) => void grade(value, event.timeStamp)}
                >
                  {gradeNames[value]} <Kbd ml="sm">{index + 1}</Kbd>
                </Button>
              </div>
            ))}
          </div>
        ) : (
          <div className="study-reveal">
            <RemainingCounts counts={card.counts} queue={card.queue} />
            <Button
              autoFocus
              disabled={stopped}
              onClick={(event) => reveal(event.timeStamp)}
            >
              Show Answer <Kbd ml="sm">Space</Kbd>
            </Button>
          </div>
        )}
        <div />
      </div>
    </>
  );
}

export function StudyScreen({
  workspace,
  session,
  next,
  mathjax,
  record,
  onNext,
  onClose,
  onUndo,
  onEdit,
  undoReason,
  stopped,
  onStopped,
  onRecordFailed,
  onSettings,
  onCopied,
  shortcuts,
}: {
  workspace: string;
  session: number;
  next: StudyNext;
  mathjax: MathJaxRuntime | null;
  record: string;
  onNext: (next: StudyNext) => void;
  onClose: () => void;
  onUndo: () => Promise<void>;
  onEdit: () => Promise<void>;
  undoReason: string;
  stopped: { message: string; card: boolean } | null;
  onStopped: (message: string) => void;
  onRecordFailed: (message: string) => void;
  onSettings: () => Promise<void>;
  onCopied: () => Promise<void>;
  shortcuts: boolean;
}) {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [folderError, setFolderError] = useState("");
  const [actionError, setActionError] = useState("");
  const [pending, setPending] = useState(false);
  const [grading, setGrading] = useState(false);
  const gradingNow = useRef(false);
  const running = useRef(false);
  const busy = pending || grading || stopped !== null;
  async function act(action: () => Promise<void>) {
    if (running.current) return;
    running.current = true;
    setPending(true);
    setActionError("");
    try {
      await action();
    } catch (failure) {
      setActionError(String(failure));
    } finally {
      running.current = false;
      setPending(false);
    }
  }
  function showGrading(value: boolean) {
    gradingNow.current = value;
    setGrading(value);
  }
  useEffect(() => {
    function key(event: KeyboardEvent) {
      if (
        !shortcuts ||
        settingsOpen ||
        event.repeat ||
        event.altKey ||
        event.metaKey ||
        gradingNow.current ||
        overlayKey(event)
      )
        return;
      if (stopped !== null) {
        if (event.key !== "Escape") return;
        event.preventDefault();
        onClose();
        return;
      }
      const letter = event.key.toLowerCase();
      if (event.ctrlKey) {
        if (letter !== "z" || event.shiftKey) return;
        event.preventDefault();
        if (next.undoable) void act(onUndo);
      } else if (letter === "u") {
        event.preventDefault();
        if (next.undoable) void act(onUndo);
      } else if (letter === "e" && next.state === "Card") {
        event.preventDefault();
        void act(onEdit);
      } else if (letter === "o") {
        event.preventDefault();
        setSettingsOpen(true);
      } else if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [next, onUndo, onEdit, onClose, settingsOpen, shortcuts, stopped]);
  return (
    <Stack
      component="section"
      aria-label="Study session"
      className="study-screen"
      gap="md"
    >
      <Group justify="space-between" className="study-top">
        <Title order={2}>Study</Title>
        <Group gap="xs">
          <Button
            variant="default"
            disabled={busy}
            onClick={() => setSettingsOpen(true)}
          >
            Study settings
          </Button>
          <Button
            variant="default"
            aria-label="Undo"
            title={next.undoable ? "Undo the last grade" : undoReason}
            disabled={busy || !next.undoable}
            onClick={() => void act(onUndo)}
          >
            Undo <Kbd ml="sm">Ctrl Z</Kbd>
          </Button>
          <Button variant="default" disabled={grading} onClick={onClose}>
            Return to editor <Kbd ml="sm">Esc</Kbd>
          </Button>
        </Group>
      </Group>
      {actionError && <Alert color="red">{actionError}</Alert>}
      {stopped && !stopped.card ? (
        <Alert color="red" title="Study could not continue">
          {stopped.message}
        </Alert>
      ) : next.state === "Card" ? (
        <Presentation
          key={next.presentation}
          workspace={workspace}
          session={session}
          card={next}
          mathjax={mathjax}
          onNext={onNext}
          onGrading={showGrading}
          onStopped={onStopped}
          onRecordFailed={onRecordFailed}
          stopped={stopped !== null}
          shortcuts={!settingsOpen && shortcuts}
          edit={
            <Button
              variant="default"
              disabled={busy}
              onClick={() => void act(onEdit)}
            >
              Edit <Kbd ml="sm">E</Kbd>
            </Button>
          }
        />
      ) : (
        <Stack
          align="center"
          ta="center"
          maw="30em"
          mx="auto"
          py="xl"
          className="study-card-area"
        >
          <Title order={3}>
            Congratulations! You have finished this deck for now.
          </Title>
          <Text>{next.studied_today}</Text>
          {nextLearning(next.next_learning_seconds, next.learning_later) && (
            <Text>
              {nextLearning(next.next_learning_seconds, next.learning_later)}
            </Text>
          )}
          {next.review_limit_reached && (
            <Text>
              Today's review limit has been reached, but there are still cards
              waiting to be reviewed. For optimum memory, consider increasing
              the daily limit in the options.
            </Text>
          )}
          {next.new_limit_reached && (
            <Text>
              There are more new cards available, but the daily limit has been
              reached. You can increase the limit in the options, but please
              bear in mind that the more new cards you introduce, the higher
              your short-term review workload will become.
            </Text>
          )}
        </Stack>
      )}
      {(!stopped || stopped.card) && (
        <Stack gap="xs" className="study-record">
          <Text size="sm" c="dimmed">
            Study store: {dirname(record)}
          </Text>
          <Text size="sm" c="dimmed">
            Learning record: {record}
          </Text>
          {isTauri() && (
            <Button
              variant="subtle"
              onClick={() =>
                void revealItemInDir(record).catch((failure) =>
                  setFolderError(String(failure)),
                )
              }
            >
              Open study store folder
            </Button>
          )}
          {folderError && <Alert color="red">{folderError}</Alert>}
        </Stack>
      )}
      {settingsOpen && (
        <StudySettings
          workspace={workspace}
          onSaved={onSettings}
          onCopied={onCopied}
          onClose={() => setSettingsOpen(false)}
        />
      )}
    </Stack>
  );
}
