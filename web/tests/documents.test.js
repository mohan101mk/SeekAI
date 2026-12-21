import { test } from "node:test";
import assert from "node:assert/strict";
import { reconcileDocuments } from "../src/documents.js";

const doc = (id, fields = {}) => ({ document_id: id, file_name: "same.txt", uploaded_at: 1, chunks: 2, ...fields });

test("restore server documents even if browser has no cached entries", () => {
  const result = reconcileDocuments([], [doc("a"), doc("b")]);
  assert.deepEqual(result.docs.map((d) => d.id), ["a", "b"]);
  assert.equal(result.removed, false);
});

test("reconcile duplicate names by upload identity rather than filename", () => {
  const ready = [
    { ...doc("a"), id: "local-a", status: "ready" },
    { ...doc("b"), id: "local-b", status: "ready", total_s: 1 },
    { id: "error", status: "error", file_name: "invalid" },
  ];
  const { docs, removed } = reconcileDocuments(ready, [doc("b", { chunks: 3 })]);
  assert.equal(removed, true);
  assert.deepEqual(docs.map((d) => d.id), ["local-b", "error"]);
  assert.equal(docs[0].chunks, 3);
  assert.equal(docs[0].total_s, 1);
});

test("restore unique legacy cached upload without matching ambiguous duplicate names", () => {
  const cached = [{ id: "old", file_name: "same.txt", uploaded_at: 1, status: "ready", total_s: 1 }];
  assert.equal(reconcileDocuments(cached, [doc("a")]).docs[0].id, "old");
  const result = reconcileDocuments(cached, [doc("a"), doc("b")]);
  assert.equal(result.removed, true);
  assert.deepEqual(result.docs.map((d) => d.id), ["a", "b"]);
});
