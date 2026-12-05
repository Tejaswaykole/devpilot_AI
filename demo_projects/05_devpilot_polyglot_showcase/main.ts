/**
 * Polyglot Showcase - TypeScript entry point.
 */

interface RuntimeSummary {
  name: string;
  extension: string;
  ready: boolean;
}

const runtimes: RuntimeSummary[] = [
  { name: "Python", extension: ".py", ready: true },
  { name: "JavaScript", extension: ".js", ready: true },
  { name: "TypeScript", extension: ".ts", ready: true },
  { name: "HTML", extension: ".html", ready: true },
  { name: "CSS", extension: ".css", ready: true },
];

for (const rt of runtimes) {
  process.stdout.write(`[${rt.ready ? "OK" : "WAIT"}] ${rt.name} (${rt.extension})\n`);
}
