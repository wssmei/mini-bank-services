import { useEffect, useState } from "react";
import { obtenirReleveCompte, telechargerReleveComptePdf } from "../../api/rapports.js";
import { BadgeOperation } from "../../components/Badges.jsx";
import { Bouton, BoutonChargement } from "../../components/Bouton.jsx";
import CarteChiffre from "../../components/CarteChiffre.jsx";
import Champ from "../../components/Champ.jsx";
import ChampSelectRecherche from "../../components/ChampSelectRecherche.jsx";
import {
  IconeComptes,
  IconeDepot,
  IconeOperations,
  IconeRetrait,
  IconeTelecharger,
} from "../../components/Icons.jsx";
import Message from "../../components/Message.jsx";
import { EtatVide } from "../../components/UiPrimitives.jsx";
import { nomDuTitulaire } from "../../utils/comptes.js";
import { formaterMontant } from "../../utils/montants.js";
import {
  bornesCetteAnnee,
  bornesSixDerniersMois,
  formaterDateHeure,
  normaliserDateIso,
  validerPeriode,
} from "../../utils/periodes.js";

// Relevé de compte PDF : sélection du compte, période obligatoire, aperçu chiffré et téléchargement PDF.
export default function ReleveCompte({ options, comptes = [], clients = [], compteInitialId = "" }) {
  const defaut = bornesSixDerniersMois();
  const [filtres, setFiltres] = useState({
    compteId: compteInitialId,
    dateDebut: defaut.debut,
    dateFin: defaut.fin,
  });
  const [resultat, setResultat] = useState({ cle: "", releve: null, erreur: "" });
  const [exportPdf, setExportPdf] = useState(false);
  const [erreurTelechargement, setErreurTelechargement] = useState("");

  const cle = JSON.stringify(filtres);
  const datesManquantes = !filtres.dateDebut || !filtres.dateFin;
  const erreurPeriode = datesManquantes
    ? "Les dates de début et de fin sont obligatoires."
    : validerPeriode(filtres.dateDebut, filtres.dateFin);
  const pret = filtres.compteId !== "" && erreurPeriode === "";
  const enAttente = pret && resultat.cle !== cle;
  const releve = resultat.cle === cle ? resultat.releve : null;
  const erreur = resultat.cle === cle ? resultat.erreur : "";
  const compteSelectionne = comptes.find((c) => String(c.id) === filtres.compteId) ?? null;

  function modifierFiltre(champ, valeur) {
    const valeurPropre =
      champ === "dateDebut" || champ === "dateFin" ? normaliserDateIso(valeur) : valeur;
    setFiltres((precedents) => ({ ...precedents, [champ]: valeurPropre }));
    if (erreurTelechargement) setErreurTelechargement("");
  }

  function appliquerPeriode(periode) {
    setFiltres((precedents) => ({
      ...precedents,
      dateDebut: periode.debut,
      dateFin: periode.fin,
    }));
    if (erreurTelechargement) setErreurTelechargement("");
  }

  useEffect(() => {
    const { compteId, dateDebut, dateFin } = filtres;
    if (!compteId || !dateDebut || !dateFin || validerPeriode(dateDebut, dateFin) !== "") return;

    let actif = true;
    const cleCourante = JSON.stringify(filtres);
    obtenirReleveCompte(compteId, { dateDebut, dateFin })
      .then((donnees) => {
        if (actif) setResultat({ cle: cleCourante, releve: donnees, erreur: "" });
      })
      .catch((e) => {
        if (actif) setResultat({ cle: cleCourante, releve: null, erreur: e.message });
      });
    return () => {
      actif = false;
    };
  }, [filtres]);

  async function telechargerPdf() {
    if (!pret) return;
    setExportPdf(true);
    setErreurTelechargement("");
    try {
      await telechargerReleveComptePdf(filtres.compteId, {
        dateDebut: filtres.dateDebut,
        dateFin: filtres.dateFin,
      });
    } catch (e) {
      setErreurTelechargement(e.message);
    } finally {
      setExportPdf(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="panel overflow-visible">
        <div className="panel-heading">
          <div>
            <h2>Relevé de compte (PDF)</h2>
            <p>
              Sélectionnez un compte et une période pour prévisualiser la synthèse et télécharger le relevé PDF.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Bouton variant="outline" size="sm" onClick={() => appliquerPeriode(bornesSixDerniersMois())}>
              6 derniers mois
            </Bouton>
            <Bouton variant="outline" size="sm" onClick={() => appliquerPeriode(bornesCetteAnnee())}>
              Cette année
            </Bouton>
            <BoutonChargement loading={exportPdf} disabled={!pret} onClick={telechargerPdf}>
              {!exportPdf && <IconeTelecharger size={15} />}
              {exportPdf ? "Génération…" : "Télécharger le relevé PDF"}
            </BoutonChargement>
          </div>
        </div>

        <div className="filters cols-3">
          <ChampSelectRecherche
            id="releve-compte"
            libelle="Compte"
            placeholder="Rechercher par numéro ou titulaire…"
            videTexte="Aucun compte trouvé."
            options={options}
            valeur={filtres.compteId}
            onChange={(valeur) => modifierFiltre("compteId", valeur)}
          />
          <Champ
            id="releve-debut"
            libelle="Date de début"
            type="date"
            valeur={filtres.dateDebut}
            onChange={(e) => modifierFiltre("dateDebut", e.target.value)}
            erreur={!filtres.dateDebut ? "Obligatoire." : ""}
          />
          <Champ
            id="releve-fin"
            libelle="Date de fin"
            type="date"
            valeur={filtres.dateFin}
            onChange={(e) => modifierFiltre("dateFin", e.target.value)}
            erreur={!filtres.dateFin ? "Obligatoire." : validerPeriode(filtres.dateDebut, filtres.dateFin)}
          />
        </div>
      </section>

      <Message type="erreur" texte={erreurTelechargement || erreur} />

      {filtres.compteId === "" ? (
        <section className="panel">
          <EtatVide
            titre="Sélectionnez un compte"
            message="Choisissez un compte bancaire et la période du relevé pour afficher l’aperçu financier."
          />
        </section>
      ) : !pret ? null : enAttente ? (
        <p className="muted">Calcul du relevé…</p>
      ) : releve ? (
        <>
          {compteSelectionne && (
            <h2 className="stats-title">
              {nomDuTitulaire(compteSelectionne.client_id, clients)}{" "}
              <span className="mono muted">· {compteSelectionne.numero}</span>
            </h2>
          )}

          <div className="metric-grid stats-block">
            <CarteChiffre
              libelle="Solde d'ouverture"
              valeur={`${formaterMontant(releve.resume.solde_ouverture)} DA`}
              icone={<IconeComptes size={18} />}
              ton="blue"
              estMonnaie
              precision={`Avant le ${filtres.dateDebut}`}
            />
            <CarteChiffre
              libelle="Total crédits"
              valeur={`${formaterMontant(releve.resume.total_credits)} DA`}
              icone={<IconeDepot size={18} />}
              ton="mint"
              estMonnaie
              precision={`Dépôts : ${formaterMontant(releve.resume.total_depots)} · Virements : ${formaterMontant(releve.resume.total_virements_recus)}`}
            />
            <CarteChiffre
              libelle="Total débits"
              valeur={`${formaterMontant(releve.resume.total_debits)} DA`}
              icone={<IconeRetrait size={18} />}
              ton="amber"
              estMonnaie
              precision={`Retraits : ${formaterMontant(releve.resume.total_retraits)} · Virements : ${formaterMontant(releve.resume.total_virements_emis)}`}
            />
            <CarteChiffre
              libelle="Solde de clôture"
              valeur={`${formaterMontant(releve.resume.solde_cloture)} DA`}
              icone={<IconeOperations size={18} />}
              ton="teal"
              estMonnaie
              precision={`${releve.resume.nombre_operations} opération(s) sur la période`}
            />
          </div>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>Aperçu chronologique des mouvements</h2>
                <p>Les opérations sont classées de la plus ancienne à la plus récente (heure d’Algérie).</p>
              </div>
            </div>

            {releve.operations.length === 0 ? (
              <EtatVide
                titre="Aucune opération sur la période"
                message="Le relevé PDF reste téléchargeable et présentera les soldes d’ouverture et de clôture."
              />
            ) : (
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Date (Algérie)</th>
                      <th>Réf.</th>
                      <th>Opération</th>
                      <th className="align-right">Débit</th>
                      <th className="align-right">Crédit</th>
                      <th className="align-right">Solde après</th>
                    </tr>
                  </thead>
                  <tbody>
                    {releve.operations.map((op) => (
                      <tr key={op.id}>
                        <td data-label="Date" className="whitespace-nowrap">
                          {formaterDateHeure(op.date_operation)}
                        </td>
                        <td data-label="Réf." className="mono muted">
                          {op.reference}
                        </td>
                        <td data-label="Opération">
                          <BadgeOperation type={op.type_operation} />
                        </td>
                        <td data-label="Débit" className="align-right amount">
                          {op.debit !== null ? `${formaterMontant(op.debit)} DA` : "—"}
                        </td>
                        <td data-label="Crédit" className="align-right amount positive">
                          {op.credit !== null ? `${formaterMontant(op.credit)} DA` : "—"}
                        </td>
                        <td data-label="Solde après" className="align-right amount">
                          {formaterMontant(op.solde_apres)} DA
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      ) : null}
    </div>
  );
}
