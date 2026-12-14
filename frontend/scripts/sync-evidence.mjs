import {
  readFileSync,
  writeFileSync,
  mkdirSync,
} from "node:fs";

import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const frontendRoot = resolve(
  dirname(fileURLToPath(import.meta.url)),
  "..",
);

const projectRoot = resolve(frontendRoot, "..");

const tracesDir = resolve(
  projectRoot,
  "evaluations/submission_traces",
);

const reportsDir = resolve(
  projectRoot,
  "evaluations/reports",
);

const outputDir = resolve(frontendRoot, "src/data");

function readJson(path) {
  return JSON.parse(readFileSync(path, "utf8"));
}

const index = readJson(
  resolve(tracesDir, "index.json"),
);

const traces = index.traces.map((item) => {
  if (!/^B\d{2}_trace\.json$/.test(item.filename)) {
    throw new Error(
      `Unexpected trace filename: ${item.filename}`,
    );
  }

  const trace = readJson(
    resolve(tracesDir, item.filename),
  );

  if (
    trace.case_id !== item.case_id ||
    trace.event_id !== item.event_id ||
    trace.decision.actual !== item.decision ||
    trace.decision.llm_called !== item.llm_called
  ) {
    throw new Error(
      `Trace index mismatch: ${item.case_id}`,
    );
  }

  if (
    trace.simulation !== true ||
    trace.evaluation.external_action_executed !== false
  ) {
    throw new Error(
      `Unexpected execution mode: ${item.case_id}`,
    );
  }

  return trace;
});

if (traces.length !== index.trace_count) {
  throw new Error("Trace count mismatch");
}

const approvalTrace = readJson(
  resolve(tracesDir, "approval_execution_trace.json"),
);

const comparison = readJson(
  resolve(reportsDir, "benchmark_comparison.json"),
);

const offline = readJson(
  resolve(reportsDir, "benchmark_results_offline.json"),
);

const live = readJson(
  resolve(reportsDir, "benchmark_results_live.json"),
);

mkdirSync(outputDir, { recursive: true });

function saveJson(filename, data) {
  writeFileSync(
    resolve(outputDir, filename),
    JSON.stringify(data, null, 2) + "\n",
    "utf8",
  );
}

saveJson("traces.json", {
  project: index.project,
  execution_mode: index.execution_mode,
  trace_count: traces.length,
  traces,
  approval_trace: approvalTrace,
  limitations: index.limitations,
});

saveJson("evaluation.json", {
  comparison,
  offline,
  live,
});

console.log("Decision traces:", traces.length);
console.log("Approval traces: 1");
console.log("Total exported traces:", traces.length + 1);
console.log("Benchmark scenarios:", comparison.cases.length);
console.log("Evidence synchronization: PASS");
