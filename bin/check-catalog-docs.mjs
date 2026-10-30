#!/usr/bin/env node
// Validate catalog prose and requirement declarations using parsed Markdown.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import MarkdownIt from "markdown-it";

const markdown = new MarkdownIt({ html: true });

function read(path) {
  return readFileSync(path, "utf8");
}

function parse(path) {
  return markdown.parse(read(path), {});
}

function opening(tokens) {
  const index = tokens.findIndex((token) => token.type === "paragraph_open");
  return index < 0
    ? ""
    : tokens[index + 1].content
        .split(/\r?\n/)
        .map((line) => line.trim())
        .join(" ");
}

function requiresTools(tokens) {
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index];
    if (token.type === "heading_open" && token.tag === "h2" && ["Requirements", "Prerequisites"].includes(tokens[index + 1].content)) {
      return true;
    }
    if (token.type !== "inline") continue;
    let lineStart = true;
    const children = token.children ?? [];
    for (let child = 0; child < children.length; child++) {
      const current = children[child];
      if (["softbreak", "hardbreak"].includes(current.type)) {
        lineStart = true;
      } else if (current.type === "html_inline") {
        // HTML comments contain no Markdown declarations.
        continue;
      } else {
        if (lineStart && current.type === "strong_open" && children[child + 1]?.type === "text" && children[child + 1].content === "Requires:" && children[child + 2]?.type === "strong_close") {
          return true;
        }
        if (current.type !== "text" || current.content.trim()) lineStart = false;
      }
    }
  }
  return false;
}

function rootCatalog(tokens, plugins, report) {
  const rows = new Map();
  const tools = new Map();
  let section = 0;
  let inTools = false;
  let row;
  let cell;
  const lists = [];
  const items = [];
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index];
    if (token.type === "heading_open" && ["h1", "h2", "h3"].includes(token.tag)) {
      section++;
      inTools = false;
    }
    if (token.type === "inline" && token.level === 1 && tokens[index - 1]?.type === "paragraph_open" && token.content === "**External tools:**") inTools = true;
    if (["bullet_list_open", "ordered_list_open"].includes(token.type)) lists.push(token.type);
    if (token.type === "list_item_open") items.push(lists.at(-1));
    if (token.type === "list_item_close") items.pop();
    if (["bullet_list_close", "ordered_list_close"].includes(token.type)) lists.pop();
    if (inTools && items.at(-1) === "bullet_list_open" && token.type === "inline") {
      const children = token.children ?? [];
      if (children[0]?.type === "em_open" && children[1]?.type === "text" && children[1].content.endsWith(":") && children[2]?.type === "em_close") {
        for (const label of children[1].content.slice(0, -1).split(",")) {
          if (!tools.has(section)) tools.set(section, new Set());
          tools.get(section).add(label.trim().toLowerCase());
        }
      }
    }
    if (token.type === "tr_open") row = [];
    if (token.type === "td_open") cell = {};
    if (cell && token.type === "inline") cell = token;
    if (token.type === "td_close") {
      row.push(cell);
      cell = undefined;
    }
    if (token.type !== "tr_close" || !row?.length) continue;
    const link = row[0].children?.find((child) => child.type === "link_open");
    const entry = plugins.find((plugin) => `${plugin.source}/README.md` === link?.attrGet("href"));
    if (!entry) continue;
    const records = rows.get(entry.name) ?? [];
    const label = row[0].children
      .filter((child) => ["text", "code_inline"].includes(child.type))
      .map((child) => child.content)
      .join("")
      .toLowerCase();
    records.push({ section, label });
    rows.set(entry.name, records);
    if (row.at(-1).content.trim() !== entry.description) {
      report(entry.name, "root README description differs from marketplace");
    }
  }
  return { rows, tools };
}

function main() {
  const { plugins } = JSON.parse(read(".claude-plugin/marketplace.json"));
  let errors = 0;
  function report(name, message) {
    console.log(`::error::Plugin ${name}: ${message}`);
    errors++;
  }
  for (const entry of plugins) {
    const manifest = JSON.parse(read(join(entry.source, ".claude-plugin/plugin.json")));
    if (manifest.description !== entry.description) {
      report(entry.name, "manifest description differs from marketplace");
    }
  }
  const { rows, tools } = rootCatalog(parse("README.md"), plugins, report);
  for (const entry of plugins) {
    const tokens = parse(join(entry.source, "README.md"));
    if (opening(tokens) !== entry.description) {
      report(entry.name, "README opening differs from marketplace");
    }
    const records = rows.get(entry.name) ?? [];
    if (records.length !== 1) {
      report(entry.name, "root README must contain exactly one catalog row");
    }
    if (requiresTools(tokens) && !records.some(({ section, label }) => tools.get(section)?.has(label))) {
      report(entry.name, "root README is missing its external-tools bullet in the catalog category");
    }
  }
  if (errors) process.exitCode = 1;
}

try {
  main();
} catch (error) {
  console.error(`::error::Catalog documentation check failed: ${error.message}`);
  process.exitCode = 1;
}
