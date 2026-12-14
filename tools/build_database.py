#!/usr/bin/env python3
"""Build a fixed-valence subset of the pinned MINTEQ v4 PHREEQC database."""

import argparse
import ctypes
import hashlib
import math
import os
import re
import sys
import tempfile
from collections import Counter
from itertools import combinations_with_replacement
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from chemistry.phases import PHASES  # noqa: E402
from chemistry.stocks import STOCK_MAP  # noqa: E402

NATIVE = ROOT / "chemistry" / "native"
SOURCE = NATIVE / "minteq.v4.dat"
OUTPUT = NATIVE / "aqueous.dat"
SHA = "4a48bf5c357b3da3084606a5e322426c3ab1e969dd1c86f9c62a3a7995836ca3"
HEADER = """# MODIFIED DATABASE. This is a Chemistry Helper derivative of minteq.v4.dat.
# Author of modifications: Chemistry Helper contributors
# Date of modifications: 2026-12-13
# Source: IPhreeqc 3.9.0-17591, database/minteq.v4.dat, distributed by USGS.
# Changes: limit the aqueous system to the stock catalog and selected phases;
# remove surfaces and solute redox reactions; keep the H/O water system;
# make Fer (Fe II) and Amm (N -III) independent of Fe (III) and N (V);
# restrict Co, Cu and Mn to II, S to VI and inorganic C to IV.
# Retain the source constants of the selected equilibria and ionic parameters.
# Rebuild with tools/build_database.py. Original distribution terms and disclaimer:
# chemistry/native/NOTICE (in this directory). No endorsement by USGS is implied.
"""
RENAME = {
    "Fe(2)": "Fer",
    "Fe(3)": "Fe",
    "N(-3)": "Amm",
    "N(5)": "N",
    "C(4)": "C",
    "S(6)": "S",
    "Co(2)": "Co",
    "Cu(2)": "Cu",
    "Mn(2)": "Mn",
}
SPECIAL = {"Alkalinity", "E", "H", "H(0)", "H(1)", "O", "O(-2)", "O(0)"}
WATER = {"e- = e-", "2 H2O = O2 + 4 H+ + 4 e-", "2 H+ + 2 e- = H2"}
PROMOTE = {"Fe+2", "NH4+", "Co+2", "Mn+2"}


def master_table(rows):
    entries = {
        row.split()[0]: row.split() for row in rows if row.strip() and not row.strip().startswith("#")
    }
    requested = sorted({key for s in STOCK_MAP.values() for key in s.components})
    result = [" ".join(row) for key, row in entries.items() if key in SPECIAL]
    allowed = {"H+", "H2O"}
    labels = set()
    for key in requested:
        _, ion, alkalinity, formula, *_ = entries[key]
        parent = key.partition("(")[0]
        name = RENAME.get(key, key)
        if name in labels:
            raise ValueError(f"Nonunique component: {name}")
        labels.add(name)
        allowed.add(ion)
        if parent != name:
            ion = ion.replace(parent, name)
            formula = formula.replace(parent, name)
        result.append(f"{name} {ion} {alkalinity} {formula} {entries[parent][4]}")
    return result, allowed


def blocks(lines):
    """Split the unindented record headers and indented parameter lines."""
    block = []
    for line in lines:
        if not line.strip() or line.strip() in {"SOLUTION_SPECIES", "PHASES"}:
            continue
        if not line[0].isspace() and not line.startswith("#"):
            if block:
                yield block
            block = []
        if not line.startswith("#"):
            block.append(line.rstrip())
    if block:
        yield block


def rename_species(equation):
    tokens = equation.split()
    if "Fe+2" in tokens:
        if "Fe+3" in tokens:
            raise ValueError(f"Mixed-valence equation: {equation}")
        equation = equation.replace("Fe", "Fer")
    return re.sub(r"NH(?=[34])", "AmmH", equation)


def aqueous_records(lines, allowed):
    records, identities = [], set()
    for block in blocks(lines):
        equation = block[0].strip()
        left, right = equation.split(" = ")
        product = right.split()[0]
        if "e-" in equation.split() and equation not in WATER:
            if product in PROMOTE:
                # Promote an ion whose original definition required an electron.
                # Preserve its original ion-size parameters but no redox constant.
                params = [row for row in block[1:] if row.strip().startswith("-gamma")]
                records.append([rename_species(f"{product} = {product}"), "          log_k 0", *params])
                identities.add(product)
            continue
        # The pinned source writes every selected LHS in free master species.
        reactants = {s for s in left.split() if s != "+" and not s.replace(".", "").isdigit()}
        if equation not in WATER and not reactants <= allowed:
            continue
        if any(s.strip().startswith("-no_check") for s in block):
            raise ValueError(f"Unchecked equation: {equation}")
        if left == right:
            identities.add(left)
        records.append([rename_species(equation), *block[1:]])
    if identities != allowed | {"e-"}:
        raise ValueError(f"Master mismatch: {identities ^ (allowed | {'e-'})}")
    return records


def phase_records(lines):
    by_name = {b[0].strip(): b for b in blocks(lines)}
    solids = [(p.name, p.formula) for p in PHASES]
    for name, formula in solids + [("CO2(g)", "CO2")]:
        title, eq, *params = by_name[name]
        if eq.split()[0] != formula or "e-" in eq.split():
            raise ValueError(f"Unexpected phase stoichiometry: {name}")
        yield [title, rename_species(eq), *params]


def build():
    source = SOURCE.read_bytes()
    if hashlib.sha256(source).hexdigest() != SHA:
        raise ValueError("Unexpected minteq.v4.dat revision. Review the input before rebuilding.")
    lines = source.decode("ascii").splitlines()
    start = lines.index("SOLUTION_MASTER_SPECIES") + 1
    aq = lines.index("SOLUTION_SPECIES")
    phases = lines.index("PHASES")
    end = lines.index("SURFACE_MASTER_SPECIES")
    table, allowed = master_table(lines[start:aq])
    records = aqueous_records(lines[aq:phases], allowed)
    selected = list(phase_records(lines[phases:end]))
    output = [HEADER, "SOLUTION_MASTER_SPECIES", *table, "", "SOLUTION_SPECIES"]
    for entry in records:
        output.extend(entry)
    output.extend(["", "PHASES"])
    for entry in selected:
        output.extend(entry)
    output.extend(["", "END", ""])
    print(f"{len(allowed) - 2} stock components, {len(records)} aqueous records, {len(selected)} phases")
    return "\n".join(output).encode("ascii")


def _engine():
    """Open the package library for an explicitly requested integration check."""
    binary = NATIVE / "libiphreeqc-3.9.0.so"
    from chemistry.worker import ENGINE_SHA256

    with binary.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != ENGINE_SHA256:
            raise RuntimeError("Engine checksum mismatch")
    lib = ctypes.CDLL(os.fspath(binary))
    ip, text = ctypes.c_int, ctypes.c_char_p
    for name, args in {
        "CreateIPhreeqc": [],
        "DestroyIPhreeqc": [ip],
        "LoadDatabase": [ip, text],
        "SetSelectedOutputFileOn": [ip, ip],
        "SetSelectedOutputStringOn": [ip, ip],
        "RunString": [ip, text],
        "GetErrorString": [ip],
        "GetWarningString": [ip],
        "GetSelectedOutputString": [ip],
    }.items():
        fn = getattr(lib, name)
        fn.argtypes = args
        fn.restype = text if name.startswith("Get") else ip
    return lib


def verify():
    """Compare single-phase speciation and exercise each selected phase separately."""
    lib = _engine()
    instances = []

    def load(path):
        instance = lib.CreateIPhreeqc()
        if instance < 0:
            raise RuntimeError("Cannot create IPhreeqc instance")
        instances.append(instance)
        if lib.LoadDatabase(instance, os.fsencode(path)) or lib.GetWarningString(instance):
            raise RuntimeError(lib.GetErrorString(instance), lib.GetWarningString(instance))
        lib.SetSelectedOutputFileOn(instance, 0)
        lib.SetSelectedOutputStringOn(instance, 1)
        return instance

    def run(idx, values, fields="", phases=""):
        rows = [f"{RENAME.get(k, k) if idx == custom else k} {v:.14g}" for k, v in values.items() if v]
        commands = [
            "SELECTED_OUTPUT",
            "-reset false",
            "-high_precision true",
            "-pH true",
            "-ionic_strength true",
            "-charge_balance true",
            fields,
            "SOLUTION 1",
            "temp 25",
            "pH 7 charge",
            "pe 4",
            "units mol/kgw",
            *rows,
            phases,
            "END",
            "",
        ]
        if lib.RunString(idx, "\n".join(commands).encode("ascii")) or lib.GetWarningString(idx):
            raise RuntimeError(values, lib.GetErrorString(idx), lib.GetWarningString(idx))
        lines = lib.GetSelectedOutputString(idx).decode("ascii").splitlines()
        result = dict(zip(lines[0].split(), map(float, lines[-1].split()), strict=True))
        if not all(map(math.isfinite, result.values())) or abs(result["charge"]) > 1e-10:
            raise ValueError(f"Unbalanced or invalid result: {result}")
        return result

    delta = {"pH": 0.0, "mu": 0.0}

    def compare(values):
        old, new = run(original, values), run(custom, values)
        for k in delta:
            delta[k] = max(delta[k], abs(old[k] - new[k]))
            if delta[k] > 1e-8:
                raise ValueError(f"Mismatch in {k}: {old} vs. {new}")

    try:
        original, custom = load(SOURCE), load(OUTPUT)
        profiles = set()
        for stock in STOCK_MAP.values():
            profiles.add(tuple(sorted(stock.components.items())))
            for c in (1e-5, 0.001, 0.01):
                compare({k: n * c for k, n in stock.components.items()})
        print(f"Verified {3 * len(STOCK_MAP)} single solutions")
        count = 0
        for a, b in combinations_with_replacement(sorted(profiles), 2):
            composition = Counter(dict(a)) + Counter(dict(b))
            compare({k: n * 0.0005 for k, n in composition.items()})
            count += 1
        print(f"Verified {count} analytical pairs, peak differences: {delta}")

        # The nominal chloride/sodium balances are synthetic test cases, not samples.
        charges = {"Fe(3)": 3, "Al": 3, "Ag": 1, "C(4)": -2, "S(6)": -2, "P": -2}
        peak_si = 0.0
        for c in (0.001, 0.01):
            for p in PHASES:
                values = {k: c for k in p.components}
                counterions = [charges.get(k, 2) * c for k in p.components]
                values["Na"] = -sum(v for v in counterions if v < 0)
                values["Cl"] = sum(v for v in counterions if v > 0)
                if len(p.components) == 1:
                    values["Na"] += 0.003
                tag, fields = "si_" + p.name, "-si " + p.name
                old = run(original, values, fields)[tag]
                new = run(custom, values, fields)[tag]
                peak_si = max(peak_si, abs(old - new))
                if peak_si > 1e-8 or min(old, new) < -900:
                    raise ValueError(f"Missing or mismatched saturation index: {p.name}")
                result = run(
                    custom,
                    values,
                    fields + "\n-equilibrium_phases " + p.name,
                    "EQUILIBRIUM_PHASES 1\n" + p.name + " 0 0",
                )
                if result[tag] > 1e-6 or (result[p.name] > 1e-14 and abs(result[tag]) > 1e-6):
                    raise ValueError(f"Failed phase equilibrium: {p.name}")
        print(f"Verified {2 * len(PHASES)} phase cases, peak SI difference: {peak_si}")
        gas = run(custom, {"C(4)": 0.001}, "-si CO2(g)", "EQUILIBRIUM_PHASES 1\nCO2(g) -3.4 0")
        if abs(gas["si_CO2(g)"] + 3.4) > 1e-8:
            raise ValueError("CO2(g) equilibrium failed")
        fields = "-totals Fer Fe Amm N"
        iron = run(custom, {"Fe(2)": 0.001, "N(5)": 0.002}, fields, "EQUILIBRIUM_PHASES 1\nFe(OH)2 0 0")
        ammonia = run(custom, {"N(-3)": 0.001}, fields)
        if (
            abs(iron["Fer"] - 0.001) > 1e-10
            or abs(iron["N"] - 0.002) > 1e-10
            or iron["Amm"]
            or iron["Fe"]
            or ammonia["N"]
            or abs(ammonia["Amm"] - 0.001) > 1e-10
            or abs(ammonia["pH"] - 10.0913012) > 1e-6
        ):
            raise ValueError("Unexpected Fe or N partition")
        print("Verified CO2(g), Fe(II) with nitrate, and aqueous ammonia")
    finally:
        for idx in instances:
            lib.DestroyIPhreeqc(idx)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare generated bytes without writing")
    parser.add_argument("--verify", action="store_true", help="Check bytes and run IPhreeqc regressions")
    args = parser.parse_args()
    data = build()
    if args.check or args.verify:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != data:
            sys.exit("The generated database is missing or stale.")
    else:
        pending = None
        try:
            with tempfile.NamedTemporaryFile(dir=NATIVE, delete=False) as handle:
                pending = Path(handle.name)
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            pending.chmod(0o644)
            pending.replace(OUTPUT)
        finally:
            if pending is not None:
                pending.unlink(missing_ok=True)
    print(f"{hashlib.sha256(data).hexdigest()}  {OUTPUT.name}")
    if args.verify:
        verify()


if __name__ == "__main__":
    main()
