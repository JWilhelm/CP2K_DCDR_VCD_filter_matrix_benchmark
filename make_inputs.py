#!/usr/bin/env python3
"""Write the inputs of the test set into inputs/ (fixed before the first run).
Four systems: two H2O molecules 7 Angstrom apart, two chiral H2O2 molecules 7 Angstrom apart, hexane C6H14 and liquid water
(32 H2O, periodic, geometry of benchmarks/QS/H2O-32.inp of CP2K).
Properties: &DCDR (nuclear derivatives of the dipole moment) and &VCD (vibrational circular dichroism).
EPS_FILTER_MATRIX: unset, 1.0E-12, 1.0E-10, 1.0E-8, 1.0E-6, 1.0E-5."""
import math, os

FILTERS = {"unset": None, "1e-12": "1.0E-12", "1e-10": "1.0E-10", "1e-8": "1.0E-8", "1e-6": "1.0E-6", "1e-5": "1.0E-5"}


def shifted(atoms, x):
    return [(e, p[0] + x, p[1], p[2]) for e, *p in atoms]


water = [("O", 0.0, 0.0, 0.0), ("H", 0.0, 0.769665, -0.591648), ("H", 0.0, -0.769665, -0.591648)]


def hydrogen_peroxide():
    """O-O 1.452, O-H 0.965 Angstrom, angle O-O-H 100 degrees, dihedral angle 112 degrees"""
    angle, half_dihedral = math.radians(100.0), math.radians(56.0)
    y, z = 0.965*math.sin(angle)*math.cos(half_dihedral), 0.965*math.sin(angle)*math.sin(half_dihedral)
    x = 0.726 - 0.965*math.cos(math.pi - angle)*-1.0
    return [("O", -0.726, 0.0, 0.0), ("O", 0.726, 0.0, 0.0), ("H", -x, y, -z), ("H", x, y, z)]


def hexane():
    """all-trans chain along x: C-C 1.53, C-H 1.09 Angstrom, tetrahedral angles"""
    half = math.radians(109.4712/2)
    dx, dz, hy, hz = 1.53*math.sin(half), 0.5*1.53*math.cos(half), 1.09*math.sin(half), 1.09*math.cos(half)
    atoms = []
    for i in range(6):
        sign = 1 if i % 2 == 0 else -1
        x, z = (i - 2.5)*dx, sign*dz
        atoms += [("C", x, 0.0, z), ("H", x, hy, z + sign*hz), ("H", x, -hy, z + sign*hz)]
        if i in (0, 5):
            outward = -1 if i == 0 else 1
            atoms.append(("H", x + outward*1.09*math.sin(half), 0.0, z - sign*1.09*math.cos(half)))
    return atoms


here = os.path.dirname(os.path.abspath(__file__))
liquid = [(w[0], *map(float, w[1:4])) for w in map(str.split, open(os.path.join(here, "water_32.xyz_lines")))]
# name: atoms, cell in Angstrom, periodic, basis set, unrestricted Kohn-Sham, lines in &DCDR or &VCD
water_dimer, peroxide_dimer = water + shifted(water, 7.0), hydrogen_peroxide() + shifted(hydrogen_peroxide(), 7.0)
cases = {
    "two_water_dcdr": ("DCDR", water_dimer, (14.0, 7.0, 7.0), "NONE", "DZVP-GTH", False, []),
    "two_water_dcdr_uks": ("DCDR", water_dimer, (14.0, 7.0, 7.0), "NONE", "DZVP-GTH", True, []),
    "two_water_dcdr_z_matrix": ("DCDR", water_dimer, (14.0, 7.0, 7.0), "NONE", "DZVP-GTH", False, ["Z_MATRIX_METHOD T"]),
    "two_water_vcd": ("VCD", water_dimer, (14.0, 7.0, 7.0), "NONE", "DZVP-GTH", False, []),
    "two_peroxide_dcdr": ("DCDR", peroxide_dimer, (16.0, 7.0, 7.0), "NONE", "DZVP-GTH", False, []),
    "two_peroxide_vcd": ("VCD", peroxide_dimer, (16.0, 7.0, 7.0), "NONE", "DZVP-GTH", False, []),
    "hexane_dcdr": ("DCDR", hexane(), (15.0, 8.0, 8.0), "NONE", "DZVP-GTH", False, []),
    "hexane_vcd": ("VCD", hexane(), (15.0, 8.0, 8.0), "NONE", "DZVP-GTH", False, []),
    "liquid_water_dcdr": ("DCDR", liquid, (9.8528, 9.8528, 9.8528), "XYZ", "SZV-GTH", False, ["LIST_OF_ATOMS 1 2 3"]),
}
if __name__ == "__main__":
    os.makedirs(os.path.join(here, "inputs"), exist_ok=True)
    for name, (section, atoms, cell, periodic, basis, uks, lines) in cases.items():
        for tag, value in FILTERS.items():
            qs = "" if value is None else f"\n      EPS_FILTER_MATRIX {value}"
            extra = "".join(f"\n        {line}" for line in lines)
            printed = "APT" if section == "DCDR" else "VCD"
            coord = "\n".join("      %s %12.6f %12.6f %12.6f" % atom for atom in atoms)
            open(os.path.join(here, "inputs", f"{name}_filter_{tag}.inp"), "w").write(f"""&GLOBAL
  PRINT_LEVEL MEDIUM
  PROJECT {name}_filter_{tag}
  RUN_TYPE ENERGY
&END GLOBAL
&FORCE_EVAL
  METHOD Quickstep
  &DFT
    BASIS_SET_FILE_NAME GTH_BASIS_SETS
    POTENTIAL_FILE_NAME POTENTIAL
    UKS {'T' if uks else 'F'}
    &MGRID
      CUTOFF 200
    &END MGRID
    &POISSON
      PERIODIC {periodic}
      POISSON_SOLVER {'PERIODIC' if periodic == 'XYZ' else 'ANALYTIC'}
    &END POISSON
    &PRINT
      &MOMENTS
        PERIODIC {'T' if periodic == 'XYZ' else 'F'}
      &END MOMENTS
    &END PRINT
    &QS
      EPS_DEFAULT 1.0E-14{qs}
      METHOD GPW
    &END QS
    &SCF
      EPS_SCF 1.0E-7
      MAX_SCF 100
      SCF_GUESS ATOMIC
      &OT
        PRECONDITIONER FULL_SINGLE_INVERSE
      &END OT
    &END SCF
    &XC
      &XC_FUNCTIONAL PADE
      &END XC_FUNCTIONAL
    &END XC
  &END DFT
  &PROPERTIES
    &LINRES
      EPS 1.0E-7
      MAX_ITER 100
      PRECONDITIONER FULL_SINGLE_INVERSE
      &{section}{extra}
        &PRINT
          &{printed}
            FILENAME __STD_OUT__
          &END {printed}
        &END PRINT
      &END {section}
    &END LINRES
  &END PROPERTIES
  &SUBSYS
    &CELL
      ABC [angstrom] {cell[0]} {cell[1]} {cell[2]}
      PERIODIC {periodic}
    &END CELL
    &COORD
{coord}
    &END COORD
    &KIND DEFAULT
      BASIS_SET {basis}
      POTENTIAL GTH-PADE
    &END KIND
  &END SUBSYS
&END FORCE_EVAL
""")
    print(len(cases)*len(FILTERS), "inputs")
