# For agents

- **Improving a part of Darling?** Follow [docs/systems.md](docs/systems.md). Look into [systems/](systems) first: the rules may be there already, recorded and proven.
- Start from a real task that fails in an app, and repair the **first** difference from macOS. Don't add single methods because they are missing.
- macOS is the reference. Darling's own tests, counts of running apps and a model's opinion are not.
- A crash, lost or misplaced data, or a step of a task that can't be done is a failure, whatever a share says.
- Never fake a result, recognise an app, or disassemble Apple's code. Run downloaded apps only in a container or virtual machine without network.
- Don't open `farm/reference/BLIND` or look at why a sealed app fails. Report totals.
- Nothing goes to Darling's maintainers and nothing is merged without the owner.
- `python3 -m unittest discover tests` has to pass.
