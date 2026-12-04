import { useEffect, useRef, useState } from "react";
import { useHotkeys } from "@mantine/hooks";
import {
  Alert,
  Button,
  Group,
  Loader,
  Modal,
  Stack,
  Table,
  Text,
} from "@mantine/core";
import {
  analysisListSchema,
  analysisResultSchema,
  request,
  type Analysis,
  type AnalysisTable,
} from "./bridge";

const numbers = new Intl.NumberFormat(undefined, {
  maximumSignificantDigits: 6,
});
const wholeNumbers = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 0,
});

function formatNumber(value: number) {
  return Number.isInteger(value)
    ? wholeNumbers.format(value)
    : numbers.format(value);
}

function byCodePoints(left: Analysis, right: Analysis) {
  const a = Array.from(left.title, (character) => character.codePointAt(0)!);
  const b = Array.from(right.title, (character) => character.codePointAt(0)!);
  for (let index = 0; index < Math.min(a.length, b.length); index += 1)
    if (a[index] !== b[index]) return a[index] - b[index];
  return a.length - b.length;
}

function failureText(failure: unknown) {
  return failure instanceof Error ? failure.message : String(failure);
}

export function Statistics({
  record,
  onClose,
}: {
  record: string;
  onClose: () => void;
}) {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [result, setResult] = useState<AnalysisTable | null>(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(true);
  const [running, setRunning] = useState(false);
  const [selected, setSelected] = useState("");
  const generation = useRef(0);
  useHotkeys(
    [
      [
        "Escape",
        (event) => {
          event.stopPropagation();
          onClose();
        },
      ],
    ],
    [],
    true,
  );
  useEffect(() => {
    let active = true;
    request({ action: "analysis-list" }, analysisListSchema)
      .then((items) => {
        if (active) setAnalyses([...items].sort(byCodePoints));
      })
      .catch((failure) => {
        if (active) setError(failureText(failure));
      })
      .finally(() => {
        if (active) setPending(false);
      });
    return () => {
      active = false;
      generation.current++;
    };
  }, []);

  async function run(analysis: Analysis) {
    const token = ++generation.current;
    setSelected(analysis.name);
    setResult(null);
    setError("");
    setRunning(true);
    try {
      const table = await request(
        { action: "analysis-run", record, name: analysis.name },
        analysisResultSchema,
      );
      if (token !== generation.current) return;
      if ("kind" in table) {
        setError(table.message);
        if (table.kind === "UnknownAnalysis") {
          const items = await request(
            { action: "analysis-list" },
            analysisListSchema,
          );
          if (token === generation.current)
            setAnalyses([...items].sort(byCodePoints));
        }
      } else setResult(table);
    } catch (failure) {
      if (token === generation.current) setError(failureText(failure));
    } finally {
      if (token === generation.current) setRunning(false);
    }
  }

  return (
    <Modal
      opened
      title="Statistics"
      onClose={onClose}
      size="xl"
      closeOnEscape={false}
    >
      <Stack className="statistics">
        {analyses.map((analysis) => (
          <Stack key={analysis.name} gap="xs">
            <Button
              variant={selected === analysis.name ? "light" : "default"}
              disabled={running}
              onClick={() => void run(analysis)}
            >
              {analysis.title}
            </Button>
            <Text size="sm">{analysis.summary}</Text>
            {analysis.failure && (
              <Text size="sm" c="red">
                {analysis.failure}
              </Text>
            )}
          </Stack>
        ))}
        {pending && <Loader aria-label="Loading analyses" />}
        {running && (
          <Group gap="xs">
            <Loader size="sm" />
            <Text>Running analysis</Text>
          </Group>
        )}
        {error && (
          <Alert color="red" title="Analysis could not run">
            {error}
          </Alert>
        )}
        {result && (
          <>
            <Table.ScrollContainer minWidth={550}>
              <Table captionSide="top" striped>
                <Table.Caption>{result.analysis.title}</Table.Caption>
                <Table.Thead>
                  <Table.Tr>
                    {result.columns.map((column, index) => (
                      <Table.Th key={index}>
                        {column.name}
                        {column.unit && (
                          <Text size="sm" c="dimmed">
                            {column.unit}
                          </Text>
                        )}
                      </Table.Th>
                    ))}
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {result.rows.map((row, index) => (
                    <Table.Tr key={index}>
                      {row.map((cell, column) => (
                        <Table.Td
                          key={column}
                          title={cell === null ? "Not recorded" : undefined}
                        >
                          {cell === null
                            ? "—"
                            : typeof cell === "number"
                              ? formatNumber(cell)
                              : cell}
                        </Table.Td>
                      ))}
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Table.ScrollContainer>
            {!result.rows.length && <Text>No observations yet.</Text>}
          </>
        )}
      </Stack>
    </Modal>
  );
}
