"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/** Shows a short "Saved" confirmation after a manual edit. */
export function useSavedFlash(durationMs = 1800) {
  const [justSaved, setJustSaved] = useState(false);
  const timer = useRef<number | undefined>(undefined);

  const flash = useCallback(() => {
    setJustSaved(true);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setJustSaved(false), durationMs);
  }, [durationMs]);

  useEffect(() => () => window.clearTimeout(timer.current), []);
  return { justSaved, flash };
}
