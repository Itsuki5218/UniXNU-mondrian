#ifndef PONG_LIBC_H
#define PONG_LIBC_H
/* Minimal BSD libc.h for building XNU's host tools on glibc. */
#define _GNU_SOURCE 1
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <err.h>
#include <sys/types.h>
#include <sys/stat.h>

#ifndef __printflike
#define __printflike(a, b) __attribute__((format(printf, a, b)))
#endif
#ifndef __unused
#define __unused __attribute__((unused))
#endif
#ifndef __dead2
#define __dead2 __attribute__((noreturn))
#endif
#ifndef __pure2
#define __pure2 __attribute__((const))
#endif

#ifndef getprogname
#define getprogname() (program_invocation_short_name)
#endif
#ifndef setprogname
#define setprogname(n) ((void)(n))
#endif
#endif
