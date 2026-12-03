#include <string.h>
#include <mach-o/loader.h>
#include <mach-o/nlist.h>
#include <libkern/OSByteOrder.h>
#include <mach-o/arch.h>

/* Host is little-endian; only the big-endian direction needs work. */
#define SW16(x) OSSwapInt16(x)
#define SW32(x) OSSwapInt32(x)
#define SW64(x) OSSwapInt64(x)
#define NEED(t) ((t) == NX_BigEndian)

void swap_mach_header(struct mach_header *mh, enum NXByteOrder t)
{
    if (!NEED(t)) return;
    mh->magic = SW32(mh->magic);
    mh->cputype = SW32(mh->cputype);
    mh->cpusubtype = SW32(mh->cpusubtype);
    mh->filetype = SW32(mh->filetype);
    mh->ncmds = SW32(mh->ncmds);
    mh->sizeofcmds = SW32(mh->sizeofcmds);
    mh->flags = SW32(mh->flags);
}

void swap_mach_header_64(struct mach_header_64 *mh, enum NXByteOrder t)
{
    if (!NEED(t)) return;
    mh->magic = SW32(mh->magic);
    mh->cputype = SW32(mh->cputype);
    mh->cpusubtype = SW32(mh->cpusubtype);
    mh->filetype = SW32(mh->filetype);
    mh->ncmds = SW32(mh->ncmds);
    mh->sizeofcmds = SW32(mh->sizeofcmds);
    mh->flags = SW32(mh->flags);
    mh->reserved = SW32(mh->reserved);
}

void swap_segment_command(struct segment_command *sg, enum NXByteOrder t)
{
    if (!NEED(t)) return;
    sg->cmd = SW32(sg->cmd);
    sg->cmdsize = SW32(sg->cmdsize);
    sg->vmaddr = SW32(sg->vmaddr);
    sg->vmsize = SW32(sg->vmsize);
    sg->fileoff = SW32(sg->fileoff);
    sg->filesize = SW32(sg->filesize);
    sg->maxprot = SW32(sg->maxprot);
    sg->initprot = SW32(sg->initprot);
    sg->nsects = SW32(sg->nsects);
    sg->flags = SW32(sg->flags);
}

void swap_segment_command_64(struct segment_command_64 *sg, enum NXByteOrder t)
{
    if (!NEED(t)) return;
    sg->cmd = SW32(sg->cmd);
    sg->cmdsize = SW32(sg->cmdsize);
    sg->vmaddr = SW64(sg->vmaddr);
    sg->vmsize = SW64(sg->vmsize);
    sg->fileoff = SW64(sg->fileoff);
    sg->filesize = SW64(sg->filesize);
    sg->maxprot = SW32(sg->maxprot);
    sg->initprot = SW32(sg->initprot);
    sg->nsects = SW32(sg->nsects);
    sg->flags = SW32(sg->flags);
}

void swap_symtab_command(struct symtab_command *st, enum NXByteOrder t)
{
    if (!NEED(t)) return;
    st->cmd = SW32(st->cmd);
    st->cmdsize = SW32(st->cmdsize);
    st->symoff = SW32(st->symoff);
    st->nsyms = SW32(st->nsyms);
    st->stroff = SW32(st->stroff);
    st->strsize = SW32(st->strsize);
}

void swap_uuid_command(struct uuid_command *uuid, enum NXByteOrder t)
{
    if (!NEED(t)) return;
    uuid->cmd = SW32(uuid->cmd);
    uuid->cmdsize = SW32(uuid->cmdsize);
}

void swap_nlist(struct nlist *s, uint32_t n, enum NXByteOrder t)
{
    uint32_t i;
    if (!NEED(t)) return;
    for (i = 0; i < n; i++) {
        s[i].n_un.n_strx = SW32(s[i].n_un.n_strx);
        s[i].n_desc = SW16(s[i].n_desc);
        s[i].n_value = SW32(s[i].n_value);
    }
}

void swap_nlist_64(struct nlist_64 *s, uint32_t n, enum NXByteOrder t)
{
    uint32_t i;
    if (!NEED(t)) return;
    for (i = 0; i < n; i++) {
        s[i].n_un.n_strx = SW32(s[i].n_un.n_strx);
        s[i].n_desc = SW16(s[i].n_desc);
        s[i].n_value = SW64(s[i].n_value);
    }
}

/* Minimal architecture table; kextsymboltool only needs the local one. */
static const NXArchInfo g_local = {
    "arm64", CPU_TYPE_ARM64, 0, NX_LittleEndian, "arm64"
};

const NXArchInfo *NXGetLocalArchInfo(void) { return &g_local; }
const NXArchInfo *NXGetArchInfoFromName(const char *n) { (void)n; return &g_local; }
const NXArchInfo *NXGetArchInfoFromCpuType(cpu_type_t t, cpu_subtype_t s)
{ (void)t; (void)s; return &g_local; }
