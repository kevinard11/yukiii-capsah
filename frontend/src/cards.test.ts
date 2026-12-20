import { expect, it } from "vitest";
import { label, isJoker, insertCards } from "./cards";
it("menjaga simbol dan identitas antar dek", () => {
  expect(label(0)).toBe("3♦");
  expect(label(51)).toBe("2♠");
  expect(label(54)).toBe(label(0));
  expect([52, 53, 106, 107, 160, 161].every(isJoker)).toBe(true);
});

it("menyisipkan tanpa menukar kartu di sekitarnya", () => {
  const hand = [2, 7, 4, 5, 13, 9];
  expect(insertCards(hand, [9], 1)).toEqual([2, 9, 7, 4, 5, 13]);
  expect(insertCards(hand, [7], 5)).toEqual([2, 4, 5, 13, 7, 9]);
  expect(insertCards(hand, [9, 4], 1)).toEqual([2, 4, 9, 7, 5, 13]);
  expect(insertCards(hand, [2, 5], 6)).toEqual([7, 4, 13, 9, 2, 5]);
  expect(insertCards(hand, [7, 4], 2)).toEqual(hand);
});
