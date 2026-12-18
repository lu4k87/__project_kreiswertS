// Which industrial parks a site can be in: only those of its own city (user, 2026-12-18). Pure → used by the
// registration form in the browser.

/** "Kamp Lintfort", "MOERS-Kapellen", "Huenxe" → comparable words. */
const normalise = (city: string) =>
  city
    .toLowerCase()
    .replace(/ä/g, "ae")
    .replace(/ö/g, "oe")
    .replace(/ü/g, "ue")
    .replace(/ß/g, "ss")
    .replace(/[^a-z]+/g, " ")
    .trim();

/** Parks of the city as typed; a district behind the name ("Duisburg-Rheinhausen") counts as the city. */
export function parksOfCity<Park extends { city: string }>(parks: Park[], city: string): Park[] {
  const typed = `${normalise(city)} `;
  return parks.filter((park) => typed.startsWith(`${normalise(park.city)} `));
}
