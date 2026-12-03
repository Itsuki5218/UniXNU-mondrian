#ifndef PONG_MACHO_SWAP_H
#define PONG_MACHO_SWAP_H
#include <NXByteOrder.h>
#include <mach-o/loader.h>
#include <architecture/byte_order.h>


extern void swap_mach_header(struct mach_header *mh, enum NXByteOrder target);
extern void swap_mach_header_64(struct mach_header_64 *mh, enum NXByteOrder target);
extern void swap_load_command(struct load_command *lc, enum NXByteOrder target);
extern void swap_segment_command(struct segment_command *sg, enum NXByteOrder target);
extern void swap_segment_command_64(struct segment_command_64 *sg, enum NXByteOrder target);
extern void swap_section(struct section *s, uint32_t nsects, enum NXByteOrder target);
extern void swap_section_64(struct section_64 *s, uint32_t nsects, enum NXByteOrder target);
extern void swap_symtab_command(struct symtab_command *st, enum NXByteOrder target);
extern void swap_dysymtab_command(struct dysymtab_command *dyst, enum NXByteOrder target);
extern void swap_nlist(struct nlist *symbols, uint32_t nsyms, enum NXByteOrder target);
extern void swap_nlist_64(struct nlist_64 *symbols, uint32_t nsyms, enum NXByteOrder target);
extern void swap_fvmlib_command(struct fvmlib_command *fl, enum NXByteOrder target);
extern void swap_dylib_command(struct dylib_command *dl, enum NXByteOrder target);
extern void swap_sub_framework_command(struct sub_framework_command *sub, enum NXByteOrder target);
extern void swap_sub_umbrella_command(struct sub_umbrella_command *sub, enum NXByteOrder target);
extern void swap_sub_library_command(struct sub_library_command *sub, enum NXByteOrder target);
extern void swap_sub_client_command(struct sub_client_command *sub, enum NXByteOrder target);
extern void swap_prebound_dylib_command(struct prebound_dylib_command *pbdylib, enum NXByteOrder target);
extern void swap_dylinker_command(struct dylinker_command *dyld, enum NXByteOrder target);
extern void swap_fvmfile_command(struct fvmfile_command *fvm, enum NXByteOrder target);
extern void swap_thread_command(struct thread_command *t, enum NXByteOrder target);
extern void swap_ident_command(struct ident_command *ident, enum NXByteOrder target);
extern void swap_routines_command(struct routines_command *r_cmd, enum NXByteOrder target);
extern void swap_routines_command_64(struct routines_command_64 *r_cmd, enum NXByteOrder target);
extern void swap_twolevel_hints_command(struct twolevel_hints_command *hints, enum NXByteOrder target);
extern void swap_prebind_cksum_command(struct prebind_cksum_command *cksum, enum NXByteOrder target);
extern void swap_uuid_command(struct uuid_command *uuid, enum NXByteOrder target);
extern void swap_linkedit_data_command(struct linkedit_data_command *ld, enum NXByteOrder target);
extern void swap_version_min_command(struct version_min_command *ver, enum NXByteOrder target);
extern void swap_build_version_command(struct build_version_command *bv, enum NXByteOrder target);
extern void swap_note_command(struct note_command *nc, enum NXByteOrder target);
#endif
