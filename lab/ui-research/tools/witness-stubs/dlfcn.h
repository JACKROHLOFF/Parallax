#pragma once
typedef struct { const char *dli_fname; void *dli_fbase; const char *dli_sname; void *dli_saddr; } Dl_info;
int dladdr(const void *, Dl_info *); void *dlopen(const char *, int); void *dlsym(void *, const char *); char *dlerror(void); int dlclose(void *);
#define RTLD_LAZY 1
#define RTLD_NOW 2
#define RTLD_NOLOAD 16
#define RTLD_NEXT ((void*)-1)
#define RTLD_DEFAULT ((void*)-2)
