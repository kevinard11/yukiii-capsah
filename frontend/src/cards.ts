export const ranks = "3 4 5 6 7 8 9 10 J Q K A 2".split(" ");
export const suits = ["♦", "♣", "♥", "♠"];
export const isJoker = (c: number) => c % 54 >= 52;
export const rank = (f: number) => ranks[Math.floor((f % 54) / 4)] || "JK";
export const suit = (f: number) => (isJoker(f) ? "★" : suits[(f % 54) % 4]);
export const label = (f: number) => rank(f) + suit(f);
export type Move = [number, number];
