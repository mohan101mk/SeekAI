import { test } from "node:test";
import assert from "node:assert/strict";
import { streamQuery } from "../src/api.js";

function response(parts) {
  const encoder = new TextEncoder();
  return new Response(new ReadableStream({
    start(controller) {
      for (const part of parts) controller.enqueue(encoder.encode(part));
      controller.close();
    },
  }));
}

test("stream reports completion only after valid meta, token and done events", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => response(['{"type":"meta"}\n{"type":"to', 'ken","text":"Hello"}\n', '{"type":"done"}']);
  try {
    const events = [];
    await streamQuery("id", "question", [], { onMeta: () => events.push("meta"), onToken: (token) => events.push(token), onDone: () => events.push("done") });
    assert.deepEqual(events, ["meta", "Hello", "done"]);
  } finally {
    globalThis.fetch = original;
  }
});

test("premature EOF raises an error and never marks a turn completed", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => response(['{"type":"meta"}\n{"type":"token","text":"partial"}\n']);
  try {
    await assert.rejects(streamQuery("id", "question", [], { onDone: () => assert.fail("should not complete") }), /ended before completion/);
  } finally {
    globalThis.fetch = original;
  }
});
