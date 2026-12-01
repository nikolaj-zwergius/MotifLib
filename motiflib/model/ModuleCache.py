from collections.abc import Mapping

from motiflib.io.motif_loader import load_motif
from motiflib.model.Motif3D import Motif3D
from motiflib.model.records import IndexEntry

class motifCache:

    """Reuse motif instances by ``(symbol, requested_variant)`` key.

    The index supplies the motif path and name; absent ligand selections use
    the ``"default"`` variant. Cached instances are shared by all callers using
    the same key.
    """

    def __init__(self, index_library: Mapping[str, IndexEntry]) -> None:
        self.index_library = index_library
        self.index_libary_name_key = {}
        self.cache: dict[tuple[str, str], Motif3D] = {}

    def get_motif(self, symbol: str, ligands: Mapping[str, str]) -> Motif3D:
        name  =  self.index_library[symbol].name
        variant = ligands.get(name, "default")
        key = (symbol, variant)

        if key not in self.cache:
            self.cache[key] = self.load_motif(key)

        return self.cache[key]
    
    def load_motif(self, key: tuple[str, str]) -> Motif3D:
        path = self.index_library[key[0]].path
        mod  = load_motif(path,key[1])
        return mod


    