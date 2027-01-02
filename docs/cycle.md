# Can we get one action working again?

A cycle picks a missing, visible effect before a repair is attempted. It keeps the target fixed across retries. A person decides whether to keep the patch. Use a fresh folder for every experiment.

## Try it without Darling, a Mac or an agent

From the top of the repository, ask whether Clear shows the confirmation button.

```sh
python3 -m parallax cycle --reference examples/planted/0-before.jsonl \
  --recorded examples/planted/3-after.jsonl --candidate examples/planted/3-before.jsonl \
  --goal "garden=button Clear in window 'Garden': shows button Pull out in a window without a title (NSPanel)" \
  --folder garden-review
```

Read `garden-review/comparison.json`. The button appeared in 0 of 8 damaged runs and 8 of 8 clean runs. The reference is a separate set of clean recordings. We reversed the direction of the planted damage for this control. No code was repaired in this replay. Repeat with the damaged file as both sides and a different folder to see a rejection.

For launch-only records, run a cheaper first check.

```sh
python3 -m parallax cycle --recorded examples/after.jsonl --folder launch-review
```

Of the 73 apps, 36 failed every time across at least three complete runs. In `triage.json`, four missing WebKit symbols occur together in cmux and crest-browser and never in a successful launch in that recording. The programs ended differently. Check the actual failing call before investing in a fix. The other two shared groups of messages occurred in successful launches too. These signals can't establish the cause or verify a repair.

## Try a live build

Run inside a disposable VM without personal files or credentials. The explorer clicks controls, an agent can execute commands and the build runs changed code. A disposable checkout protects against accidentally editing the original. It is **not a sandbox**. Use trusted commands and applications. Logs, references and agent prompts can include application data. Keep these folders private.

1. Record at least three complete exploratory runs on a known-good layer using the same app version, language, architecture and exploration settings. A previous good build is useful for regressions. If using macOS, check that the explorer actually loaded. The explorer on a Mac is experimental.
2. Check what is missing from the current build. Apps absent from the reference act as regression checks only.
3. Give the command a local Git source tree with the submodules already populated, a build command, and either a patch or an agent. Here the paths and build command are examples to replace with the ones for your system.

```sh
python3 -m parallax run Example.app --explore --times 3 --version good \
  --layer /opt/good/bin/darling --record good.jsonl --verbose

python3 -m parallax cycle Example.app Guard.app --reference good.jsonl \
  --before /opt/current/bin/darling --folder discovery

python3 -m parallax cycle Example.app Guard.app --reference good.jsonl \
  --before /opt/current/bin/darling --folder first-try \
  --source /work/darling --patch research/patches/document-init/change.patch \
  --build /work/build-and-test-local --after '{source}/out/bin/darling'
```

Choose a patch relevant to the missing action. To test a specific effect, copy its application stem and exact text from `discovery/plan.json` into `--goal 'Example=…'`. Without a goal the command favors repeated symptoms shared by more affected apps, then shorter descriptions. A symptom is only a clue. Before launching an expensive run, check that the selected action matters.

The unchanged layer must come from the recorded source revisions. Parallax cannot verify that link. For each attempt it copies committed revisions into a disposable local Git checkout, including initialized submodules. Untracked build inputs are not copied. Keep the evidence folder outside the source and leave the source and Git object stores in place throughout.

The build command runs in that copy. It must test the change, produce a working independent candidate there and exit nonzero on failure. Use ignored directories for build products. Do not install over the reference or baseline. Verify separately that your launcher selects the new libraries. For custom commands with `{executable}` and `{environment}`, provide your own isolation. Plain Darling paths get different DPREFIX directories. The temporary tree is removed after each attempt.

Replace `--patch FILE` with `--agent '/path/to/agent'` to send an editable task on stdin. The agent runs in the copy. Return zero after editing. The next attempt starts from the original source with recent results and excerpts of previous changes. Repeating `--patch` tries independent patches in order. Set `--attempts 2` to allow a second try. The default is one. Time limits are per agent invocation, build and app run. With two apps and eight rounds one attempt can launch 6 discovery runs and 32 trial runs. There is no background service or automatic merge.

## How to read the result

- `plan.json` lists effects present in every reference run and missing from every discovery run. A window opening at launch, an error disappearing or a click merely surviving cannot win.
- Each attempt keeps a patch when available, logs, and `result.json`. A built candidate gets fresh, alternating before/after recordings. The default is eight complete runs per side per app, with a minimum of four. A missing guard, timeout or incomplete measurements prevent approval.
- The target must go from absent every time to present every time. Its control must return and the target app must stay healthy. The existing statistical judge must agree. Losing even one occurrence of a previously consistent protected fact blocks review. Check `removed_nonreference_facts` by hand. With a known-good reference, obsolete labels and UI paths that never appeared there can vanish as a result of the repair. A guard app without a reference keeps all its stable facts protected.
- Replaying saved files cannot establish their provenance or whether runs were independent. A live result still requires review of the source, unrelated tests and the actual workflow. A visible effect alone cannot prove, for example, that a saved file contains the correct data.
- Exit 0 means a plan was produced, launch triage finished, or a tested candidate reached review. Exit 1 means none reached review, 2 means no reliable target, and 3 indicates setup or input trouble.

Run `python3 -m unittest tests.test_cycle` to exercise the recorded controls and a two-attempt run with a scripted agent and application, including replay of its saved patch on a clean checkout.
