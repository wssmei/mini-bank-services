# Données fictives de démonstration (`seed`)

Le script officiel de peuplement se trouve dans `backend/scripts/seed_db.py` afin d'utiliser directement les modèles SQLAlchemy, les règles métier (`Banque`, `CompteCourant`, `CompteEpargne`) et la configuration `.env` du backend.

Exécution depuis le dossier `backend/` (après activation du `.venv` et initialisation du schéma) :

```bash
cd backend
source .venv/bin/activate

# Peuplement idempotent sur base vierge
python -m scripts.seed_db

# Remplacement complet après sauvegarde (confirmation explicite requise)
python -m scripts.seed_db --reset --confirm-reset bankservices
```
