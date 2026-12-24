import Ajv2020 from "ajv/dist/2020";
import standaloneCode from "ajv/dist/standalone";
import { compile, type JSONSchema } from "json-schema-to-typescript";
import { fileURLToPath } from "node:url";

const directory = new URL("../src/generated/", import.meta.url);
const schema: JSONSchema = JSON.parse(
  await Bun.file(new URL("study.schema.json", directory)).text(),
  (key, value) =>
    key === "title" && typeof value === "string" ? undefined : value,
);
const names = Object.keys(schema.properties ?? {});

const ajv = new Ajv2020({
  allErrors: true,
  inlineRefs: false,
  code: { source: true, esm: true },
});
ajv.addKeyword("discriminator");
ajv.addSchema(schema, "study");
await Bun.write(
  new URL("study-validators.js", directory),
  standaloneCode(
    ajv,
    Object.fromEntries(
      names.map((name) => [name, `study#/properties/${name}`]),
    ),
  ),
);
const bundle = await Bun.build({
  entrypoints: [fileURLToPath(new URL("study-validators.js", directory))],
  outdir: fileURLToPath(directory),
  format: "esm",
  target: "browser",
  minify: true,
});
if (!bundle.success) throw new AggregateError(bundle.logs);

await Bun.write(
  new URL("study.d.ts", directory),
  await compile(schema, "StudyContract", {
    additionalProperties: false,
    ignoreMinAndMaxItems: true,
  }),
);
await Bun.write(
  new URL("study-validators.d.ts", directory),
  [
    'import type { ValidateFunction } from "ajv";',
    'import type { StudyContract } from "./study";',
    ...names.map(
      (name) =>
        `export declare const ${name}: ValidateFunction<StudyContract["${name}"]>;`,
    ),
    "",
  ].join("\n"),
);
