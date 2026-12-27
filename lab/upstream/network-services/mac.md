# network-services on macOS

nw-listener passes (27.3, 26C62). The guesses, from `../../compat/asked/package-values.macos` (27.3.1, 26C91):

- A listener without a new-connection handler: state failed (3), POSIX error 22 (EINVAL), then cancelled (4), port 0. As guessed.
- A port that contradicts the local endpoint: NULL. As guessed.
- Ports "0" and "http" make a listener; "", "70000", "-1" and "nonsense" give NULL.
