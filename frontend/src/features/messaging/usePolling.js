import { useEffect, useRef, useState } from "react";

export const RECONNECT_AFTER_FAILURES = 3;

// Runs `task` now and then every `intervalMs` while `enabled`, without
// overlapping runs. Failures are retried silently; after three in a row
// `reconnecting` turns true (SRS 3.2.6.5) until a run succeeds again.
// Runs are skipped while the browser tab is hidden.
export function usePolling(task, intervalMs, { enabled = true } = {}) {
  const taskRef = useRef(task);
  const [failures, setFailures] = useState(0);

  useEffect(() => {
    taskRef.current = task;
  });

  useEffect(() => {
    if (!enabled) return undefined;
    let cancelled = false;
    let timer;

    const run = async () => {
      if (!document.hidden) {
        try {
          await taskRef.current();
          if (!cancelled) setFailures(0);
        } catch {
          if (!cancelled) setFailures((count) => count + 1);
        }
      }
      if (!cancelled) timer = setTimeout(run, intervalMs);
    };

    run();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [intervalMs, enabled]);

  return { failures, reconnecting: failures >= RECONNECT_AFTER_FAILURES };
}
