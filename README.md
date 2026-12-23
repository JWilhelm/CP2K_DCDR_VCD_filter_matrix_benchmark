# CP2K: `&DCDR` and `&VCD` with `EPS_FILTER_MATRIX`

## What is wrong

`&QS EPS_FILTER_MATRIX` (default 0) removes from the overlap and the Kohn-Sham matrix every block of an atom pair with only small elements. `&DCDR` (nuclear derivatives of the dipole moment, atomic polar tensors) and `&VCD` (vibrational circular dichroism) create their integral matrices as copies of these matrices, but compute the integrals for all atom pairs of the neighbor list. The first pair without a block stops the run with `CPASSERT failed` in `qs_dcdr_ao.F:701`, `qs_vcd_ao.F:1291` or `task_list_methods.F:2497`.

We found no user report of this problem. It was found in a test of pull request cp2k/cp2k#7271, which corrected the same error for the moments (issue cp2k/cp2k#2794).

## The change (`fix.diff`)

The missing blocks of the neighbor list are added to the copies with `cp_dbcsr_alloc_block_from_nbl`, as in cp2k/cp2k#7271, in three places:

| file, routine | matrix | used for |
|---|---|---|
| `qs_dcdr_utils.F`, `dcdr_env_init` | `matrix_s1(1)`; the other matrices of `&DCDR` and `matrix_dcom` of `&VCD` are copies of it | potential integrals, commutator with the nonlocal pseudopotential |
| `qs_vcd_ao.F`, `build_vhxc_matrices` | `matrix_rvxc` | integrals of r times the potential |
| `qs_kpp1_env_methods.F`, `kpp1_check_i_alloc` | `v_ao` | response potential of the linear-response solver |

`hr_mult_by_delta_1d` (`qs_dcdr_ao.F`) only sets blocks to zero and now skips removed blocks.

Each part is needed: the new regtest `h2_dimer_aat_filter.inp` stops when any one of the four is taken out (table in `each_part_is_needed.md`). Adding the blocks also to the response density matrix (`p1` in `qs_linres_methods.F`) was tested and left out: for all nine cases of the test set at 1.0E-5 it changes no printed number by more than 1·10⁻⁶ atomic units (`response_density_matrix_blocks.md`).

## Test set (fixed before the runs, `make_inputs.py`)

PADE functional, GTH pseudopotentials, `CUTOFF 200`, `EPS_DEFAULT 1.0E-14`, `EPS_SCF 1.0E-7`, `LINRES EPS 1.0E-7`, `RUN_TYPE ENERGY`.

| name | system | property |
|---|---|---|
| `two_water_dcdr`, `_uks`, `_z_matrix` | two H₂O 7 Å apart, not periodic, DZVP-GTH | `&DCDR`; also with unrestricted Kohn-Sham and with `Z_MATRIX_METHOD` |
| `two_water_vcd` | the same | `&VCD` |
| `two_peroxide_dcdr`, `two_peroxide_vcd` | two H₂O₂ (chiral) 7 Å apart, not periodic, DZVP-GTH | `&DCDR`, `&VCD` |
| `hexane_dcdr`, `hexane_vcd` | C₆H₁₄, not periodic, DZVP-GTH | `&DCDR`, `&VCD` |
| `liquid_water_dcdr` | 32 H₂O, periodic, cubic cell 9.8528 Å (coordinates of `benchmarks/QS/H2O-32.inp`), SZV-GTH | `&DCDR` for three atoms |

Each with `EPS_FILTER_MATRIX` not set, 1.0E-12, 1.0E-10, 1.0E-8, 1.0E-6, 1.0E-5 and on 1, 2 and 4 MPI ranks: 162 runs per build, of which 135 with the filter. Every run is compared with the run of the same build and number of ranks without the filter; the deviation is the largest difference of all printed tensor elements (six decimals, atomic units).

The first version of the inputs lacked `&PRINT &MOMENTS`, which `&DCDR` and `&VCD` need (they stop without it, also without the filter); the inputs were corrected and all runs repeated.

## Results

| | the current CP2K master | with `fix.diff` |
|---|---|---|
| runs with the filter that finish | 12 of 135 | 135 of 135 |
| runs without the filter that finish | 27 of 27 | 27 of 27, all printed tensor elements identical to the current CP2K master |

The 12 runs that finish with the current CP2K master are the four cases with two water molecules at 1.0E-12. The other 123 stop in `qs_dcdr_ao.F:701` (96), `task_list_methods.F:2497` (20) and `qs_vcd_ao.F:1291` (7).

Largest deviation of any printed tensor element from the run without the filter (atomic units), with `fix.diff`, all cases and numbers of ranks:

| `EPS_FILTER_MATRIX` | 1.0E-12 | 1.0E-10 | 1.0E-8 | 1.0E-6 | 1.0E-5 |
|---|---|---|---|---|---|
| largest deviation | 0.000000 | 0.000005 | 0.000008 | 0.000025 | 0.000083 |

All cases: `table_all_cases.md`.

Not covered: forces (`RUN_TYPE ENERGY_FORCE`) stop with the filter at another copy of the filtered overlap matrix (energy-weighted density matrix); hybrid functionals with ADMM have a filtered auxiliary overlap matrix of their own.

## Files

- `make_inputs.py`, `water_32.xyz_lines`: writes `inputs/`
- `run_set.sh`, `run_all.sh`: run the set (Slurm is not needed); `make_table.py`: writes `table_all_cases.md`
- `outputs/current`: the current CP2K master (commit 1f7d6e9d0e, 22 Dec 2026); `outputs/patched`: the same with `fix.diff`
- `neutral_paths.py`: replaces account name and scratch path in the outputs
