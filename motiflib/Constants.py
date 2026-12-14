
structural_markers = ["^","#","¤","%","£"]

SUGAR_ATOMS = ['C3\'', 'C4\'', 'C5\'', 'O4\'',"P"]


from pathlib import Path
ROOT = Path(__file__).resolve().parents[0]
FOLDER = ROOT/"data"/"RNA_lib"/"motifs"
MOTIF_PATH = ROOT/"motif_lib"/"motifs"
NT_PATH = ROOT/"motif_lib"/"nucleotides"


one_letter_code = {"A":{"A"},
                   "C":{"C"},
                   "G":{"G"},
                   "U":{"U"},
                   "T":{"U"},
                   "W":{"U","A"},
                   "S":{"C","G"},
                   "K":{"U","G"},
                   "N":{"C","G","U","A","N"},
                   "Y":{"C","U"},
                   "R":{"G","A"},
                   "M":{"A","C"},
                   "V":{"A","C","G"},
                   "H":{"A","C","U"},
                   "D":{"A","G","U"},
                   "B":{"C","G","U"},}



amino_acids = {
    "ALA", "ARG", "ASN", "ASP", "CYS",
    "GLU", "GLN", "GLY", "HIS", "ILE",
    "LEU", "LYS", "MET", "PHE", "PRO",
    "SER", "THR", "TRP", "TYR", "VAL"
}
