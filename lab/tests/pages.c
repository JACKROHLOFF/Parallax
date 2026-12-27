// pages: memory is mapped, shared and reported in the program's own page size. Counts on a 16 KB machine, for an Intel program next to Apple Silicon ones
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static int bad;
static void check(const char* what, int ok) { printf("%s: %s\n", ok ? "PASS" : "FAIL", what); if (!ok) bad = 1; }
int main(void) {
	setvbuf(stdout, NULL, _IONBF, 0);
	size_t page = getpagesize();
	printf("page size %zu\n", page);
	mach_port_t me = mach_task_self();
	// eight pages, each filled with its own number
	mach_vm_address_t a = 0, b = 0;
	mach_vm_allocate(me, &a, 8 * page, VM_FLAGS_ANYWHERE);
	mach_vm_allocate(me, &b, 8 * page, VM_FLAGS_ANYWHERE);
	for (int i = 0; i < 8; i++) { memset((void*)(a + i * page), 'a' + i, page); memset((void*)(b + i * page), 'A' + i, page); }
	// map page 5 of a over page 3 of b, as libobjc and libffi do with their trampolines
	vm_prot_t cur, max;
	mach_vm_address_t to = b + 3 * page;
	kern_return_t kr = mach_vm_remap(me, &to, page, 0, VM_FLAGS_FIXED | VM_FLAGS_OVERWRITE, me, a + 5 * page, FALSE, &cur, &max, VM_INHERIT_SHARE);
	check("remap one page over another", kr == KERN_SUCCESS && to == b + 3 * page);
	int ok = 1, src = 1;
	for (int i = 0; i < 8; i++) {
		char want = i == 3 ? 'a' + 5 : 'A' + i;
		for (size_t j = 0; j < page; j++) { if (((char*)b)[i * page + j] != want) ok = 0; if (((char*)a)[i * page + j] != 'a' + i) src = 0; }
	}
	check("the pages around it are untouched", ok);
	check("the source is untouched", src);
	// the region it reports must end where the memory ends
	mach_vm_address_t at = b; mach_vm_size_t size = 0; vm_region_basic_info_data_64_t info; mach_msg_type_number_t n = VM_REGION_BASIC_INFO_COUNT_64; mach_port_t obj;
	mach_vm_protect(me, b + page, page, FALSE, VM_PROT_READ);
	at = b + page; kr = mach_vm_region(me, &at, &size, VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info, &n, &obj);
	check("a one-page region is one page", kr == KERN_SUCCESS && at == b + page && size == page);
	// shared memory of an odd number of pages, mapped at a page of our choice
	memory_object_size_t want = 3 * page; mach_port_t entry = 0;
	kr = mach_make_memory_entry_64(me, &want, 0, MAP_MEM_NAMED_CREATE | VM_PROT_READ | VM_PROT_WRITE, &entry, 0);
	check("make shared memory", kr == KERN_SUCCESS && want == 3 * page);
	mach_vm_address_t c = 0; mach_vm_allocate(me, &c, 8 * page, VM_FLAGS_ANYWHERE); memset((void*)c, 'z', 8 * page);
	to = c + page; kr = mach_vm_map(me, &to, 3 * page, 0, VM_FLAGS_FIXED | VM_FLAGS_OVERWRITE, entry, 0, FALSE, VM_PROT_READ | VM_PROT_WRITE, VM_PROT_READ | VM_PROT_WRITE, VM_INHERIT_NONE);
	check("map it at a chosen page", kr == KERN_SUCCESS && to == c + page);
	check("the pages around it are untouched too", *(char*)c == 'z' && ((char*)c)[page - 1] == 'z' && ((char*)c)[4 * page] == 'z' && ((char*)c)[7 * page] == 'z' && ((char*)c)[page] == 0);
	printf("%s\n", bad ? "BROKEN" : "GOOD");
	return bad;
}
