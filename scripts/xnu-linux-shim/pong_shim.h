#ifndef PONG_HOST_SHIM_H
#define PONG_HOST_SHIM_H
#define _GNU_SOURCE 1
#include <errno.h>
#include <stdint.h>

/* BSD/mach basics the host tools assume. */
#include "mach/mach_types.h"
#include "mach/boolean.h"
#include "mach/vm_prot.h"

#ifndef vm_offset_t
typedef unsigned long vm_offset_t;
#endif

#include "copyfile.h"

#ifndef getprogname
#define getprogname() (program_invocation_short_name)
#endif
#ifndef setprogname
#define setprogname(n) ((void)(n))
#endif
#endif
