"""The intermission ontology: what exists and what may happen.

``ontology.yaml`` in this folder is the definition. This module loads it and
opens the engine that runs its actions. It is the only module that imports the
vendored nano-onto engine, so the rest of intermission reaches the engine through it.
"""

from importlib import resources
from pathlib import Path

from intermission._vendor.nano_onto import (
    ActionResult,
    Actor,
    Engine,
    Ontology,
    StoreError,
    VersionError,
    open_store,
)

__all__ = [
    "ActionResult",
    "Actor",
    "Engine",
    "Ontology",
    "StoreError",
    "VersionError",
    "load_ontology",
    "open_engine",
]


def load_ontology() -> Ontology:
    """Load the ontology definition that ships with intermission."""
    definition = resources.files(__name__) / "ontology.yaml"
    with resources.as_file(definition) as path:
        return Ontology.load(path)


def open_engine(database: str | Path) -> Engine:
    """Open the engine on a database that follows the intermission ontology.

    ``database`` is the path of a SQLite file. The engine creates it, with its
    tables, when it does not exist yet. A database that follows another ontology
    is refused with ``VersionError`` and closed again.

    The engine can keep a graph replica beside the database, and reads where
    from ``NANO_ONTO_GRAPH``. intermission keeps none, whatever that variable says.

    The engine picks its backend from the path, and this function does not
    override that: a path such as ``intermission.duckdb`` or a ``postgresql://`` URL
    does not open a SQLite file.
    """
    ontology = load_ontology()
    # An empty graph path tells the engine not to look for one in the environment.
    store = open_store(str(database), ontology, graph="")
    try:
        return Engine(ontology, store)
    except BaseException:
        store.close()
        raise
