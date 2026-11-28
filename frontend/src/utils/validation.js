import { estDateIsoValide, normaliserDateIso } from "./periodes.js";

// Fonctions pures : elles ne lisent ni n'écrivent rien en dehors de leurs arguments.

// Mêmes règles que le backend (TexteNom : 1 à 100 caractères après suppression des espaces).
export const LONGUEUR_MAX_TEXTE = 100;
export const LONGUEUR_MAX_EMAIL = 255;
export const LONGUEUR_MAX_TELEPHONE = 30;
export const LONGUEUR_MAX_ADRESSE = 255;

const MOTIF_EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MOTIF_TELEPHONE = /^[+\d][\d\s().-]{5,29}$/;

export function validerTexte(valeur, libelle) {
  const texte = valeur.trim();
  if (texte === "") return `${libelle} est obligatoire.`;
  if (texte.length > LONGUEUR_MAX_TEXTE) {
    return `${libelle} ne doit pas dépasser ${LONGUEUR_MAX_TEXTE} caractères.`;
  }
  return "";
}

export function aujourdHuiAlgerIso() {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Africa/Algiers",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
}

export function validerEmailOptionnel(valeur) {
  const email = String(valeur ?? "").trim();
  if (email === "") return "";
  if (email.length > LONGUEUR_MAX_EMAIL || !MOTIF_EMAIL.test(email)) {
    return "Adresse e-mail invalide.";
  }
  return "";
}

export function validerTelephoneOptionnel(valeur) {
  const tel = String(valeur ?? "").trim();
  if (tel === "") return "";
  const nbChiffres = (tel.match(/\d/g) ?? []).length;
  if (tel.length > LONGUEUR_MAX_TELEPHONE || !MOTIF_TELEPHONE.test(tel) || nbChiffres < 6) {
    return "Numéro de téléphone invalide (au moins 6 chiffres).";
  }
  return "";
}

export function validerAdresseOptionnelle(valeur) {
  const adresse = String(valeur ?? "").trim();
  if (adresse === "") return "";
  if (adresse.length > LONGUEUR_MAX_ADRESSE) {
    return `L'adresse ne doit pas dépasser ${LONGUEUR_MAX_ADRESSE} caractères.`;
  }
  return "";
}

export function validerDateNaissanceOptionnelle(valeur) {
  const dateIso = normaliserDateIso(valeur);
  if (dateIso === "") return "";
  if (!estDateIsoValide(dateIso)) {
    return "Date de naissance invalide (format attendu : AAAA-MM-JJ).";
  }
  if (dateIso > aujourdHuiAlgerIso()) {
    return "La date de naissance ne peut pas être dans le futur.";
  }
  return "";
}

export function changementsDepuis(original, saisi) {
  const changements = {};
  for (const champ of ["nom", "prenom"]) {
    const nouvelle = saisi[champ].trim();
    if (nouvelle !== original[champ]) {
      changements[champ] = nouvelle;
    }
  }
  for (const champ of ["email", "telephone", "adresse"]) {
    const nouvelle = String(saisi[champ] ?? "").trim();
    const ancienne = String(original[champ] ?? "").trim();
    if (nouvelle !== ancienne) {
      changements[champ] = nouvelle === "" ? null : nouvelle;
    }
  }
  const nouvelleDate = normaliserDateIso(saisi.date_naissance);
  const ancienneDate = normaliserDateIso(original.date_naissance);
  if (nouvelleDate !== ancienneDate) {
    changements.date_naissance = nouvelleDate === "" ? null : nouvelleDate;
  }
  return changements;
}

// Normalise un montant saisi : supprime les espaces et remplace la virgule par un point.
export function normaliserMontant(valeur) {
  return String(valeur ?? "")
    .replace(/[\s\u00A0\u202F]/g, "")
    .replace(",", ".");
}

// Montant d'une opération : nombre strictement positif, deux décimales au maximum,
// au plus 12 chiffres avant la virgule (limite de Numeric(14, 2)).
const MOTIF_MONTANT = /^\d+(\.\d{1,2})?$/;
const CHIFFRES_ENTIERS_MAX = 12;

export function validerMontant(valeur) {
  const montant = normaliserMontant(valeur);
  if (montant === "") return "Le montant est obligatoire.";
  if (!MOTIF_MONTANT.test(montant)) {
    return "Saisissez un montant positif, par exemple 1200.50 (deux décimales au maximum).";
  }
  if (montant.split(".")[0].length > CHIFFRES_ENTIERS_MAX) return "Le montant est trop grand.";
  if (/^0+(\.0+)?$/.test(montant)) return "Le montant doit être supérieur à zéro.";
  return "";
}

// Numéro de compte facultatif : vide = généré par le serveur.
export const MOTIF_NUMERO_COMPTE = /^[A-Za-z0-9-]{4,20}$/;

export function validerNumeroCompte(valeur) {
  const numero = valeur.trim();
  if (numero === "") return "";
  if (!MOTIF_NUMERO_COMPTE.test(numero)) {
    return "Le numéro doit contenir de 4 à 20 caractères : lettres, chiffres ou tirets.";
  }
  return "";
}
