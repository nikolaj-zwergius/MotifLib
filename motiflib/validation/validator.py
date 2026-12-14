from motiflib.Constants import one_letter_code, amino_acids
from motiflib.io.package_discover import find_packages
from motiflib.io.index_handler import load_index, write_index, index_line_maker
from motiflib.model.records import ValidationStatus,ValidationResult,ValidationReport,Validationcontext
from motiflib.model.records import IndexEntry
from motiflib.io.motif_loader import load_toml
from tomllib import TOMLDecodeError
from pathlib import Path
from typing import Any

def validator() -> None:
    """Validate discovered motif packages and rebuild both library indexes.

    Validation results are printed after index files have been updated.
    """
    packages,_,_,_ = find_packages()
    index = load_index()
    master_report:list[ValidationReport] = []
    
    for package in packages:
        context = Validationcontext(package=package,global_skip = False,path=package.parent)
        report = ValidationReport(
            package=package.parent.stem,
            path = package,
            motif=None,
            reports=[],
            validated=ValidationStatus.FAIL,
            indexed=False
        )
        result = validate_toml(context)
        report.reports.append(result)
        if result.status == ValidationStatus.FAIL:
            context.global_skip = True
        
        result = validate_files(context)
        report.reports.append(result)
        if result.status == ValidationStatus.FAIL:
            context.global_skip = True

        result = validate_index_state(context,index)
        report.reports.append(result)
        if result.status == ValidationStatus.FAIL:
            context.global_skip = True

        for i in report.reports:
            #print(package.parent.stem,i.stage,i.status)
            if i.status == ValidationStatus.FAIL:
                master_report.append(report)
                break
        else:
            report.validated = ValidationStatus.PASS
            master_report.append(report)
    index_lines = []
    variant_lines = []
    used_symbols = []
    for report in master_report:
        if report.validated == ValidationStatus.PASS:
            toml = load_toml(report.path)
            used_symbols.append(toml.get("motif",{}).get("symbol"))
            index_line, variant_line = index_line_maker(toml,report.path)
            index_lines.append(index_line)
            variant_lines.append(variant_line)
    for key in index:
        if key not in used_symbols:
            index_lines.append(index[key].index_line)
    write_index(index_lines,variant_lines)
    validation_reporter(master_report)

def validation_reporter(master_report: list[ValidationReport]) -> None:
    for report in master_report:
        print(report.package, report.validated)
        for sub in report.reports:
            if  report.validated != ValidationStatus.PASS or sub.functional_error:
             print("\t",sub.stage,sub.status)
            if sub.errors:
                print("\t ERRORS:")
                for error in sub.errors:
                    print("\t\t",error)
            if sub.functional_error:
                print("\t Functional Error: ")
                for error in sub.functional_error:
                    print("\t\t", error)
            if sub.functional_warnings and report.validated != ValidationStatus.PASS :
                print("\t F warn:")
                for error in sub.functional_warnings:
                    print("\t\t",error)
            if sub.warnings and report.validated != ValidationStatus.PASS :
                print("\t WARN:")
                for error in sub.warnings:
                    print("\t\t",error)


def validate_toml(context: Validationcontext) -> ValidationResult:
    """Parse and validate a package TOML file, retaining error-free data.

    TOML parse failures are returned as validation errors. The parsed mapping
    is stored on ``context`` only when field validation produces no errors;
    warnings do not prevent a passing result.
    """
    result = ValidationResult(
        stage="TOML Validation",
        status=ValidationStatus.FAIL,
        warnings=[],
        functional_warnings =[],
        errors=[],
        functional_error = []
    )
    try:
        toml = load_toml(context.package)
    except TOMLDecodeError as e:
        result.errors.append(
            ("TomlLoadError",str(e)))
        return result
    
    _validate_toml_sections(toml, result)
    _validate_toml_fields(toml,result)
    _validate_toml_types(toml,result)

    ### missing variant logic
    if len(result.errors) == 0:
        context.toml = toml
        result.status = ValidationStatus.PASS
    return result

def _validate_toml_sections(toml: dict[str, Any], result: ValidationResult) -> None:
    error_type = "Missing Section"
    if "metadata" not in toml:
        result.errors.append((error_type, "No metadata section defined"))
    if "motif" not in toml:
        result.errors.append((error_type, "No motif section defined"))
    if "default" not in toml:
        result.errors.append((error_type, "No default section defined"))

def _validate_toml_fields(toml: dict[str, Any], result: ValidationResult) -> None:
    """Record missing required, recommended, or runtime-critical motif fields.

    Required fields are reported as errors, absent recommendations as warnings,
    and absent priority or ``nonstandard`` metadata as functional warnings.
    motif constraints and ``nonstandard`` reason fields must also agree with
    their corresponding flags.
    """
    error_type = "Missing required field"
    fwarning_type = "Missing functional field"
    warning_type = "Missing recommend field"
    metadata = toml.get("metadata",{})
    motif = toml.get("motif",{})
    default = toml.get("default",{})
    if not metadata.get("name"):
        result.errors.append((error_type, "No metadata.name field defined"))
    if not metadata.get("source"):
        result.warnings.append((warning_type,"No metadata.source field defined"))
    if not motif.get("symbol"):
        result.errors.append((error_type, "No motif.symbol field defined"))
    if not motif.get("type"):
        result.errors.append((error_type, "No motif.type field defined"))
    if motif.get("priority") is None:
        result.functional_warnings.append((fwarning_type,"No motif.priority defined"))
    if not default.get("file"):
        result.errors.append((error_type,"No default.file defined"))
    if motif.get("nonstandard") is True and not motif.get("reason"):
            result.errors.append((error_type,"when nonstandard is true reason must be given"))
    if motif.get("nonstandard") is False and  motif.get("reason"):
           result.errors.append((error_type,"when nonstandard is false no reason must be given"))
    if not motif.get("nonstandard") and not motif.get("sequence"):
        result.errors.append((error_type,"No motif.sequence field defined"))
    if motif.get("has_constraints") and not motif.get("constraints"):
        result.errors.append((error_type,"No motif.constraints field defined"))
    if motif.get("nonstandard") is None:
        result.functional_warnings.append((fwarning_type,"No motif.nonstandard defined"))
    if motif.get("has_constraints") is True:
        if not motif.get("constraints"):
            result.errors.append((error_type,"when has_constraints is true constraints must be given"))
    if motif.get("has_constraints") is False:
       if motif.get("constraints"):
           result.errors.append((error_type,"when has_constraints is false no constraints must be given"))

def _validate_toml_types(toml: dict[str, Any], result: ValidationResult) -> None:
    """Append validation errors when recognized TOML fields have wrong types."""
    error_type = "Wrong field type"
    metadata = toml.get("metadata",{})
    motif = toml.get("motif",{})
    default = toml.get("default",{})

    if metadata.get("name") and not type(metadata.get("name")) is str:
        result.errors.append((error_type,"metadata.name not string"))
    if motif.get("symbol") and not type(motif.get("symbol")) is str:
        result.errors.append((error_type,"motif.symbol not string"))
    if "priority" in motif and not type(motif.get("priority")) is int:
        result.errors.append((error_type,"motif.priority not integer"))
    if "nonstandard" in motif and not type(motif.get("nonstandard")) is bool:
        result.errors.append((error_type,"motif.nonstandard not bool"))
    if motif.get("reason") and not type(motif.get("reason")) is str:
        result.errors.append((error_type,"motif.reason not string"))
    if default.get("file") and not type(default.get("file")) is str:
        result.errors.append((error_type,"motif.reason not string"))
    if "has_constraints" in motif and not type(motif.get("has_constraints")) is bool:
        result.errors.append((error_type,"motif.has_constraints not bool"))
    if "constraints" in motif and not type(motif.get("constraints")) is list:
        result.errors.append((error_type,"motif.constraints not list"))

def validate_files(context: Validationcontext) -> ValidationResult:
    """Check structure-file references and validate package PDB entries.

    Missing files are reported before PDB validation starts; in that case the
    validation result remains failed and the PDB check is skipped.
    """
    result = ValidationResult(
        stage="File Validation",
        status=ValidationStatus.FAIL,
        warnings=[],
        functional_warnings =[],
        errors=[],
        functional_error=[]
    )
    if context.global_skip:
        result.status = ValidationStatus.SKIP
        return result
    
    _validate_extra_files_exist(context,result)
    if len(result.errors) > 0:
        return result

    _validate_pdb_files(context,result)
    if len(result.errors) == 0:
        result.status =  ValidationStatus.PASS
    return result

def _validate_pdb_files(context: Validationcontext, result: ValidationResult) -> None:
    """Check default and variant PDB entries and record their filenames.

    Default-file issues are added to ``errors`` and variant-file issues to
    ``functional_error``. The current format-checking hook reports no issues.
    """
    assert context.toml is not None
    error_type = "PDB File Error"
    pdb_files = []
    toml = context.toml
    file = toml.get("default",{}).get("file")
    variant = toml.get("variant",{})
    test_default, func_error = _pdb_logic(context.path/file,context,error_type)
    result.errors.extend(test_default)
    result.functional_error.extend(func_error)
    pdb_files.append(file)

    for key in variant:
        file = variant[key].get("file")
        error,func_error = _pdb_logic(context.path/file,context,error_type)
        result.functional_error.extend(error)       
        result.functional_error.extend(func_error)       
        pdb_files.append(file)


    context.pdbs = pdb_files



def _pdb_logic(file: Path,context:Validationcontext, error_type: str) -> tuple[list[tuple[str, str]],list[tuple[str, str]]]:
    errors = []
    first_index=None
    second_index = None
    current_index = None
    seen_index = []
    p5phos = ["P","OP1","OP2"]
    seq = []
    func_error = []
    with open(file,"r") as f:
        for line in f:
            if not line.startswith("ATOM") or line[17:20] in amino_acids:
                continue
            
            if int(line[22:26]) not in seen_index:
                current_index = int(line[22:26])
            if current_index != first_index and first_index is None:
                first_index = current_index
            if current_index != second_index and first_index is not None and second_index is None:
                second_index = current_index
            if current_index == second_index and line[13:16].strip() in p5phos:
                p5phos.pop(p5phos.index(line[13:16].strip()))
            if first_index != current_index and current_index not in seen_index:
                seen_index.append(current_index)
                seq.append(line[16:18].strip())
                
    for atom in p5phos:
        errors.append((error_type,f"5' phos atom {atom} not found in pdb at {file}"))
    if context.toml.get("motif").get("nonstandard") == True:
        return errors, func_error
    if context.toml.get("motif").get("sequence") != "".join(seq) and len(context.toml.get("motif").get("sequence"))==len(seen_index):
        missmatch = 0
        for ix, ch in enumerate(context.toml.get("motif").get("sequence")):
            if seq[ix] not in one_letter_code[ch]:
                missmatch += 1
        if missmatch > 0: 
            func_error.append((error_type,f"sequnce of the pdb {''.join(seq)} at {file} does not match toml"))
    if len(context.toml.get("motif").get("sequence"))!=len(seen_index):
        errors.append((error_type,f"Len {len(seen_index)} of the pdb at {file} does not match the length {len(context.toml.get("motif").get("sequence"))} defined in the toml"))
    return errors, func_error


def _validate_extra_files_exist(context: Validationcontext, result: ValidationResult) -> None:
    assert context.toml is not None
    assert context.path is not None
    error_type = "File not found"
    try:
        open(context.path/context.toml.get("default",{}).get("file"))
    except FileNotFoundError:
        result.errors.append((error_type,"No pdb found for default"))
    if context.toml.get("variant"):

        variants = context.toml.get("variant",{})
        for variant in context.toml.get("variant",{}):
            file = variants[variant].get("file")
            try: open(context.path/file)
            except FileNotFoundError:
                result.errors.append((error_type,f"No pdb found for variant {variant}"))


def validate_index_state(
    context: Validationcontext, index: dict[str, IndexEntry]
) -> ValidationResult:
    """Reject symbol, name, or sequence conflicts with another indexed package.

    An existing index entry for the same package path is treated as the same
    package rather than a conflict.
    """
    error_type = "Index Error"
    result = ValidationResult(
        stage="Index Validation",
        status=ValidationStatus.FAIL,
        warnings=[],
        functional_warnings =[],
        errors=[],
        functional_error=[]
    )
    if context.global_skip:
        result.status = ValidationStatus.SKIP
        return result
    assert context.toml is not None
    toml = context.toml
    symbol = toml.get("motif",{}).get("symbol")
    name = toml.get("metadata",{}).get("name")
    sequence = toml.get("motif",{}).get("sequence")
    path = str(Path(context.path.parent.stem)/Path(context.path.stem))
    if symbol in index:
        if path != str(Path(index[symbol].path)).replace(f"{chr(92)}","/"):
            result.errors.append((error_type,f"Symbol {symbol} already assigned to {index[symbol].path.replace(f"{chr(92)}","/")}"))
    for i in index.keys():
        if name == index[i].name and symbol != index[i] and path != str(Path(index[i].path)).replace(f"{chr(92)}","/"):
            result.errors.append((error_type,f"Name {name} already assigned to {index[i].path}"))
    for i in index.keys():
        if sequence == index[i].sequence and symbol != index[i] and path != str(Path(index[i].path)).replace(f"{chr(92)}","/"):
            result.errors.append((error_type,f"Sequence in {path} is identical to {index[i].path}"))
    if len(result.errors) == 0:
        result.status = ValidationStatus.PASS
    return result


if __name__ == "__main__":
    validator()
