#ifndef PONG_MACHO_ARCH_H
#define PONG_MACHO_ARCH_H
#include <stdint.h>
#include <NXByteOrder.h>
#include <mach/machine.h>
#include <mach-o/fat.h>


typedef struct NXArchInfo {
    const char *name;
    cpu_type_t cputype;
    cpu_subtype_t cpusubtype;
    enum NXByteOrder byteorder;
    const char *description;
} NXArchInfo;

#define CPU_ARCH_ABI64      0x01000000
#define CPU_ARCH_ABI64_32   0x02000000
#define CPU_SUBTYPE_MASK    0xff000000

const NXArchInfo *NXGetLocalArchInfo(void);
const NXArchInfo *NXGetArchInfoFromName(const char *name);
const NXArchInfo *NXGetArchInfoFromCpuType(cpu_type_t cputype, cpu_subtype_t cpusubtype);
const NXArchInfo *NXFindBestFatArch(cpu_type_t cputype, cpu_subtype_t cpusubtype,
                                    const struct fat_arch *fat_archs, uint32_t nfat_archs);
const NXArchInfo *NXFindBestFatArch_64(cpu_type_t cputype, cpu_subtype_t cpusubtype,
                                       const struct fat_arch_64 *fat_archs64, uint32_t nfat_archs);
#endif
