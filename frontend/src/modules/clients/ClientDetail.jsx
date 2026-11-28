import { useEffect, useState } from "react";
import { modifierClient, obtenirClient } from "../../api/clients.js";
import { telechargerFicheClientPdf } from "../../api/rapports.js";
import { AvatarClient, BadgeTypeCompte } from "../../components/Badges.jsx";
import { Bouton, BoutonChargement } from "../../components/Bouton.jsx";
import Champ from "../../components/Champ.jsx";
import { IconeModifier, IconeTelecharger } from "../../components/Icons.jsx";
import Message from "../../components/Message.jsx";
import { formaterMontant } from "../../utils/montants.js";
import {
  LONGUEUR_MAX_ADRESSE,
  LONGUEUR_MAX_EMAIL,
  LONGUEUR_MAX_TELEPHONE,
  LONGUEUR_MAX_TEXTE,
  aujourdHuiAlgerIso,
  changementsDepuis,
  validerAdresseOptionnelle,
  validerDateNaissanceOptionnelle,
  validerEmailOptionnel,
  validerTelephoneOptionnel,
  validerTexte,
} from "../../utils/validation.js";

function formaterDateNaissance(dateIso) {
  if (!dateIso) return "";
  const [annee, mois, jour] = String(dateIso).split("-");
  return annee && mois && jour ? `${jour}/${mois}/${annee}` : dateIso;
}

function saisieDepuisClient(client) {
  return {
    nom: client.nom ?? "",
    prenom: client.prenom ?? "",
    email: client.email ?? "",
    telephone: client.telephone ?? "",
    adresse: client.adresse ?? "",
    date_naissance: client.date_naissance ?? "",
  };
}

// Fiche d'un client : identité, coordonnées facultatives, comptes rattachés, modification et export PDF.
export default function ClientDetail({ clientId, editionInitiale = false, onModifie }) {
  const [client, setClient] = useState(null);
  const [chargement, setChargement] = useState(true);
  const [erreurChargement, setErreurChargement] = useState("");

  const [enEdition, setEnEdition] = useState(false);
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
  const [exportPdf, setExportPdf] = useState(false);
  const [message, setMessage] = useState({ type: "", texte: "" });

  useEffect(() => {
    let actif = true;
    obtenirClient(clientId)
      .then((donnees) => {
        if (actif) {
          setClient(donnees);
          if (editionInitiale) {
            setSaisie(saisieDepuisClient(donnees));
            setEnEdition(true);
          }
        }
      })
      .catch((erreur) => {
        if (actif) setErreurChargement(erreur.message);
      })
      .finally(() => {
        if (actif) setChargement(false);
      });
    return () => {
      actif = false;
    };
  }, [clientId, editionInitiale]);

  function commencerEdition() {
    setSaisie(saisieDepuisClient(client));
    setErreurs({});
    setMessage({ type: "", texte: "" });
    setEnEdition(true);
  }

  function annulerEdition() {
    setErreurs({});
    setEnEdition(false);
  }

  function modifierSaisie(champ, valeur) {
    setSaisie((precedente) => ({ ...precedente, [champ]: valeur }));
    setErreurs((precedentes) => (precedentes[champ] ? { ...precedentes, [champ]: "" } : precedentes));
    if (message.texte) setMessage({ type: "", texte: "" });
  }

  async function enregistrer(evenement) {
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

    const changements = changementsDepuis(client, saisie);
    if (Object.keys(changements).length === 0) {
      setMessage({ type: "info", texte: "Aucune modification à enregistrer." });
      return;
    }

    setEnvoi(true);
    try {
      const modifie = await modifierClient(client.id, changements);
      setClient((precedent) => ({ ...precedent, ...modifie }));
      setEnEdition(false);
      setMessage({ type: "succes", texte: "Client modifié." });
      onModifie(modifie);
    } catch (erreur) {
      setMessage({ type: "erreur", texte: erreur.message });
    } finally {
      setEnvoi(false);
    }
  }

  async function telechargerPdf() {
    setExportPdf(true);
    setMessage({ type: "", texte: "" });
    try {
      await telechargerFicheClientPdf(client.id);
    } catch (erreur) {
      setMessage({ type: "erreur", texte: erreur.message });
    } finally {
      setExportPdf(false);
    }
  }

  if (chargement) return <p className="muted">Chargement de la fiche…</p>;
  if (erreurChargement) return <Message type="erreur" texte={erreurChargement} />;

  return (
    <div className="space-y-4">
      <div className="detail-profile">
        <AvatarClient client={client} />
        <div className="min-w-0 flex-1">
          <h3 className="text-base font-semibold">
            {client.nom} {client.prenom}
          </h3>
          <span className="mono muted">Client n° {client.id}</span>
        </div>
        {!enEdition && (
          <div className="flex flex-wrap gap-2">
            <BoutonChargement
              variant="outline"
              size="sm"
              loading={exportPdf}
              onClick={telechargerPdf}
            >
              {!exportPdf && <IconeTelecharger size={14} />}
              {exportPdf ? "PDF…" : "Fiche PDF"}
            </BoutonChargement>
            <Bouton variant="outline" size="sm" onClick={commencerEdition}>
              <IconeModifier size={14} />
              Modifier
            </Bouton>
          </div>
        )}
      </div>

      <Message type={message.type} texte={message.texte} />

      {enEdition ? (
        <form onSubmit={enregistrer} noValidate className="space-y-4">
          <div className="form-row">
            <Champ
              id="edition-nom"
              libelle="Nom"
              maxLength={LONGUEUR_MAX_TEXTE}
              valeur={saisie.nom}
              onChange={(e) => modifierSaisie("nom", e.target.value)}
              erreur={erreurs.nom}
            />
            <Champ
              id="edition-prenom"
              libelle="Prénom"
              maxLength={LONGUEUR_MAX_TEXTE}
              valeur={saisie.prenom}
              onChange={(e) => modifierSaisie("prenom", e.target.value)}
              erreur={erreurs.prenom}
            />
          </div>
          <div className="form-row">
            <Champ
              id="edition-email"
              libelle="E-mail (facultatif)"
              type="email"
              maxLength={LONGUEUR_MAX_EMAIL}
              placeholder="Ex. amine@exemple.dz"
              valeur={saisie.email}
              onChange={(e) => modifierSaisie("email", e.target.value)}
              erreur={erreurs.email}
            />
            <Champ
              id="edition-telephone"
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
              id="edition-adresse"
              libelle="Adresse (facultatif)"
              maxLength={LONGUEUR_MAX_ADRESSE}
              placeholder="Ex. 12 Rue Didouche Mourad, Alger"
              valeur={saisie.adresse}
              onChange={(e) => modifierSaisie("adresse", e.target.value)}
              erreur={erreurs.adresse}
            />
            <Champ
              id="edition-date-naissance"
              libelle="Date de naissance (facultatif)"
              type="date"
              max={aujourdHuiAlgerIso()}
              valeur={saisie.date_naissance}
              onChange={(e) => modifierSaisie("date_naissance", e.target.value)}
              erreur={erreurs.date_naissance}
            />
          </div>
          <div className="dialog-actions">
            <Bouton variant="outline" onClick={annulerEdition} disabled={envoi}>
              Annuler
            </Bouton>
            <BoutonChargement type="submit" loading={envoi}>
              {envoi ? "Enregistrement…" : "Enregistrer"}
            </BoutonChargement>
          </div>
        </form>
      ) : (
        <dl className="detail-grid">
          <div>
            <dt>Nom</dt>
            <dd>{client.nom}</dd>
          </div>
          <div>
            <dt>Prénom</dt>
            <dd>{client.prenom}</dd>
          </div>
          {client.date_naissance && (
            <div>
              <dt>Date de naissance</dt>
              <dd>{formaterDateNaissance(client.date_naissance)}</dd>
            </div>
          )}
          {client.email && (
            <div>
              <dt>E-mail</dt>
              <dd>{client.email}</dd>
            </div>
          )}
          {client.telephone && (
            <div>
              <dt>Téléphone</dt>
              <dd>{client.telephone}</dd>
            </div>
          )}
          {client.adresse && (
            <div>
              <dt>Adresse</dt>
              <dd>{client.adresse}</dd>
            </div>
          )}
        </dl>
      )}

      <div>
        <h4 className="mb-2 text-sm font-semibold">Comptes associés</h4>
        {client.comptes.length === 0 ? (
          <p className="field-hint">Aucun compte rattaché à ce client.</p>
        ) : (
          <div className="detail-accounts">
            {client.comptes.map((compte) => (
              <div className="detail-account" key={compte.id}>
                <div>
                  <strong className="mono">{compte.numero}</strong>
                  <div>
                    <BadgeTypeCompte type={compte.type_compte} />
                  </div>
                </div>
                <strong className="amount">{formaterMontant(compte.solde)} DA</strong>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
