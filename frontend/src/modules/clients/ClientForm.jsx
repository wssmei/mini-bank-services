import { useState } from "react";
import { creerClient } from "../../api/clients.js";
import { Bouton, BoutonChargement } from "../../components/Bouton.jsx";
import Champ from "../../components/Champ.jsx";
import Message from "../../components/Message.jsx";
import {
  LONGUEUR_MAX_ADRESSE,
  LONGUEUR_MAX_EMAIL,
  LONGUEUR_MAX_TELEPHONE,
  LONGUEUR_MAX_TEXTE,
  aujourdHuiAlgerIso,
  validerAdresseOptionnelle,
  validerDateNaissanceOptionnelle,
  validerEmailOptionnel,
  validerTelephoneOptionnel,
  validerTexte,
} from "../../utils/validation.js";

// Formulaire de création. Il ne connaît pas la liste : il transmet le client créé à la page (onCree).
export default function ClientForm({ onCree, onAnnuler }) {
  const [saisie, setSaisie] = useState({
    nom: "",
    prenom: "",
    email: "",
    telephone: "",
    adresse: "",
    date_naissance: "",
  });
  const [erreurs, setErreurs] = useState({});
  const [envoi, setEnvoi] = useState(false);
  const [erreurServeur, setErreurServeur] = useState("");

  function modifierSaisie(champ, valeur) {
    setSaisie((precedente) => ({ ...precedente, [champ]: valeur }));
    setErreurs((precedentes) => (precedentes[champ] ? { ...precedentes, [champ]: "" } : precedentes));
    if (erreurServeur) setErreurServeur("");
  }

  async function envoyer(evenement) {
    evenement.preventDefault();
    const nouvellesErreurs = {
      nom: validerTexte(saisie.nom, "Le nom"),
      prenom: validerTexte(saisie.prenom, "Le prénom"),
      email: validerEmailOptionnel(saisie.email),
      telephone: validerTelephoneOptionnel(saisie.telephone),
      adresse: validerAdresseOptionnelle(saisie.adresse),
      date_naissance: validerDateNaissanceOptionnelle(saisie.date_naissance),
    };
    setErreurs(nouvellesErreurs);
    if (Object.values(nouvellesErreurs).some(Boolean)) return;

    setEnvoi(true);
    setErreurServeur("");
    try {
      const client = await creerClient({
        nom: saisie.nom.trim(),
        prenom: saisie.prenom.trim(),
        email: saisie.email.trim() || null,
        telephone: saisie.telephone.trim() || null,
        adresse: saisie.adresse.trim() || null,
        date_naissance: saisie.date_naissance.trim() || null,
      });
      onCree(client);
    } catch (erreur) {
      setErreurServeur(erreur.message);
    } finally {
      setEnvoi(false);
    }
  }

  return (
    <form onSubmit={envoyer} noValidate className="space-y-4">
      <div className="form-row">
        <Champ
          id="client-nom"
          libelle="Nom"
          maxLength={LONGUEUR_MAX_TEXTE}
          placeholder="Ex. Benali"
          valeur={saisie.nom}
          onChange={(e) => modifierSaisie("nom", e.target.value)}
          erreur={erreurs.nom}
        />
        <Champ
          id="client-prenom"
          libelle="Prénom"
          maxLength={LONGUEUR_MAX_TEXTE}
          placeholder="Ex. Amine"
          valeur={saisie.prenom}
          onChange={(e) => modifierSaisie("prenom", e.target.value)}
          erreur={erreurs.prenom}
        />
      </div>

      <div className="form-row">
        <Champ
          id="client-email"
          libelle="E-mail (facultatif)"
          type="email"
          maxLength={LONGUEUR_MAX_EMAIL}
          placeholder="Ex. amine@exemple.dz"
          valeur={saisie.email}
          onChange={(e) => modifierSaisie("email", e.target.value)}
          erreur={erreurs.email}
        />
        <Champ
          id="client-telephone"
          libelle="Téléphone (facultatif)"
          type="tel"
          maxLength={LONGUEUR_MAX_TELEPHONE}
          placeholder="Ex. 0550 12 34 56"
          valeur={saisie.telephone}
          onChange={(e) => modifierSaisie("telephone", e.target.value)}
          erreur={erreurs.telephone}
        />
      </div>

      <div className="form-row">
        <Champ
          id="client-adresse"
          libelle="Adresse (facultatif)"
          maxLength={LONGUEUR_MAX_ADRESSE}
          placeholder="Ex. 12 Rue Didouche Mourad, Alger"
          valeur={saisie.adresse}
          onChange={(e) => modifierSaisie("adresse", e.target.value)}
          erreur={erreurs.adresse}
        />
        <Champ
          id="client-date-naissance"
          libelle="Date de naissance (facultatif)"
          type="date"
          max={aujourdHuiAlgerIso()}
          valeur={saisie.date_naissance}
          onChange={(e) => modifierSaisie("date_naissance", e.target.value)}
          erreur={erreurs.date_naissance}
        />
      </div>

      <Message type="erreur" texte={erreurServeur} />
      <div className="dialog-actions">
        <Bouton variant="outline" onClick={onAnnuler} disabled={envoi}>
          Annuler
        </Bouton>
        <BoutonChargement type="submit" loading={envoi}>
          {envoi ? "Création…" : "Créer le client"}
        </BoutonChargement>
      </div>
    </form>
  );
}
