// Run with Bun from the trusted BottleShip root. Input is symbol metadata only.
import { pathToFileURL } from "node:url";
import path from "node:path";

const source = file => import(pathToFileURL(path.resolve("src/worker/tools", file)).href);
const { ApiCoverageIndex } = await source("api-coverage.ts");
const { buildCensus } = await source("import-census.ts");
const index = ApiCoverageIndex.load(process.cwd());
const refs = await Bun.stdin.json();
const report = {};
for (const delay of [false, true]) {
    const rows = refs.filter(r => r.delayLoad === delay)
        .map(r => ({ ...r, entrypoint: true, fromPe: "target", callSites: 0 }));
    const result = buildCensus("local", rows, index, new Map());
    report[delay ? "delayed" : "normal"] = {
        entries: rows.length,
        counts: result.totals,
        review: result.workOrder.map(({dll, name, status}) => ({dll, name, status})),
    };
}
console.log(JSON.stringify(report, null, 2));
