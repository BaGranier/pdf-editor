import { useSyncExternalStore } from "react";

const readRatio = () => window.devicePixelRatio || 1;
const subscriptions = new Set<() => void>();
let stopObserving: (() => void) | undefined;

function subscribe(listener: () => void) {
  subscriptions.add(listener);
  if (!stopObserving) {
    let ratio = readRatio();
    let media = window.matchMedia(`(resolution: ${ratio}dppx)`);
    const update = () => {
      const next = readRatio();
      if (next === ratio) return;
      ratio = next;
      media.removeEventListener("change", update);
      media = window.matchMedia(`(resolution: ${ratio}dppx)`);
      media.addEventListener("change", update);
      subscriptions.forEach(notify => notify());
    };
    media.addEventListener("change", update);
    window.addEventListener("resize", update);
    // Some hosts update DPR without delivering a resolution or resize event.
    // Use one fallback check for the whole viewer, including thumbnails.
    const timer = window.setInterval(update, 250);
    stopObserving = () => {
      window.clearInterval(timer);
      window.removeEventListener("resize", update);
      media.removeEventListener("change", update);
    };
  }
  return () => {
    subscriptions.delete(listener);
    if (!subscriptions.size) {
      stopObserving?.();
      stopObserving = undefined;
    }
  };
}

const ignore = () => () => {};

export function useDevicePixelRatio(observe = true): number {
  return useSyncExternalStore(observe ? subscribe : ignore, readRatio);
}
