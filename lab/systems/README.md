# The machines

`parallax system` calls a machine with a folder. These are the smallest ones that work.

- `over-ssh HOST FOLDER`: a Mac, or a virtual one, that you can throw away. In `machines.json`: `"macos": "lab/systems/over-ssh me@mac"`.
- `in-container FOLDER DARLING`: a Darling on this Linux computer, started fresh in a container without network for every call. It needs podman and an image with what Darling needs
  (`PARALLAX_IMAGE`, default `localhost/darling-test`).

A session for `parallax twin` is a folder of `state*/NAME.json`. `parallax/inside/state.m` writes them from inside the app: load it with `DYLD_INSERT_LIBRARIES`, set `STATE_DIR`, and create a file
`ask-NAME` there after each step of the task. On macOS the app has to be signed again ad hoc for that, without its hardened runtime. The steps themselves are real key presses and clicks.
