#!/bin/bash
# Build the LP problem of a scenario with two versions of the itom code and compare the results.
#
# Usage: tools/compare_builds.sh ITOM_DIR_A ITOM_DIR_B SCENARIO
#
# ITOM_DIR_A and ITOM_DIR_B are two checkouts of itom (e.g. git worktrees of two branches). Each needs
# input/SCENARIO/ with the csv files (python src/run.py -s SCENARIO -c prepare_input) and
# configs/SCENARIO_config.yaml with framework > keep_LP: True, so that problem.lp is kept.
# Runs "python src/run.py -s SCENARIO -c build_lp" in each directory (one after the other), then compares
# output/SCENARIO/problem.lp and variables.txt byte by byte and, if problem.lp differs, semantically with
# tools/lp_equivalence.py (from ITOM_DIR_B).
# The Python interpreter can be set with PYTHON (default: python3). Exit code 0 if the LP problems are
# equivalent.
set -u
if [ $# -ne 3 ]; then
	sed -n '2,13p' "$0"; exit 2
fi
A=$(cd "$1" && pwd); B=$(cd "$2" && pwd); SCEN=$3
PY=${PYTHON:-python3}

for D in "$A" "$B"; do
	echo "=== build_lp in $D"
	( cd "$D" && /usr/bin/time -p "$PY" src/run.py -s "$SCEN" -c build_lp ) > "$D/output/build_lp_$SCEN.log" 2>&1 \
		|| { echo "build failed, see $D/output/build_lp_$SCEN.log"; exit 1; }
	grep -E "Time to build model|^real" "$D/output/build_lp_$SCEN.log"
done

LA=$A/output/$SCEN/problem.lp; LB=$B/output/$SCEN/problem.lp
for F in problem.lp variables.txt; do
	if cmp -s "$A/output/$SCEN/$F" "$B/output/$SCEN/$F"; then echo "$F: byte-identical"; else echo "$F: different"; fi
done
if cmp -s "$LA" "$LB"; then
	exit 0
fi
"$PY" "$B/tools/lp_equivalence.py" "$LA" "$LB" --blocks "$B/output/$SCEN/constraints_overview.txt"
