What earlier failures of other programs taught. No lesson says what the cause is here; each says what such a picture has meant, where the cause lay then, and how to tell.

**It ends, and the last words name a method that "isn't there" (unrecognized selector).**
- The class really lacks it. Look first whether the class, or one above it, has the thing under another name or keeps its value already; then the method is a few lines on what is there. If it is a private method that widely used open-source code sends, that code says what it expects back.
- The object is not what the program thinks: an object that was given back too early, and its place taken by another. Then the class in the message makes no sense for the method. Look for who gave it back, not for the method.
- The receiver is one of the system's own special kinds (a block, a placeholder, a value packed into a pointer, a bridged CoreFoundation object). On macOS these answer more messages than their headers say, because they stand at the top of real class trees.

**It ends in release, objc_msgSend or a read near address 0.**
- Somebody gave an object back once too often, or one too few keeps it. Containers, delegates, menus and windows that change while their own action runs are the usual places: the system has to hold what it will still speak to until its last notification is out.
- An initialiser gave back another object than the one it was called on, and the caller went on with the old one.
- A dealloc relies on something that only init sets; objects whose init refused are deallocated too.
- A name was looked up and not found (dlsym, a class, a service, a file), the program didn't check, and used nil. The crash is one step behind the real question. "There is no such thing" is the quietest wrong answer.

**An exception ends it.**
- Darling raises where macOS allows the value: nil where the header says nullable, a set or index that is empty, a session that isn't the last one. Whether macOS raises is told by the header's nullability and the documentation. Where it doesn't, the rule is what the method then does, not that the exception is swallowed.
- The exception is right and somebody before gave a wrong object or a count of -1: a list that didn't hear of its own change, a lookup that found nothing. Go to who made the value.
- Frameworks in other languages let no exception through their event loop. There a harmless one ends the program.

**It ends by itself with a code, or lives and shows nothing, and says little.**
- It believes that another copy runs, that it isn't allowed, or that a file or service is missing. Darling often says so itself in one line ("Unimplemented syscall", "Stub called", "can't find"). A missing system call or shared memory made a program end with code 0.
- A helper process, a file address where a path was expected, a library that is years older than macOS's (its version and build options are part of what programs rely on).
- One thread waits for another that waits for the first: drawing threads that need the main thread to show a picture, a lock held during a call back.

**It runs, and something doesn't come or comes wrong.**
- Observers aren't told. A value changed by another way than its setter, a collection changed in place, a notification sent before the state is set.
- A delegate gets a flag or an order that macOS never gives. What the system says to the program matters as much as what it answers.
- A value lost on the way through a nib, an archive or a storyboard (identifier, label, title): written or read under another key, or overwritten afterwards by Darling's own.
- Two ways to the same thing differ (a layer that draws itself and one that is given a picture, a cell and its view). The one that is right shows the rule for the other.

**About the repair.**
- The place where it hurts was the place of the cause in about half of the cases. In the others it lay in who called, who made the value, or a layer below (the loader, the runtime, the kernel's side).
- What a reader takes for granted because one writer always did it that way (a table that is sorted, a pointer that is aligned, a list that is never empty) breaks with files and code made by other tools.
- An answer can be right and the object ruined: after a change, the other methods of the same object have to work on what was left there. A collection that Darling's own code changes later has to stay changeable.
- Generated code may define the same method again. If the source has a real one, the generated one gives way by itself.
- Methods come in families: getter and setter, plain and `…ForKey:`, the class and its parent, the nib and the archive. The same gap is usually in all of them. Repair the family when the rule is the same.
