#ifndef PONG_MACH_VM_PROT_H
#define PONG_MACH_VM_PROT_H
typedef int vm_prot_t;

#define VM_PROT_NONE    0x00
#define VM_PROT_READ    0x01
#define VM_PROT_WRITE   0x02
#define VM_PROT_EXECUTE 0x04
#define VM_PROT_DEFAULT (VM_PROT_READ | VM_PROT_WRITE)
#define VM_PROT_ALL     (VM_PROT_READ | VM_PROT_WRITE | VM_PROT_EXECUTE)
#endif

#ifndef PONG_VM_PAGE_ROUND
#define PONG_VM_PAGE_ROUND
#define PONG_VM_PAGE_SIZE 4096UL
static inline uint64_t mach_vm_round_page(uint64_t x)
{
    return (x + PONG_VM_PAGE_SIZE - 1) & ~(PONG_VM_PAGE_SIZE - 1);
}
#endif
