"""The tk-octo ontology: what exists and what may happen.

``ontology.yaml`` in this folder is the definition. This module loads it and
opens the engine that runs its actions. It is the only module that imports the
vendored nano-onto engine, so the rest of tk-octo reaches the engine through it.
"""

from importlib import resources
from pathlib import Path

from tk_octo._vendor.nano_onto import (
    ActionResult,
    Actor,
    Engine,
    Ontology,
    open_store,
)

__all__ = [
    "ActionResult",
    "Actor",
    "Engine",
    "Ontology",
    "load_ontology",
    "open_engine",
]


def load_ontology() -> Ontology:
    """Load the ontology definition that ships with tk-octo."""
    definition = resources.files(__name__) / "ontology.yaml"
    with resources.as_file(definition) as path:
        return Ontology.load(path)


def open_engine(database: str | Path) -> Engine:
    """Open the engine on a database that follows the tk-octo ontology.

    The database is a SQLite file. The engine creates it, with its tables, when
    it does not exist yet.
    """
    ontology = load_ontology()
    return Engine(ontology, open_store(str(database), ontology))
