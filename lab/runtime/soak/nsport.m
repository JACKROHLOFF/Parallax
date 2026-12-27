// nsport.m: what a port of Foundation and a thread with a run loop leave behind, one thing at a time (200 rounds each). A port that is never invalidated may stay, says Apple; an invalidated one must not.
#import <Foundation/Foundation.h>
#include <mach/mach.h>
#include <malloc/malloc.h>
static int ports(void){ mach_port_name_array_t n; mach_port_type_array_t t; mach_msg_type_number_t a,b; mach_port_names(mach_task_self(),&n,&a,&t,&b); vm_deallocate(mach_task_self(),(vm_address_t)n,a*4); vm_deallocate(mach_task_self(),(vm_address_t)t,b*4); return a; }
static void measure(const char *what, void (^f)(void)) { @autoreleasepool{for(int i=0;i<20;i++) @autoreleasepool{f();}} usleep(200000);
  malloc_statistics_t a,b; int p=ports(); malloc_zone_statistics(NULL,&a); for(int i=0;i<200;i++) @autoreleasepool{f();} usleep(200000); malloc_zone_statistics(NULL,&b); printf("%-22s ports %+d blocks %+d bytes %+ld\n",what,ports()-p,(int)b.blocks_in_use-(int)a.blocks_in_use,(long)b.size_in_use-(long)a.size_in_use); fflush(stdout);}
static void th(void (^g)(void)){ dispatch_semaphore_t s=dispatch_semaphore_create(0); [NSThread detachNewThreadWithBlock:^{g(); dispatch_semaphore_signal(s);}]; dispatch_semaphore_wait(s,DISPATCH_TIME_FOREVER); dispatch_release(s);}
int main(void){ @autoreleasepool{
 measure("NSMachPort", ^{ [NSMachPort port]; });
 measure("NSMachPort invalidated", ^{ [[NSMachPort port] invalidate]; });
 measure("in thread, invalidated", ^{ th(^{ NSPort *p = [NSMachPort port]; [[NSRunLoop currentRunLoop] addPort:p forMode:NSDefaultRunLoopMode]; [[NSRunLoop currentRunLoop] removePort:p forMode:NSDefaultRunLoopMode]; [p invalidate]; }); });
 measure("thread", ^{ th(^{}); });
 measure("thread, run loop got", ^{ th(^{ CFRunLoopGetCurrent(); }); });
 measure("thread, NSRunLoop got", ^{ th(^{ [NSRunLoop currentRunLoop]; }); });
 measure("thread, loop turned", ^{ th(^{ CFRunLoopRunInMode(kCFRunLoopDefaultMode,0,true); }); });
 measure("thread, port added", ^{ th(^{ [[NSRunLoop currentRunLoop] addPort:[NSMachPort port] forMode:NSDefaultRunLoopMode]; }); });
 } printf("END\n"); return 0; }
