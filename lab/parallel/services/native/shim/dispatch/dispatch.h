/* The few calls of libdispatch that framework code makes, for native runs: runner.m has them. */
#ifndef SVC_NATIVE_DISPATCH_H_
#define SVC_NATIVE_DISPATCH_H_
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
#ifndef NATIVE_OBJECT
#ifdef SVC_REPLAY   // headers have them as objects in properties; to ARC they are none
#define NATIVE_OBJECT __attribute__((NSObject))
#else
#define NATIVE_OBJECT
#endif
#endif
typedef struct native_queue* NATIVE_OBJECT dispatch_queue_t;
typedef struct native_semaphore* NATIVE_OBJECT dispatch_semaphore_t;
typedef struct native_group* NATIVE_OBJECT dispatch_group_t;
typedef long dispatch_once_t;
typedef uint64_t dispatch_time_t;
typedef void (^dispatch_block_t)(void);
typedef struct native_data* NATIVE_OBJECT dispatch_data_t;
typedef struct native_source* NATIVE_OBJECT dispatch_source_t;
typedef struct native_io* NATIVE_OBJECT dispatch_io_t;
typedef unsigned dispatch_qos_class_t;
typedef void* dispatch_queue_attr_t;
#define DISPATCH_TIME_NOW 0ull
#define DISPATCH_TIME_FOREVER (~0ull)
#define DISPATCH_QUEUE_SERIAL NULL
#define DISPATCH_QUEUE_CONCURRENT ((void*)1)
#define DISPATCH_QUEUE_PRIORITY_DEFAULT 0
#define DISPATCH_QUEUE_PRIORITY_HIGH 2
#define DISPATCH_QUEUE_PRIORITY_LOW (-2)
#define QOS_CLASS_USER_INITIATED 0x19
#define QOS_CLASS_UTILITY 0x11
#define QOS_CLASS_DEFAULT 0x15
#define NSEC_PER_SEC 1000000000ull
#define NSEC_PER_MSEC 1000000ull
#define USEC_PER_SEC 1000000ull
dispatch_queue_t dispatch_get_main_queue(void);
dispatch_queue_t dispatch_get_global_queue(long priority, unsigned long flags);
dispatch_queue_t dispatch_queue_create(const char* label, dispatch_queue_attr_t kind);
void dispatch_async(dispatch_queue_t queue, dispatch_block_t block);
void dispatch_sync(dispatch_queue_t queue, dispatch_block_t block);
void dispatch_after(dispatch_time_t when, dispatch_queue_t queue, dispatch_block_t block);
dispatch_time_t dispatch_time(dispatch_time_t base, int64_t delta);
void dispatch_once(dispatch_once_t* once, dispatch_block_t block);
dispatch_semaphore_t dispatch_semaphore_create(long value);
long dispatch_semaphore_wait(dispatch_semaphore_t s, dispatch_time_t until);
long dispatch_semaphore_signal(dispatch_semaphore_t s);
void dispatch_retain(void* object);
void dispatch_release(void* object);
#ifdef __cplusplus
}
#endif
#endif
