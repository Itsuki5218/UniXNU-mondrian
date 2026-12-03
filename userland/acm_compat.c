/*
 * Minimal ACM (Apple Credential Manager) interposer for the Pong 20G81 port.
 *
 * SpringBoard dies inside present_home because LibCall_ACMContextCreate() needs
 * a Secure Enclave that the K60 does not have; it returns -5 and takes the
 * process with it.  This library does one thing: hand back a stable fake
 * context so the caller keeps going.
 *
 * Built as a standalone dylib and injected next to libpong-ui.dylib, so the
 * full ui_compat flow (which this repository's source does not carry) is not
 * reproduced here.
 */
#include <stdio.h>
#include <string.h>
#include <mach/mach.h>

/* The real symbol, resolved at load time from the host image. */
extern int LibCall_ACMContextCreate(void **context, const void *options, int *error);
extern int LibCall_ACMContextDelete(void *context, int flag);

static char g_fake_context[256];
static int g_create_count;

int pong_LibCall_ACMContextCreate(void **context, const void *options, int *error)
{
    if (context != NULL) {
        memset(g_fake_context, 0, sizeof(g_fake_context));
        *context = g_fake_context;
    }
    if (error != NULL) {
        *error = 0;
    }
    g_create_count++;
    printf("Pong ACM: fake context %d handed out\n", g_create_count);
    return 0;
}

int pong_LibCall_ACMContextDelete(void *context, int flag)
{
    (void)context;
    (void)flag;
    return 0;
}

/* dyld interposition: no fishhook needed, the loader rewrites the bindings. */
#define DYLD_INTERPOSE(_replacement, _replacee)                              \
    __attribute__((used)) static struct {                                    \
        const void *replacement;                                             \
        const void *replacee;                                                \
    } _interpose_##_replacee __attribute__((section("__DATA,__interpose"))) = { \
        (const void *)(unsigned long)&_replacement,                          \
        (const void *)(unsigned long)&_replacee,                             \
    }

DYLD_INTERPOSE(pong_LibCall_ACMContextCreate, LibCall_ACMContextCreate);
DYLD_INTERPOSE(pong_LibCall_ACMContextDelete, LibCall_ACMContextDelete);

__attribute__((constructor)) static void pong_acm_init(void)
{
    printf("Pong ACM: interposer loaded\n");
}
