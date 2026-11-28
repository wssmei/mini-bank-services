import { normaliserDateIso } from "../utils/periodes.js";
import { declencherTelechargement, requete, requeteBlob } from "./client.js";

function parametresPeriode(dateDebut, dateFin) {
  const params = new URLSearchParams();
  const debut = normaliserDateIso(dateDebut);
  const fin = normaliserDateIso(dateFin);
  if (debut) params.set("date_debut", debut);
  if (fin) params.set("date_fin", fin);
  return params.toString();
}

export function obtenirFicheClientRapport(clientId) {
  return requete(`/clients/${encodeURIComponent(clientId)}/rapport`);
}

export async function telechargerFicheClientPdf(clientId) {
  const { blob, nomFichier } = await requeteBlob(
    `/clients/${encodeURIComponent(clientId)}/rapport/pdf`,
    `BankServices_Fiche_Client_${clientId}.pdf`,
  );
  declencherTelechargement(blob, nomFichier);
}

export function obtenirReleveCompte(compteId, { dateDebut, dateFin }) {
  const query = parametresPeriode(dateDebut, dateFin);
  return requete(`/comptes/${encodeURIComponent(compteId)}/releve?${query}`);
}

export async function telechargerReleveComptePdf(compteId, { dateDebut, dateFin }) {
  const debut = normaliserDateIso(dateDebut);
  const fin = normaliserDateIso(dateFin);
  const query = parametresPeriode(debut, fin);
  const { blob, nomFichier } = await requeteBlob(
    `/comptes/${encodeURIComponent(compteId)}/releve/pdf?${query}`,
    `BankServices_Releve_${compteId}_${debut}_${fin}.pdf`,
  );
  declencherTelechargement(blob, nomFichier);
}
