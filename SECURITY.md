# Security

**Parallax is no sandbox, and neither is Darling.** A macOS program under Darling reaches your files and your network. Parallax starts the applications that you name, and presses everything it finds in them.

- Run applications in a virtual machine or a container, as a user without anything to lose. That goes for applications you trust too: the explorer presses "Delete" and "Send" like any other button.
- On a Mac, use a separate user account.
- The explorer keeps an application from opening links and other applications through `NSWorkspace`, and from quitting. That is for clean measurements and is not a protection.
- **Recordings and logs can hold private data.** They contain the text of windows, menus and tables, and paths with user names. Password fields are left out, but nothing else is. Read a file before you share it.
- `parallax repair` starts the agent and the build command that you give it with your rights. Its screen for cheating is a list of patterns, and it protects nothing. Read a change before you use it.

If you find a way in which Parallax itself does harm, for example with a prepared application bundle that `survey` only reads, please report it through GitHub's private vulnerability reporting ("Report a vulnerability" under the Security tab). There is no reward and no guaranteed time, but an answer.
