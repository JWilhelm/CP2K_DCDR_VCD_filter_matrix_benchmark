#!/bin/bash
# All inputs with both builds on 1, 2 and 4 MPI ranks, at most 8 processes at the same time.
# Usage: run_all.sh <folder of the build with the change> <folder of the build of the current CP2K master>
cd $(dirname $0)
for ranks in 1 2 4; do
  ./run_set.sh patched $1 $ranks $((8/ranks))
  ./run_set.sh current $2 $ranks $((8/ranks))
done
