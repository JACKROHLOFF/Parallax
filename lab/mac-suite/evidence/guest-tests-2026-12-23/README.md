# Darling's own guest tests: the baselines

`all-official.tsv` unmodified Darling (nightly 20261221), `all-ca1all.tsv` ours after step 1 of Core Animation, both arm64 on a double-resolution screen; `all-ca1x86.tsv` ours on x86_64. Made by `tools/alltests.py`. Columns: test, result, exit code, seconds, what it said when it failed (shortened).

To compare a new build with them: copy the files to `scratch/`, then

    ONLY= ARCHS=arm64 tools/bin/python3 $T/alltests.py run NEW cocotron foundation
    tools/bin/python3 $T/alltests.py compare ca1all NEW

"only in ca1all they pass" must stay empty. Many failures are not faults: about 85 tests need a script beside them or a second program and don't build or end by themselves.
