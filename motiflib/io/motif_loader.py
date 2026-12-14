from pathlib import Path
from typing import Any

from motiflib.model.Motif3D import Motif3D, segmented_motif3D
from motiflib.Constants import MOTIF_PATH
import tomllib



def load_toml(package_path: str | Path) -> dict[str, Any]:
    with open(package_path, "rb") as f:
        data = tomllib.load(f)

    return data


def load_motif(path: str | Path, wanted_variant: str) -> Motif3D | segmented_motif3D:
    """Load a motif definition and its requested variant from the RNA library.

    Relative ``path`` values are resolved under the library's motif directory.
    The TOML's ``motif.type`` selects a regular or segmented motif. The
    ``default`` table is used for the requested ``"default"`` variant when no
    matching entry exists; other missing variants raise ``KeyError``. An
    unrecognized motif type raises ``TypeError``.
    """
    path =  MOTIF_PATH/path
    toml = load_toml(path/"motif.toml")
    meta: dict[str, Any] = toml.get("metadata",{})
    motif: dict[str, Any] = toml.get("motif",{})
    variant: dict[str, Any] = toml.get("variant",{}).get(wanted_variant,{})
    if variant == {}:
        defualt = toml.get("default",{})
        if wanted_variant == "default":
            variant = defualt
        if variant == {}:
            raise KeyError("Invalid ligand given")

    name = meta.get("name","")
    symbol = motif.get("symbol","")
    sequence= motif.get("sequence",None)
    priority = int(motif.get("priority",0))
    nonstandard = bool(motif.get("nonstandard",False))
    file = path/variant.get("file","")
    motif_type= motif.get("type")
    ligand = variant.get("ligand",None)
    protein = motif.get("protein",False)

    if motif_type == "motif":
        mod = Motif3D(name,file,symbol,sequence,priority,nonstandard,ligand,protein)
    elif motif_type == "segmented":
        sequence = motif.get("segments",[])
        spacer = motif.get("spacer",[])
        mod = segmented_motif3D(name,file,symbol,sequence,spacer,priority,ligand,protein)
    else:
        raise TypeError("No valid type for motif is given")
    return mod
