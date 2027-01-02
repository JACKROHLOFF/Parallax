p='src/startup/mldr/mldr.c'; s=open(p).read()
a="\t__mldr_main_stack_top = (void*)mldr_load_results.stack_top;\n\n"
assert s.count(a)==1; s=s.replace(a,"")
b="	// The personality is inherited across fork and exec, so drop whatever the\n"
e=s.index("static void setup_space(struct load_results* lr, bool is_64_bit) {"); end=min(i for i in (s.find("\n}\n",e),s.find("\n};\n",e)) if i>0)
s=s[:end]+"\n\n	// The end of the stack's mapping, as XNU reports it (main_stack=, KERN_USRSTACK): aligned to a page and above the\n	// strings. What is left of it once the strings are on it is neither, and mprotect refuses guard pages counted from there.\n	__mldr_main_stack_top = (void*)lr->stack_top;"+s[end:]
open(p,'w').write(s)
s=open(p).read()
a="#if DARLING_EMU_GUEST_ARM64\n	if (lr->emulated_arm64) {\n		// The host cannot grow a stack on a Dynarmic memory callback:"
assert s.count(a)==1
s=s.replace(a,"""	if (is_64_bit) {
		// XNU maps the main thread's whole stack at once, and programs count on it: a Java runtime protects the lowest
		// pages of it, which mprotect refuses where nothing is mapped. Linux commits the pages when they are used.
		const unsigned long max_stack = 8UL * 1024 * 1024; // DFLSSIZ
		size = (limit.rlim_cur == RLIM_INFINITY || limit.rlim_cur > max_stack) ? max_stack : limit.rlim_cur;
		size = PAGE_ALIGN(size);
	}

"""+a); open(p,'w').write(s)
