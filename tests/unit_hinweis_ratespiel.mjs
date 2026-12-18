// Unit-Tests für die Antwortprüfung im Hinweis-Ratespiel.
// Lädt den Block <script id="pruefung"> direkt aus hinweis-ratespiel.html,
// getestet wird also genau der Code, der im Spiel läuft.
//
//   node tests/unit_hinweis_ratespiel.mjs
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const html = fs.readFileSync(path.join(ROOT, "hinweis-ratespiel.html"), "utf8");
const code = html.match(/<script id="pruefung">([\s\S]*?)<\/script>/)[1];
const ctx = {}; vm.createContext(ctx); vm.runInContext(code, ctx);
const { check, norm, lev } = ctx.HRCheck;

const cat = JSON.parse(fs.readFileSync(path.join(ROOT, "raetsel-katalog.json"), "utf8"));
const byId = Object.fromEntries(cat.raetsel.map(r => [r.id, r]));
const answers = id => { const r = byId[id]; if (!r) throw new Error("Rätsel fehlt im Katalog: " + id); return [r.loesung, ...(r.alternativen || [])]; };

let pass = 0, fail = 0;
function expect(label, got, want){
  if (got === want){ pass++; }
  else { fail++; console.log(`✗ ${label}: erwartet ${JSON.stringify(want)}, bekommen ${JSON.stringify(got)}`); }
}
const t = (id, input, want) => expect(`${id} „${input}“`, check(input, answers(id)), want);

// --- Beispiele aus dem Briefing ---
t("personen-002", "angela merkel", "richtig");
t("personen-002", "Merkel", "richtig");
t("personen-002", "Angla Merkel", "richtig");
t("orte-001", "Eifelturm", "richtig");
t("orte-003", "Elbphilharmonnie", "richtig");
t("musik-013", "Beatles", "richtig");          // „The“ wird entfernt
t("musik-026", "AC DC", "richtig");
expect("Rom → Rom", check("Rom", ["Rom"]), "richtig");
expect("Ron → Rom (bis 4 Zeichen kein Fehler, kein „Fast!“)", check("Ron", ["Rom"]), "falsch");

// --- Normalisierung ---
expect("norm Umlaute", norm("Die Ärzte"), "aerzte");
expect("norm ß", norm("Straße"), "strasse");
expect("norm Akzente", norm("Beyoncé"), "beyonce");
expect("norm ñ", norm("España"), "espana");
expect("norm Satzzeichen", norm("E.T."), "et");
expect("norm Bindestrich/Apostroph", norm("Rock'n'Roll-Band"), "rocknrollband");
expect("norm Leerzeichen", norm("  Red   Hot  "), "red hot");
expect("norm Artikel the", norm("The Beatles"), "beatles");
expect("norm Artikel eine", norm("eine Gitarre"), "gitarre");
expect("norm Artikel la", norm("La Ola"), "ola");
expect("norm nur Artikel bleibt", norm("Die"), "die");
expect("lev", lev("kitten","sitting"), 3);

// --- Katalog: Umlaute, Akzente, Artikel, Satzzeichen ---
t("musik-006", "Die Ärzte", "richtig");
t("musik-006", "aerzte", "richtig");
t("musik-006", "Arzte", "richtig");             // 1 Fehler bei 6 Zeichen
t("musik-005", "Beyonce", "richtig");
t("musik-005", "BEYONCÉ", "richtig");
t("musik-001", "red hot chilli peppers", "richtig");
t("musik-001", "RHCP", "richtig");
t("musik-001", "Red Hot Chily Pepers", "richtig");  // 2 Fehler bei langer Lösung
t("musik-026", "AC/DC", "richtig");
t("musik-026", "acdc", "richtig");
t("film-028", "E.T.", "richtig");
t("film-028", "ET", "richtig");
t("musik-013", "the beatles", "richtig");
t("musik-013", "Die Beatles", "richtig");
t("marken-002", "Lego", "richtig");
t("marken-004", "ikea", "richtig");
t("kultur-005", "Romeo und Julia", "richtig");
t("kultur-005", "romeo & julia", "richtig");
t("orte-001", "Eiffel-Turm", "richtig");        // Bindestrich weg
t("orte-001", "Eiffel Turm", "richtig");        // Leerzeichen zählt nicht
t("orte-001", "Tour Eiffel", "richtig");
t("orte-003", "Elphi", "richtig");
t("orte-003", "Elbphilarmonie", "richtig");

// --- Kurze Lösungen: kein Tippfehler erlaubt ---
t("musik-002", "ABBA", "richtig");
t("musik-002", "Aba", "falsch");
t("essen-004", "Bier", "richtig");
t("essen-004", "Bir", "falsch");
t("marken-007", "Nike", "richtig");
t("marken-007", "Nik", "falsch");

// --- Knapp daneben: genau 1 Fehler mehr als erlaubt ---
t("musik-004", "Queen", "richtig");             // 5 Zeichen → 1 Fehler erlaubt
t("musik-004", "Qeen", "richtig");
t("musik-004", "Qen", "knapp");                 // 2 Fehler
t("musik-004", "Qn", "falsch");                 // 3 Fehler
t("orte-001", "Eifeltrum", "knapp");            // 3 Fehler bei 10 Zeichen
t("personen-002", "Angla Merkl", "richtig");    // 2 Fehler bei 13 Zeichen
t("personen-002", "Angla Merkl x", "knapp");    // 3 Fehler bei 13 Zeichen
t("personen-002", "Merkl", "richtig");          // Alternative „Merkel“, 1 Fehler

// --- Falsch ---
t("personen-002", "Helmut Kohl", "falsch");
t("musik-013", "Rolling Stones", "falsch");
t("orte-001", "Brandenburger Tor", "falsch");
t("musik-002", "Abba Gold Greatest Hits", "falsch");

// --- Leere Eingabe zählt nicht ---
t("personen-002", "   ", "leer");
t("personen-002", "...", "leer");

// --- Jede Lösung und jede Alternative im Katalog wird erkannt, auch kleingeschrieben ---
let allOk = true;
for (const r of cat.raetsel){
  for (const a of [r.loesung, ...(r.alternativen || [])]){
    if (check(a, answers(r.id)) !== "richtig" || check(a.toLowerCase(), answers(r.id)) !== "richtig"){ allOk = false; console.log("✗ Katalog-Antwort nicht erkannt:", r.id, a); }
  }
}
expect("alle Katalog-Antworten werden erkannt", allOk, true);

// --- Neue Rätsel (Runde 1): typische Eingaben ---
t("musik-031", "Grönemeier", "richtig");
t("film-035", "Kevin allein zu Hause", "richtig");
t("film-034", "Aschenbroedel", "richtig");
t("orte-028", "Pisa Turm", "falsch");
t("gegenstaende-019", "Kuli", "richtig");
t("personen-027", "Lorio", "richtig");

// --- Katalog-Hygiene: Pflichtfelder, eindeutige IDs und Lösungen, Lösung steht nicht im Hinweis ---
const ids = new Set(), sols = new Set();
let hyg = true;
for (const r of cat.raetsel){
  const why = [];
  if (ids.has(r.id)) why.push("ID doppelt"); ids.add(r.id);
  if (sols.has(norm(r.loesung))) why.push("Lösung doppelt"); sols.add(norm(r.loesung));
  if (!cat.kategorien.includes(r.kategorie)) why.push("Kategorie unbekannt");
  if (!Array.isArray(r.hinweise) || r.hinweise.length !== 7) why.push("nicht 7 Hinweise");
  else r.hinweise.forEach((x, k) => {
    if (x.nr !== k + 1) why.push(`Hinweis ${k+1}: nr`);
    if (!["fakt","zitat","bild","emoji"].includes(x.typ)) why.push(`Hinweis ${k+1}: typ`);
    const n = norm(r.loesung);
    if (n.length >= 4 && (norm(x.text).includes(n) || norm(x.stichwort).includes(n))) why.push(`Hinweis ${k+1} verrät die Lösung`);
  });
  if (why.length){ hyg = false; console.log("✗ Katalog:", r.id, why.join(", ")); }
}
expect(`Katalog sauber (${cat.raetsel.length} Rätsel)`, hyg, true);
expect("Katalog hat 250 Rätsel", cat.raetsel.length, 250);

console.log(`${pass} bestanden, ${fail} fehlgeschlagen`);
process.exit(fail ? 1 : 0);
