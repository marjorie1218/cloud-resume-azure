import json
import logging
import os
from functools import lru_cache

import azure.functions as func
from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError, ResourceExistsError, ResourceNotFoundError
from azure.data.tables import TableClient, UpdateMode
from azure.identity import DefaultAzureCredential

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

NOM_TABLE = "compteur"
CLE_PARTITION = "cv"
CLE_LIGNE = "visites"
ESSAIS_MAX = 5


@lru_cache
def obtenir_table() -> TableClient:
    """Ouvre une connexion à la table du compteur, avec une identité au lieu d'une clé."""
    return TableClient(
        endpoint=os.environ["TABLES_URL"],
        table_name=NOM_TABLE,
        credential=DefaultAzureCredential(),
    )


def incrementer(table) -> int:
    """Ajoute 1 au compteur et renvoie le nouveau total, sans perdre de visite."""
    for essai in range(1, ESSAIS_MAX + 1):
        try:
            fiche = table.get_entity(partition_key=CLE_PARTITION, row_key=CLE_LIGNE)
        except ResourceNotFoundError:
            nouvelle_fiche = {"PartitionKey": CLE_PARTITION, "RowKey": CLE_LIGNE, "nombre": 1}
            try:
                table.create_entity(entity=nouvelle_fiche)
                return 1
            except ResourceExistsError:
                continue

        fiche["nombre"] = fiche["nombre"] + 1

        try:
            table.update_entity(
                entity=fiche,
                mode=UpdateMode.REPLACE,
                etag=fiche.metadata["etag"],
                match_condition=MatchConditions.IfNotModified,
            )
            return fiche["nombre"]
        except HttpResponseError as erreur:
            if erreur.status_code == 412:
                logging.warning("Conflit d'ETag, nouvel essai (%d/%d)", essai, ESSAIS_MAX)
                continue
            raise

    raise RuntimeError("Le compteur n'a pas pu être mis à jour après plusieurs essais.")


@app.route(route="visites", methods=["GET", "POST"])
def visites(req: func.HttpRequest) -> func.HttpResponse:
    """Point d'entrée de l'API : appelé à chaque ouverture du CV."""
    try:
        total = incrementer(obtenir_table())
    except Exception:
        logging.exception("Erreur lors de la mise à jour du compteur")
        return func.HttpResponse(
            json.dumps({"erreur": "Le compteur est indisponible."}),
            status_code=500,
            mimetype="application/json",
        )

    logging.info("Visite numéro %d", total)

    return func.HttpResponse(
        json.dumps({"visites": total}),
        status_code=200,
        mimetype="application/json",
    )