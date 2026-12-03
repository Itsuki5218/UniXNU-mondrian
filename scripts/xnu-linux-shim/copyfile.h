#ifndef PONG_COPYFILE_H
#define PONG_COPYFILE_H
#define _GNU_SOURCE 1
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <errno.h>

struct copyfile_state { int unused; };
typedef struct copyfile_state *copyfile_state_t;

#define COPYFILE_ACL      (1<<0)
#define COPYFILE_STAT     (1<<1)
#define COPYFILE_XATTR    (1<<2)
#define COPYFILE_DATA     (1<<3)
#define COPYFILE_SECURITY (COPYFILE_STAT | COPYFILE_ACL)
#define COPYFILE_METADATA (COPYFILE_SECURITY | COPYFILE_XATTR)
#define COPYFILE_ALL      (COPYFILE_METADATA | COPYFILE_DATA)

static inline copyfile_state_t copyfile_state_alloc(void)
{
    static struct copyfile_state s;
    return &s;
}
static inline int copyfile_state_free(copyfile_state_t state) { (void)state; return 0; }

static inline int pong_pump(int in, int out)
{
    char buf[65536];
    ssize_t n;
    while ((n = read(in, buf, sizeof buf)) > 0) {
        ssize_t off = 0;
        while (off < n) {
            ssize_t w = write(out, buf + off, (size_t)(n - off));
            if (w <= 0) return -1;
            off += w;
        }
    }
    return (n < 0) ? -1 : 0;
}

static inline int fcopyfile(int from_fd, int to_fd, copyfile_state_t state, int flags)
{
    (void)state; (void)flags;
    return pong_pump(from_fd, to_fd);
}

static inline int copyfile(const char *from, const char *to, copyfile_state_t state, int flags)
{
    (void)state; (void)flags;
    int in = open(from, O_RDONLY);
    if (in < 0) return -1;
    struct stat st;
    if (fstat(in, &st) != 0) { close(in); return -1; }
    int out = open(to, O_WRONLY | O_CREAT | O_TRUNC, st.st_mode & 07777);
    if (out < 0) { close(in); return -1; }
    int rc = pong_pump(in, out);
    close(in);
    close(out);
    return rc;
}

static inline void *setmode(const char *mode_str)
{
    static mode_t value;
    if (mode_str == NULL) return NULL;
    value = (mode_t)strtol(mode_str, NULL, 8);
    return &value;
}

static inline mode_t getmode(const void *set, mode_t mode)
{
    if (set == NULL) return mode;
    return (*(const mode_t *)set) | mode;
}
#endif
