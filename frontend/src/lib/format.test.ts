import { expect, test } from "vitest";

import { formatDate, formatDateTime, formatTime, formatWeekday } from "./format";

test("formats Kyiv dates and times independently of the machine zone", () => {
  expect(formatDate("2026-11-14")).toBe("14.11.2026");
  expect(formatDateTime("2026-11-14T22:30:00Z")).toBe("15.11.2026, 00:30");
  expect(formatTime("2026-07-01T21:15:00Z")).toBe("00:15");
  expect(formatWeekday("2026-11-16", "short")).toBe("Пн");
  expect(formatWeekday("2026-11-16", "long")).toBe("Понеділок");
});
