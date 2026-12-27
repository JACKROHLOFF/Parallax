# The two folders that everything here needs. TREE: Darling's source as the main agents build it (parallel/tools/combined-tree.sh makes it). WORK: where the objects lie (900 MB), outside the repository.
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); export TREE=${TREE:-$HOME/darling-tree} WORK=${WORK:-$HOME/bare-work} PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$here
[[ -d $TREE/src/external/cocotron ]] || { echo "TREE=$TREE isn't Darling's source" >&2; exit 2; }; TREE=$(cd "$TREE" && pwd -P); mkdir -p "$WORK/t"; WORK=$(cd "$WORK" && pwd -P)
