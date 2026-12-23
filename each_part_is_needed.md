New regtest `QS/regtest-dcdr/h2_dimer_aat_filter.inp` (copy in `regtest/`) (two H₂ molecules, `EPS_FILTER_MATRIX 1.0E-5`, `&VCD`, 2 MPI ranks), compared value: fourth number of the line `NVP |   1  2`

| build | result |
|---|---|
| with the change, two runs | 0.184160, 0.184160 |
| with the change, filter off | 0.184160 |
| current CP2K master, filter off | 0.184160 |
| current CP2K master | stops in `task_list_methods.F:2497` |
| without the blocks of `matrix_s1(1)` | stops in `task_list_methods.F:2497` |
| without the blocks of `matrix_rvxc` | stops in `task_list_methods.F:2497` |
| without the blocks of `v_ao` | stops in `task_list_methods.F:2497` |
| with `CPASSERT(found)` in `hr_mult_by_delta_1d` | stops in `qs_dcdr_ao.F:701` |
