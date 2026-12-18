import { describe, expect, it } from "vitest";
import { parksOfCity } from "./parks";

const parks = [
  { id: 1, city: "Kamp-Lintfort" },
  { id: 2, city: "Kamp-Lintfort" },
  { id: 3, city: "Moers" },
  { id: 4, city: "Hünxe" },
];
const ids = (city: string) => parksOfCity(parks, city).map((park) => park.id);

describe("parksOfCity", () => {
  it("returns only the parks of the city", () => {
    expect(ids("Moers")).toEqual([3]);
    expect(ids("Kamp-Lintfort")).toEqual([1, 2]);
    expect(ids("Krefeld")).toEqual([]);
  });
  it("accepts the ways people write a city, also with a district", () => {
    expect(ids(" kamp lintfort ")).toEqual([1, 2]);
    expect(ids("MOERS-Kapellen")).toEqual([3]);
    expect(ids("Moers (Utfort)")).toEqual([3]);
    expect(ids("Huenxe")).toEqual([4]);
  });
  it("never matches a part of a word or an empty field", () => {
    for (const city of ["", "  ", "-", "Moe", "Moersbach"]) expect(ids(city)).toEqual([]);
  });
});
