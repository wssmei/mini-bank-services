import { useState } from "react";
import { deposer, retirer } from "../../api/operations.js";
import { BadgeOperation, BadgeTypeCompte } from "../../components/Badges.jsx";
import { Bouton, BoutonChargement } from "../../components/Bouton.jsx";
import Champ from "../../components/Champ.jsx";
import ChampSelectRecherche from "../../components/ChampSelectRecherche.jsx";
import { IconeDepot, IconeRetrait } from "../../components/Icons.jsx";
import Message from "../../components/Message.jsx";
import { Modal } from "../../components/UiPrimitives.jsx";
import { calculerSoldeAttendu } from "../../utils/comptes.js";
import { libelleTypeOperation } from "../../utils/libelles.js";
import { formaterMontant } from "../../utils/montants.js";
import { normaliserMontant, validerMontant } from "../../utils/validation.js";

const CONFIGURATION = {
  depot: {
    titre: "Effectuer un dépôt",
    sousTitre: "Créditer un compte bancaire.",
    boutonVerifier: "Vérifier le dépôt",
    titreModal: "Confirmer le dépôt",
    descriptionModal: "Vérifiez les informations ci-dessous avant d’exécuter le dépôt.",
    boutonConfirmer: "Confirmer le dépôt",
    envoi: "Dépôt en cours…",
    codeOperation: "DEPOT",
    action: deposer,
    confirmation: libelleTypeOperation("DEPOT"),
    Icone: IconeDepot,
    ton: "mint",
  },
  retrait: {
    titre: "Effectuer un retrait",
    sousTitre: "Débiter un compte bancaire selon ses règles.",
    boutonVerifier: "Vérifier le retrait",
    titreModal: "Confirmer le retrait",
    descriptionModal: "Vérifiez les informations ci-dessous avant d’exécuter le retrait.",
    boutonConfirmer: "Confirmer le retrait",
    envoi: "Retrait en cours…",
    codeOperation: "RETRAIT",
    action: retirer,
    confirmation: libelleTypeOperation("RETRAIT"),
    Icone: IconeRetrait,
    ton: "amber",
  },
};

// Formulaire dépôt/retrait avec modale de confirmation explicite avant exécution.
export default function FormulaireDepotRetrait({ type, options, onSelectionnerCompte, onReussi }) {
  const configuration = CONFIGURATION[type];
  const { Icone } = configuration;

  const [saisie, setSaisie] = useState({ compteId: "", montant: "" });
  const [erreurs, setErreurs] = useState({});
  const [envoi, setEnvoi] = useState(false);
  const [erreurServeur, setErreurServeur] = useState("");
  const [confirmationOuverte, setConfirmationOuverte] = useState(false);

  function modifierSaisie(champ, valeur) {
    setSaisie((precedente) => ({ ...precedente, [champ]: valeur }));
    setErreurs((precedentes) => (precedentes[champ] ? { ...precedentes, [champ]: "" } : precedentes));
    if (erreurServeur) setErreurServeur("");
    if (champ === "compteId") {
      onSelectionnerCompte?.(valeur);
    }
  }

  function preparerConfirmation(evenement) {
    evenement.preventDefault();
    if (envoi) return;
    const montantNormalise = normaliserMontant(saisie.montant);
    const nouvellesErreurs = {
      compteId: saisie.compteId === "" ? "Choisissez un compte." : "",
      montant: validerMontant(montantNormalise),
    };
    setErreurs(nouvellesErreurs);
    if (nouvellesErreurs.compteId || nouvellesErreurs.montant) return;

    setErreurServeur("");
    setConfirmationOuverte(true);
  }

  async function confirmerOperation() {
    if (envoi) return;
    const montantNormalise = normaliserMontant(saisie.montant);
    setEnvoi(true);
    setErreurServeur("");
    try {
      const transaction = await configuration.action(
        Number(saisie.compteId),
        montantNormalise,
      );
      setConfirmationOuverte(false);
      onReussi(
        `${configuration.confirmation} de ${formaterMontant(transaction.montant)} DA effectué. ` +
          `Nouveau solde : ${formaterMontant(transaction.solde_apres)} DA.`,
      );
      setSaisie((precedente) => ({ ...precedente, montant: "" }));
      setErreurs({});
    } catch (erreur) {
      setConfirmationOuverte(false);
      setErreurServeur(erreur.message);
    } finally {
      setEnvoi(false);
    }
  }

  const optionCompte = options.find((opt) => opt.valeur === saisie.compteId) ?? null;
  const montantNormalise = normaliserMontant(saisie.montant);
  const montantValide = validerMontant(montantNormalise) === "";
  const soldeAttendu =
    optionCompte && montantValide
      ? calculerSoldeAttendu({
          soldeActuel: optionCompte.compte.solde,
          typeOperation: configuration.codeOperation,
          montant: montantNormalise,
        })
      : null;

  return (
    <>
      <div className="panel-heading">
        <div>
          <h2>{configuration.titre}</h2>
          <p>{configuration.sousTitre}</p>
        </div>
        <span className={`metric-icon ${configuration.ton}`}>
          <Icone size={18} />
        </span>
      </div>

      <form onSubmit={preparerConfirmation} noValidate autoComplete="off">
        <div className="form-body">
          <ChampSelectRecherche
            id={`${type}-compte`}
            libelle="Compte bancaire"
            placeholder="Rechercher un compte par numéro ou titulaire…"
            videTexte="Aucun compte trouvé."
            options={options}
            valeur={saisie.compteId}
            onChange={(valeur) => modifierSaisie("compteId", valeur)}
            erreur={erreurs.compteId}
            disabled={envoi}
          />
          <Champ
            id={`${type}-montant`}
            name={`${type}-montant-libre`}
            libelle="Montant (DA)"
            type="text"
            inputMode="decimal"
            autoComplete="off"
            spellCheck={false}
            placeholder="Ex. 1200.50"
            aide="Montant strictement positif, deux décimales maximum."
            valeur={saisie.montant}
            onChange={(e) => modifierSaisie("montant", e.target.value)}
            erreur={erreurs.montant}
            disabled={envoi}
          />
          <Message type="erreur" texte={erreurServeur} />
        </div>
        <div className="form-footer">
          <BoutonChargement type="submit" loading={envoi}>
            {!envoi && <Icone size={15} />}
            {envoi ? configuration.envoi : configuration.boutonVerifier}
          </BoutonChargement>
        </div>
      </form>

      <Modal
        ouvert={confirmationOuverte}
        onFermer={() => {
          if (!envoi) setConfirmationOuverte(false);
        }}
        titre={configuration.titreModal}
        description={configuration.descriptionModal}
      >
        {optionCompte && (
          <div className="space-y-4">
            <div className="confirm-summary">
              <div className="confirm-summary-row">
                <span>Type d’opération</span>
                <div>
                  <BadgeOperation type={configuration.codeOperation} />
                </div>
              </div>

              <div className="confirm-summary-row">
                <span>Compte sélectionné</span>
                <div>
                  <strong className="mono">{optionCompte.compte.numero}</strong>
                  <div className="cell-sub">{optionCompte.titulaire}</div>
                  <div className="mt-1">
                    <BadgeTypeCompte type={optionCompte.compte.type_compte} />
                  </div>
                </div>
              </div>

              <div className="confirm-summary-row">
                <span>Solde actuel</span>
                <strong>{formaterMontant(optionCompte.compte.solde)} DA</strong>
              </div>

              <div className="confirm-summary-amount">
                <span>Montant de l’opération</span>
                <strong>{formaterMontant(montantNormalise)} DA</strong>
              </div>

              {soldeAttendu !== null && (
                <div className="confirm-summary-row">
                  <span>Solde attendu après opération</span>
                  <strong>{formaterMontant(soldeAttendu)} DA</strong>
                </div>
              )}
            </div>

            <div className="dialog-actions">
              <Bouton
                variant="outline"
                onClick={() => setConfirmationOuverte(false)}
                disabled={envoi}
              >
                Annuler
              </Bouton>
              <BoutonChargement loading={envoi} onClick={confirmerOperation}>
                {!envoi && <Icone size={15} />}
                {envoi ? configuration.envoi : configuration.boutonConfirmer}
              </BoutonChargement>
            </div>
          </div>
        )}
      </Modal>
    </>
  );
}
