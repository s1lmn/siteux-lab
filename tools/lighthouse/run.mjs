/**
 * Generate standalone Lighthouse reports and machine-readable LHRs for the
 * four local storefront configurations. No target URL is accepted.
 */
import http from "node:http";
import { once } from "node:events";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { resolve } from "node:path";
import lighthouse, { desktopConfig } from "lighthouse";
import { launch } from "chrome-launcher";

const docs = fileURLToPath(new URL("../../docs/", import.meta.url));
const destination = process.env.SITEUX_LH_OUTPUT
  ? resolve(process.env.SITEUX_LH_OUTPUT)
  : resolve(docs, "evidence/lighthouse");
const contentTypes = {
  "/store.html": "text/html; charset=utf-8",
  "/store.js": "text/javascript; charset=utf-8",
  "/store.css": "text/css; charset=utf-8",
};
const localAsset = /^\/art\/[a-z]+\.svg$/;

const server = http.createServer(async (req, res) => {
  const request = new URL(req.url ?? "/", "http://127.0.0.1");
  const { pathname } = request;
  const contentType = contentTypes[pathname] || (localAsset.test(pathname) ? "image/svg+xml" : null);
  if (!contentType || !["GET", "HEAD"].includes(req.method)) {
    res.writeHead(404);
    res.end();
    return;
  }
  try {
    const contents = await readFile(resolve(docs, "." + pathname));
    res.writeHead(200, {
      "Content-Type": contentType,
      "Content-Length": contents.length,
      "Cache-Control": "no-store",
    });
    res.end(req.method === "HEAD" ? undefined : contents);
  } catch {
    res.writeHead(404);
    res.end();
  }
});
server.listen(0, "127.0.0.1");
await once(server, "listening");
const origin = `http://127.0.0.1:${server.address().port}`;
const chromeFlags = ["--headless", "--disable-dev-shm-usage"];
if (process.env.SITEUX_LH_NO_SANDBOX === "1") chromeFlags.push("--no-sandbox");

const metrics = {
  fcp_ms: "first-contentful-paint",
  lcp_ms: "largest-contentful-paint",
  tbt_ms: "total-blocking-time",
  cls: "cumulative-layout-shift",
  speed_index_ms: "speed-index",
  transfer_bytes: "total-byte-weight",
};
const reportRows = [];
try {
  await mkdir(destination, { recursive: true });
  for (const [mode, config] of [["mobile", undefined], ["desktop", desktopConfig]]) {
    for (const variant of ["before", "after"]) {
      // A fresh browser profile per case, independent of the order of the cases.
      const chrome = await launch({
        chromePath: process.env.CHROME_PATH,
        chromeFlags,
        logLevel: "error",
      });
      try {
        const url = `${origin}/store.html?v=${variant}`;
        const result = await lighthouse(url, {
          port: chrome.port,
          logLevel: "error",
          output: ["html", "json"],
          locale: "en-US",
          onlyCategories: ["performance", "accessibility", "best-practices", "seo"],
        }, config);
        if (!result || result.lhr.runtimeError || result.lhr.finalDisplayedUrl !== url) {
          throw new Error(`Incomplete Lighthouse run for ${variant}-${mode}: ${JSON.stringify(result?.lhr.runtimeError)}`);
        }
        const { lhr, report } = result;
        if (lhr.configSettings.formFactor !== mode) throw new Error("Wrong Lighthouse preset");
        if (Object.values(lhr.categories).some((item) => !Number.isFinite(item.score))) {
          throw new Error("At least one Lighthouse category has no numeric score");
        }
        const basename = `${variant}-${mode}`;
        await writeFile(resolve(destination, basename + ".html"), report[0]);
        await writeFile(resolve(destination, basename + ".json"), report[1]);
        const dimensions = lhr.configSettings.screenEmulation;
        const row = {
          variant, mode,
          lighthouse: lhr.lighthouseVersion,
          chrome: lhr.environment.hostUserAgent,
          recorded_utc: lhr.fetchTime,
          viewport: { width: dimensions.width, height: dimensions.height, deviceScaleFactor: dimensions.deviceScaleFactor },
          throttling_method: lhr.configSettings.throttlingMethod,
          scores: Object.fromEntries(Object.entries(lhr.categories).map(([id, category]) => [id, Math.round(100 * category.score)])),
          metrics: Object.fromEntries(Object.entries(metrics).map(([label, id]) => [label, lhr.audits[id]?.numericValue ?? null])),
          warnings: lhr.runWarnings,
        };
        reportRows.push(row);
        console.log(basename, row.scores, row.metrics);
      } finally {
        await chrome.kill();
      }
    }
  }
  await writeFile(resolve(destination, "summary.json"), JSON.stringify({
    scenario: "Initial navigation to the empty local storefront, before placing any item.",
    runs_per_configuration: 1,
    data_type: "Simulated lab environment, not field data or a conversion study.",
    reports: reportRows,
  }, null, 2) + "\n");
} finally {
  await new Promise((resolve) => server.close(resolve));
}
