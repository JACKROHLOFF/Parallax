/* What probe.m asks of Mach: how much memory the program takes */
#pragma once
#include <stdio.h>
#include <unistd.h>
struct mach_task_basic_info { unsigned long resident_size; };
typedef unsigned mach_msg_type_number_t;
typedef void* task_info_t;
#define MACH_TASK_BASIC_INFO_COUNT 1
#define MACH_TASK_BASIC_INFO 0
#define KERN_SUCCESS 0
#define mach_task_self() 0
static inline int task_info(int task, int what, task_info_t info, mach_msg_type_number_t* count)
{
	unsigned long size = 0, resident = 0;
	FILE* f = fopen("/proc/self/statm", "r");

	if (f != NULL)
	{
		if (fscanf(f, "%lu %lu", &size, &resident) != 2) resident = 0;
		fclose(f);
	}
	((struct mach_task_basic_info*) info)->resident_size = resident * (unsigned long) sysconf(_SC_PAGESIZE);
	return KERN_SUCCESS;
}
