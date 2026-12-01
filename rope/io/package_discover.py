from os import listdir
from pathlib import Path
from rope.definitions.rope_def import MOTIF_PATH


def find_packages() -> tuple[list[Path], list[Path], list[Path], list[Path]]:
    """Discover motif TOML files and unexpected files in the RNA library.

    Returns ``(packages, root_files, type_files, missing_toml)``. Package and
    missing-TOML paths point to ``motif.toml`` locations; the other lists
    contain files directly under the library root or a motif-type directory.
    Directory traversal follows filesystem order rather than sorting entries.
    """
    found = []
    missing_toml = []
    root_files = []
    type_files = []


    for type_dir in listdir(MOTIF_PATH):
        type_path = MOTIF_PATH/type_dir
        if type_path.is_file():
            root_files.append(type_path)
            continue
        for motif_dir in listdir(type_path):
            motif_path = type_path/motif_dir
            if motif_path.is_file():
                type_files.append(motif_path)
                continue
            toml = motif_path/"motif.toml"
            if not toml.exists():
                missing_toml.append(toml)
                continue
            found.append(toml)
    return found ,root_files,type_files,missing_toml