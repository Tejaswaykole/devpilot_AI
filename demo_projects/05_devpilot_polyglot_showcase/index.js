/**
 * Polyglot Showcase - JavaScript (Node.js) entry point.
 */

function summarizeLanguages(languages) {
  return languages.map((lang, idx) => `${idx + 1}. ${lang}`).join("\n");
}

const supported = ["Python", "JavaScript", "TypeScript", "HTML", "CSS"];
process.stdout.write(`DevPilot AI Supported Runtimes:\n${summarizeLanguages(supported)}\n`);
