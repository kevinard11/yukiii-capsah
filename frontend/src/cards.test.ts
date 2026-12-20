import { expect, it } from "vitest";
import { label, isJoker } from "./cards";
it("menjaga simbol dan identitas antar dek", () => {
  expect(label(0)).toBe("3♦");
  expect(label(51)).toBe("2♠");
  expect(label(54)).toBe(label(0));
  expect([52, 53, 106, 107, 160, 161].every(isJoker)).toBe(true);
});
