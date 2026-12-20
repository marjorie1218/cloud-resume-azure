import pytest
from azure.core.exceptions import HttpResponseError, ResourceExistsError, ResourceNotFoundError

from function_app import incrementer


def erreur_412():
    """Fabrique l'erreur qu'Azure renvoie quand l'ETag a changé."""
    erreur = HttpResponseError(message="Precondition Failed")
    erreur.status_code = 412
    return erreur


class FausseFiche(dict):
    """Une fiche comme celles de Table Storage : un dictionnaire, avec un ETag."""

    def __init__(self, donnees, etag):
        super().__init__(donnees)
        self.metadata = {"etag": etag}


class FausseTable:
    """Imite une table Azure, en mémoire, sans réseau."""

    def __init__(self, nombre_initial=None):
        self.fiches = {}
        self.version = 0
        self.conflits_a_provoquer = 0
        if nombre_initial is not None:
            self.fiches[("cv", "visites")] = {"PartitionKey": "cv", "RowKey": "visites", "nombre": nombre_initial}

    def get_entity(self, partition_key, row_key):
        cle = (partition_key, row_key)
        if cle not in self.fiches:
            raise ResourceNotFoundError("Fiche introuvable")
        return FausseFiche(self.fiches[cle], etag=str(self.version))

    def create_entity(self, entity):
        cle = (entity["PartitionKey"], entity["RowKey"])
        if cle in self.fiches:
            raise ResourceExistsError("La fiche existe déjà")
        self.fiches[cle] = dict(entity)
        self.version += 1

    def update_entity(self, entity, mode, etag, match_condition):
        cle = (entity["PartitionKey"], entity["RowKey"])
        if self.conflits_a_provoquer > 0:
            self.conflits_a_provoquer -= 1
            self.fiches[cle]["nombre"] += 1
            self.version += 1
        if etag != str(self.version):
            raise erreur_412()
        self.fiches[cle] = dict(entity)
        self.version += 1


def test_premiere_visite_cree_la_fiche():
    table = FausseTable()

    total = incrementer(table)

    assert total == 1
    assert table.fiches[("cv", "visites")]["nombre"] == 1

def test_une_visite_ajoute_un():
    table = FausseTable(41)

    total = incrementer(table)

    assert total == 42
    assert table.fiches[("cv", "visites")]["nombre"] == 42

def test_conflit_aucune_visite_perdue():
    table = FausseTable(10)
    table.conflits_a_provoquer = 2

    total = incrementer(table)

    assert total == 13
    assert table.fiches[("cv", "visites")]["nombre"] == 13

def test_trop_de_conflits_leve_une_erreur():
    table = FausseTable(5)
    table.conflits_a_provoquer = 5

    with pytest.raises(RuntimeError):
        incrementer(table)