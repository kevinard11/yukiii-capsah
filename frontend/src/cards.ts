export const ranks = "3 4 5 6 7 8 9 10 J Q K A 2".split(" ");
export const suits = ["♦", "♣", "♥", "♠"];
export const isJoker = (c: number) => c % 54 >= 52;
export const rank = (f: number) => ranks[Math.floor((f % 54) / 4)] || "JK";
export const suit = (f: number) => (isJoker(f) ? "★" : suits[(f % 54) % 4]);
export const label = (f: number) => rank(f) + suit(f);
export type Move = [number, number];

// Celah dihitung sebelum kartu dipindahkan. Urutan di tangan tetap berlaku
// meskipun pemain memilih kartu dari kanan ke kiri.
export function insertCards(hand: number[], picked: number[], gap: number) {
  const group = new Set(picked);
  const keep = (card: number) => !group.has(card);
  return [
    ...hand.slice(0, gap).filter(keep),
    ...hand.filter((c) => group.has(c)),
    ...hand.slice(gap).filter(keep),
  ];
}
