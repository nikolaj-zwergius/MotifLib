
structural_markers = ["^","#","¤","%","£"]

SUGAR_ATOMS = ['C3\'', 'C4\'', 'C5\'', 'O4\'',"P"]


from pathlib import Path
ROOT = Path(__file__).resolve().parents[0]
FOLDER = ROOT/"data"/"RNA_lib"/"motifs"
MOTIF_PATH = ROOT/"motif_lib"/"motifs"
NT_PATH = ROOT/"motif_lib"/"nucleotides"