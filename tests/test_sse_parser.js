const assert = require("node:assert/strict");
const test = require("node:test");
const { Parser, appendToken } = require("../app/static/js/sse.js");

test("parses partial SSE frames and appends every token, including Unicode", () => {
  const content = `First chunk. فارسی and a longer answer.${" more text".repeat(80)}`;
  const frames = [
    { type: "token", text: content.slice(0, 17) },
    { type: "token", text: "" },
    { type: "token", text: content.slice(17) },
    { type: "done" },
  ];
  const bytes = new TextEncoder().encode(
    frames.map((frame) => `data: ${JSON.stringify(frame)}\r\n\r\n`).join(""),
  );
  const parser = new Parser();
  const events = [];

  for (let index = 0; index < bytes.length; index += 3) {
    events.push(...parser.push(bytes.slice(index, index + 3)));
  }
  events.push(...parser.push(undefined, true));

  assert.deepEqual(events, frames);
  assert.equal(
    events
      .filter((event) => event.type === "token")
      .reduce((answer, event) => appendToken(answer, event.text), ""),
    content,
  );
  assert.equal(events.at(-1).type, "done");
});

test("flushes a final event without a trailing blank line", () => {
  const parser = new Parser();
  const bytes = new TextEncoder().encode('data: {"type":"token","text":"final"}');

  assert.deepEqual(parser.push(bytes, true), [
    { type: "token", text: "final" },
  ]);
});
