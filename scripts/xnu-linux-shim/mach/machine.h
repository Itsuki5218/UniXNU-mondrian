#ifndef PONG_MACH_MACHINE_H
#define PONG_MACH_MACHINE_H
#include <stdint.h>
typedef int     cpu_type_t;
typedef int     cpu_subtype_t;
typedef int     cpu_threadtype_t;
#define CPU_TYPE_ANY        ((cpu_type_t) -1)
#define CPU_TYPE_X86_64     ((cpu_type_t) 7 | 0x01000000)
#define CPU_TYPE_ARM64      ((cpu_type_t) 12 | 0x01000000)
#define CPU_TYPE_ARM64_32   ((cpu_type_t) 12 | 0x02000000)
#endif
