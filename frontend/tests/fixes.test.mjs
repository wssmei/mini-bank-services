import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { calculerSoldeAttendu } from "../src/utils/comptes.js";
import {
  aujourdHuiAlgerIso,
  bornesCetteAnnee,
  bornesSixDerniersMois,
  validerPeriode,
} from "../src/utils/periodes.js";

function lireSource(relPath) {
  return readFileSync(new URL(`../src/${relPath}`, import.meta.url), "utf8");
}

// --- FIX-01 : Confirmation dépôt/retrait & calcul solde attendu ---

test("FIX-01: calculerSoldeAttendu calcule exactement en centimes sans flottant", () => {
  assert.equal(
    calculerSoldeAttendu({ soldeActuel: "0.10", typeOperation: "DEPOT", montant: "0.20" }),
    "0.30",
  );
  assert.equal(
    calculerSoldeAttendu({ soldeActuel: "1000.00", typeOperation: "RETRAIT", montant: "2500.50" }),
    "-1500.50",
  );
  assert.equal(
    calculerSoldeAttendu({ soldeActuel: "12000.00", typeOperation: "depot", montant: "1500.25" }),
    "13500.25",
  );
});

test("FIX-01: FormulaireDepotRetrait demande une confirmation explicite et protège contre double envoi", () => {
  const src = lireSource("modules/operations/FormulaireDepotRetrait.jsx");
  assert.match(src, /<Modal/);
  assert.match(src, /onSubmit=\{preparerConfirmation\}/);
  assert.match(src, /if \(envoi\) return;/);
  assert.match(src, /Annuler/);
  assert.match(src, /Confirmer le dépôt/);
  assert.match(src, /Confirmer le retrait/);
  assert.match(src, /Solde actuel/);
  assert.match(src, /Solde attendu après opération/);
  assert.match(src, /disabled=\{envoi\}/);
});

// --- FIX-02 : Statistiques globales sans doublons d'état actuel ---

test("FIX-02: StatistiquesGlobales supprime les indicateurs d'état actuel dupliqués et DashboardPage les conserve", () => {
  const statsSrc = lireSource("modules/consultation/StatistiquesGlobales.jsx");
  assert.doesNotMatch(statsSrc, /AccountDistribution/);
  assert.doesNotMatch(statsSrc, /Solde total actuel/);
  assert.doesNotMatch(statsSrc, /nombre_comptes/);
  assert.doesNotMatch(statsSrc, /solde_total_actuel/);
  assert.match(statsSrc, /Dépôts/);
  assert.match(statsSrc, /Retraits/);
  assert.match(statsSrc, /Virements/);

  const dashSrc = lireSource("modules/dashboard/DashboardPage.jsx");
  assert.match(dashSrc, /Total des clients/);
  assert.match(dashSrc, /Comptes bancaires/);
  assert.match(dashSrc, /Solde global/);
  assert.match(dashSrc, /Opérations enregistrées/);
  assert.match(dashSrc, /Répartition des comptes/);
});

// --- FIX-03 : Préréglages de période du relevé de compte ---

test("FIX-03: bornesSixDerniersMois calcule une période glissante exacte avec gestion des fins de mois", () => {
  assert.deepEqual(bornesSixDerniersMois("2026-11-28"), {
    debut: "2026-05-28",
    fin: "2026-11-28",
  });
  assert.deepEqual(bornesSixDerniersMois("2026-03-15"), {
    debut: "2025-09-15",
    fin: "2026-03-15",
  });
  assert.deepEqual(bornesSixDerniersMois("2026-08-31"), {
    debut: "2026-02-28",
    fin: "2026-08-31",
  });
  assert.deepEqual(bornesSixDerniersMois("2024-08-31"), {
    debut: "2024-02-29",
    fin: "2024-08-31",
  });
});

test("FIX-03: bornesCetteAnnee démarre au 1er janvier jusqu'à la date locale", () => {
  assert.deepEqual(bornesCetteAnnee("2026-11-28"), {
    debut: "2026-01-01",
    fin: "2026-11-28",
  });
  assert.equal(validerPeriode("2026-01-01", "2026-11-28"), "");
  assert.match(aujourdHuiAlgerIso(), /^\d{4}-\d{2}-\d{2}$/);
});

test("FIX-03: ReleveCompte affiche uniquement 6 derniers mois, Cette année et les dates manuelles", () => {
  const releveSrc = lireSource("modules/consultation/ReleveCompte.jsx");
  assert.match(releveSrc, /6 derniers mois/);
  assert.match(releveSrc, /Cette année/);
  assert.doesNotMatch(releveSrc, /Ce mois-ci/);
  assert.doesNotMatch(releveSrc, /Mois dernier/);
  assert.match(releveSrc, /id="releve-debut"/);
  assert.match(releveSrc, /id="releve-fin"/);
});
