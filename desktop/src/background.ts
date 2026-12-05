let inputDeadline = 0;
let idle: IdleDeadline | null = null;

export function noteForegroundInput() {
  inputDeadline = performance.now() + 350;
  idle = null;
}

export async function backgroundTurn(): Promise<void> {
  while (true) {
    const remaining = inputDeadline - performance.now();
    if (remaining > 0) {
      await new Promise<void>((resolve) =>
        window.setTimeout(resolve, remaining),
      );
      continue;
    }
    if (idle !== null && idle.timeRemaining() > 0) return;
    idle = await new Promise<IdleDeadline | null>((resolve) => {
      if (typeof window.requestIdleCallback === "function")
        window.requestIdleCallback(resolve, { timeout: 250 });
      else window.setTimeout(() => resolve(null), 16);
    });
    if (performance.now() >= inputDeadline) return;
  }
}
