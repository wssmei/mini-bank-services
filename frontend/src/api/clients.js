import { requete } from "./client.js";

// Liste des clients. Le paramètre q filtre sur le nom ou le prénom (recherche côté serveur).
export function listerClients(q = "") {
  const recherche = q.trim();
  const parametres = recherche ? `?q=${encodeURIComponent(recherche)}` : "";
  return requete(`/clients${parametres}`);
}

// Création. Les coordonnées personnelles (email, téléphone, adresse, date_naissance) sont facultatives.
export function creerClient({
  nom,
  prenom,
  email = null,
  telephone = null,
  adresse = null,
  date_naissance = null,
}) {
  const corps = { nom, prenom };
  if (email) corps.email = email;
  if (telephone) corps.telephone = telephone;
  if (adresse) corps.adresse = adresse;
  if (date_naissance) corps.date_naissance = date_naissance;
  return requete("/clients", { methode: "POST", corps });
}

// Fiche d'un client : identité et liste de ses comptes.
export function obtenirClient(id) {
  return requete(`/clients/${encodeURIComponent(id)}`);
}

// Modification partielle (PATCH) : seuls les champs présents dans changements sont modifiés.
export function modifierClient(id, changements) {
  return requete(`/clients/${encodeURIComponent(id)}`, { methode: "PATCH", corps: changements });
}
