# What macOS does in the test of downloads

macOS 27.3 (26C62). Full answers: `../../compat/asked/download-resume.macos`, `download-file-lifetime.macos`, `url-loading-errors.macos`, `package-values.macos`.

- With ordinary sessions every check passes but one. **"the file goes away when the handler has returned": the test is wrong.** `CFNetworkDownload_XXXXXX.tmp` in the temporary folder is still there six seconds after the handler or the delegate's method returned, for shared, default and ephemeral sessions. Only a background session's file goes at once. Removing it later is allowed by the documentation; take the check out, or make it one about background sessions.
- Order when stopping: the handler with the resume data first, then the delegate. The data is an archive; the same bytes are in the error. Without ETag and date there is none.
- A changed file: `didResumeAtOffset:` is called with 0, then the whole file comes.
- **A `data:` address with faulty base64, or without a comma, ends with `kCFErrorDomainCFNetwork` −10**, not NSURLErrorBadURL, and nothing under it. Spaces and `%0A` inside are fine, missing or superfluous `=` aren't. `base64` counts in any case, but not after `; ` with a space. Without a type: text/plain and no encoding.
