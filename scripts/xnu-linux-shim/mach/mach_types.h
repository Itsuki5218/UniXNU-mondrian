#ifndef PONG_MACH_MACH_TYPES_H
#define PONG_MACH_MACH_TYPES_H
#include <stdint.h>
typedef unsigned int   mach_port_t;
typedef uint32_t       mach_msg_type_number_t;
typedef int            kern_return_t;
typedef unsigned long  vm_address_t;
typedef unsigned long  vm_size_t;
typedef uint64_t       mach_vm_address_t;
typedef uint64_t       mach_vm_size_t;
typedef unsigned int   natural_t;
typedef int            integer_t;
typedef unsigned int   processor_flavor_t;
#define KERN_SUCCESS 0
#endif
