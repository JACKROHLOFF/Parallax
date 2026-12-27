#ifdef __cplusplus
extern "C" {
#endif
struct shim { const char *name; void *at; };
extern const struct shim __start_shims, __stop_shims;
extern const char *bare_apple[];
void bare_start(int argc, char **argv);                         // before anything of the guest runs
void bare_image_ready(const char *name, const void *head);      // the runtime may run +load of this image
int bare_image_count(void); const char *bare_image_name(int); void *bare_image_head(int);
void *bare_lookup(const char *name); void *bare_section(const void *head, const char *seg, const char *sect, unsigned long *size);
const char *bare_where(const void *address, unsigned long *offset, int *image);
void bare_absent(const char *name); void bare_case(long number);  // (trace.h)
 void bare_classes_ready(void); void bare_xpc_ready(void);
#ifdef __cplusplus
}
#endif
