#!/bin/bash
# Run all inputs (or those matching a pattern) with one CP2K build.
# Usage: run_set.sh <tag> <folder with cp2k.psmp and libcp2k.so> <MPI ranks> <concurrent runs> [pattern]
# Output: outputs/<tag>/<project>_n<ranks>.out, abort message in .stdout, exit code and seconds in outputs/<tag>/runs.log
tag=$1; bindir=$(realpath $2); ranks=$3; concurrent=$4; pattern=${5:-}
source /etc/profile >/dev/null 2>&1
module load chem CP2K/2026.2-foss-2025b-cpu >/dev/null 2>&1
export LD_LIBRARY_PATH=$bindir:$LD_LIBRARY_PATH
export CP2K_DATA_DIR=${CP2K_DATA_DIR:?set CP2K_DATA_DIR to the data folder of the CP2K source tree}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMPI_MCA_pml=ob1 OMPI_MCA_btl=self,sm
here=$(cd $(dirname $0) && pwd); out=$here/outputs/$tag; mkdir -p $out
run_one() {
  project=$(basename $1 .inp)_n$3; work=$4/work_$project
  [ -s $4/$project.out ] && return
  mkdir -p $work; cd $work; cp $1 .; begin=$(date +%s)
  nice -n 10 mpirun --bind-to none -n $3 $2/cp2k.psmp -i $(basename $1) -o run.out > run.stdout 2>&1
  code=$?; cp run.stdout $4/$project.stdout; cp run.out $4/$project.out
  echo $project exit $code seconds $(( $(date +%s) - begin )) >> $4/runs.log
  cd $4; rm -rf $work
}
export -f run_one
ls $here/inputs/*${pattern}*.inp | xargs -P $concurrent -I{} bash -c "run_one {} $bindir $ranks $out"
echo SET_DONE $tag n$ranks $pattern $(date) >> $out/runs.log
