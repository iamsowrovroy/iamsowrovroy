import { writeFile } from "node:fs/promises";

const username = "iamsowrovroy";
const profileUrl = `https://github.com/${username}`;
const response = await fetch(profileUrl, {
  headers: { "user-agent": "profile-readme-card-updater" },
});
if (!response.ok) throw new Error(`GitHub profile fetch failed: HTTP ${response.status}`);
const html = await response.text();

const cells = [];
for (const tag of html.match(/<td\\b[^>]*>/gi) ?? []) {
  const date = tag.match(/data-date=["'](\\d{4}-\\d{2}-\\d{2})["']/i)?.[1];
  const level = tag.match(/data-level=["']([0-4])["']/i)?.[1];
  if (date && level !== undefined) cells.push({ date, level: Number(level) });
}
if (cells.length < 350) throw new Error(`Expected a full contribution calendar, found ${cells.length} cells`);

cells.sort((a, b) => a.date.localeCompare(b.date));
const total = html.match(/([\\d,]+) contributions? in the last year/i)?.[1] ?? "—";
const first = new Date(`${cells[0].date}T00:00:00Z`);
const cell = 11, gap = 4, step = cell + gap, left = 34, top = 63;
const columns = Math.ceil(cells.length / 7);
const width = 980, height = 190;
const palette = ["#132b40", "#0e4429", "#006d32", "#26a641", "#39d353"];
const rects = cells.map(({ date, level }) => {
  const day = new Date(`${date}T00:00:00Z`);
  const offset = Math.round((day - first) / 86400000);
  const x = left + Math.floor(offset / 7) * step;
  const y = top + day.getUTCDay() * step;
  const count = level === 0 ? 0 : level;
  return `<rect x="${x}" y="${y}" width="${cell}" height="${cell}" rx="2" fill="${palette[level]}"><title>${date}: level ${count}</title></rect>`;
}).join("");
const monthLabels = [];
let lastMonth = "";
for (const item of cells) {
  const month = item.date.slice(0, 7);
  const day = item.date.slice(8, 10);
  if (month !== lastMonth && day === "01") {
    const d = new Date(`${item.date}T00:00:00Z`);
    const offset = Math.round((d - first) / 86400000);
    monthLabels.push(`<text x="${left + Math.floor(offset / 7) * step}" y="45" fill="#9fb3c8" font-size="12">${d.toLocaleString("en-US", { month: "short", timeZone: "UTC" })}</text>`);
  }
  lastMonth = month;
}
const stamp = new Date().toISOString().slice(0, 10);
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title desc">
<title id="title">${total} contributions in the last year</title><desc id="desc">GitHub contribution activity calendar for ${username}, updated ${stamp}.</desc>
<rect width="100%" height="100%" rx="12" fill="#061426"/><text x="28" y="29" fill="#00D9FF" font-size="18" font-weight="700">${total} contributions in the last year</text>
${monthLabels.join("")}${rects}
<text x="28" y="178" fill="#9fb3c8" font-size="11">Less</text>
<rect x="62" y="167" width="11" height="11" rx="2" fill="#132b40"/><rect x="78" y="167" width="11" height="11" rx="2" fill="#0e4429"/><rect x="94" y="167" width="11" height="11" rx="2" fill="#006d32"/><rect x="110" y="167" width="11" height="11" rx="2" fill="#26a641"/><rect x="126" y="167" width="11" height="11" rx="2" fill="#39d353"/>
<text x="145" y="178" fill="#9fb3c8" font-size="11">More · Updated ${stamp}</text></svg>`;
await writeFile("assets/contribution-activity.svg", svg + "\\n");
console.log(`Wrote activity graph with ${cells.length} days (${total} total).`);
