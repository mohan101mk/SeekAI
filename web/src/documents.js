// Reconcile the display cache with the authoritative list from the server.
export function reconcileDocuments(cached, remote) {
  const ready = cached.filter((doc) => doc.status === "ready");
  const matched = new Set();
  const documents = remote.map((doc) => {
    let previous = ready.find((item) => item.document_id === doc.document_id && !matched.has(item.id));
    if (!previous) {
      const legacy = ready.filter((item) => !item.document_id && !matched.has(item.id)
        && item.file_name === doc.file_name
        && (item.uploaded_at == null || item.uploaded_at === doc.uploaded_at));
      const peers = remote.filter((item) => item.file_name === doc.file_name
        && (legacy[0]?.uploaded_at == null || legacy[0].uploaded_at === item.uploaded_at));
      if (legacy.length === 1 && peers.length === 1) previous = legacy[0];
    }
    if (previous) matched.add(previous.id);
    return {
      ...previous,
      ...doc,
      id: previous?.id || doc.document_id,
      status: "ready",
      size: doc.size_bytes ?? previous?.size,
    };
  });
  return {
    docs: [...documents, ...cached.filter((doc) => doc.status !== "ready")],
    removed: ready.some((doc) => !matched.has(doc.id)),
  };
}
