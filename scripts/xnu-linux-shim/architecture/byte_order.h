#ifndef PONG_ARCH_BYTE_ORDER_H
#define PONG_ARCH_BYTE_ORDER_H
#include <libkern/OSByteOrder.h>

#define NXSwapBigIntToHost(x)     OSSwapBigToHostInt32(x)
#define NXSwapHostIntToBig(x)     OSSwapHostToBigInt32(x)
#define NXSwapBigShortToHost(x)   OSSwapBigToHostInt16(x)
#define NXSwapHostShortToBig(x)   OSSwapHostToBigInt16(x)
#define NXSwapBigLongToHost(x)    OSSwapBigToHostInt32(x)
#define NXSwapHostLongToBig(x)    OSSwapHostToBigInt32(x)
#define NXSwapBigLongLongToHost(x) OSSwapBigToHostInt64(x)
#define NXSwapHostLongLongToBig(x) OSSwapHostToBigInt64(x)
#define NXSwapLittleIntToHost(x)  OSSwapLittleToHostInt32(x)
#define NXSwapHostIntToLittle(x)  OSSwapHostToLittleInt32(x)
#define NXSwapLittleShortToHost(x) OSSwapLittleToHostInt16(x)
#define NXSwapHostShortToLittle(x) OSSwapHostToLittleInt16(x)
#define NXSwapLittleLongToHost(x) OSSwapLittleToHostInt32(x)
#define NXSwapHostLongToLittle(x) OSSwapHostToLittleInt32(x)
#endif
