import { useEffect, useState } from "react";
import { obtenirStatistiquesGlobales } from "../../api/consultation.js";
import { Bouton } from "../../components/Bouton.jsx";
import CarteChiffre from "../../components/CarteChiffre.jsx";
import Champ from "../../components/Champ.jsx";
import { IconeDepot, IconeOperations, IconeRetrait } from "../../components/Icons.jsx";
import Message from "../../components/Message.jsx";
import { libelleNombreOperations } from "../../utils/libelles.js";
import { formaterMontant } from "../../utils/montants.js";
import { normaliserDateIso, validerPeriode } from "../../utils/periodes.js";

// Statistiques d'activité financière de la banque sur une période facultative.
// Les indicateurs d'état actuel (nombre de comptes, solde global, répartition) figurent dans le Tableau de bord.
export default function StatistiquesGlobales() {
  const [periode, setPeriode] = useState({ dateDebut: "", dateFin: "" });
  const [resultat, setResultat] = useState({ cle: "", statistiques: null, erreur: "" });

  const cle = JSON.stringify(periode);
  const erreurPeriode = validerPeriode(periode.dateDebut, periode.dateFin);
  const enAttente = erreurPeriode === "" && resultat.cle !== cle;
  const statistiques = resultat.cle === cle ? resultat.statistiques : null;
  const erreur = resultat.cle === cle ? resultat.erreur : "";

  function modifierPeriode(champ, valeur) {
    setPeriode((precedente) => ({ ...precedente, [champ]: normaliserDateIso(valeur) }));
  }

  useEffect(() => {
    if (validerPeriode(periode.dateDebut, periode.dateFin) !== "") return;

    let actif = true;
    const cleCourante = JSON.stringify(periode);
    obtenirStatistiquesGlobales({
      dateDebut: normaliserDateIso(periode.dateDebut),
      dateFin: normaliserDateIso(periode.dateFin),
    })
      .then((donnees) => {
        if (actif) setResultat({ cle: cleCourante, statistiques: donnees, erreur: "" });
      })
      .catch((e) => {
        if (actif) setResultat({ cle: cleCourante, statistiques: null, erreur: e.message });
      });
    return () => {
      actif = false;
    };
  }, [periode]);

  const aUnePeriode = Boolean(periode.dateDebut || periode.dateFin);

  return (
    <div className="space-y-6">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Activité financière sur la période</h2>
            <p>
              Les dates filtrent les dépôts, retraits et virements. Les soldes actuels et la répartition des comptes sont affichés dans le Tableau de bord.
            </p>
          </div>
          {aUnePeriode && (
            <Bouton
              variant="outline"
              size="sm"
              onClick={() => setPeriode({ dateDebut: "", dateFin: "" })}
            >
              Réinitialiser
            </Bouton>
          )}
        </div>
        <div className="filters cols-2">
          <Champ
            id="globales-debut"
            libelle="Date de début"
            type="date"
            valeur={periode.dateDebut}
            onChange={(e) => modifierPeriode("dateDebut", e.target.value)}
          />
          <Champ
            id="globales-fin"
            libelle="Date de fin"
            type="date"
            valeur={periode.dateFin}
            onChange={(e) => modifierPeriode("dateFin", e.target.value)}
            erreur={erreurPeriode}
          />
        </div>
      </section>

      <Message type="erreur" texte={erreur} />
      {enAttente && <p className="muted">Chargement…</p>}

      {statistiques && !enAttente && (
        <div className="metric-grid cols-3 stats-block">
          <CarteChiffre
            libelle="Dépôts"
            valeur={`${formaterMontant(statistiques.depots.montant)} DA`}
            icone={<IconeDepot size={18} />}
            ton="mint"
            estMonnaie
            precision={libelleNombreOperations(statistiques.depots.nombre)}
          />
          <CarteChiffre
            libelle="Retraits"
            valeur={`${formaterMontant(statistiques.retraits.montant)} DA`}
            icone={<IconeRetrait size={18} />}
            ton="amber"
            estMonnaie
            precision={libelleNombreOperations(statistiques.retraits.nombre)}
          />
          <CarteChiffre
            libelle="Virements"
            valeur={`${formaterMontant(statistiques.virements.montant)} DA`}
            icone={<IconeOperations size={18} />}
            ton="blue"
            estMonnaie
            precision={`${libelleNombreOperations(statistiques.virements.nombre)} · compté une fois (ligne débit)`}
          />
        </div>
      )}
    </div>
  );
}
