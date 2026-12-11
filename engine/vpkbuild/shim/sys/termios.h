/* Vita shim: minimal newlib has no sys/termios.h (no serial/terminal).
   tinyfiledialogs.c needs struct termios + tcgetattr/tcsetattr to compile;
   at runtime on Vita the terminal paths are never taken. */
#ifndef _SHIM_SYS_TERMIOS_H
#define _SHIM_SYS_TERMIOS_H

#include <machine/termios.h> /* B4000000 etc. */

typedef unsigned long tcflag_t;
typedef unsigned long cc_t;
typedef unsigned int speed_t;

#define NCCS 19

struct termios {
    tcflag_t c_iflag;
    tcflag_t c_oflag;
    tcflag_t c_cflag;
    tcflag_t c_lflag;
    cc_t c_line;
    cc_t c_cc[NCCS];
    speed_t c_ispeed;
    speed_t c_ospeed;
};

#define VMIN 6
#define VTIME 5
#define TCSANOW 0
#define ICANON 0000002
#define ECHO 0000010

static inline int tcgetattr(int fd, struct termios *t) {
    (void)fd; (void)t;
    return -1;
}

static inline int tcsetattr(int fd, int opt, const struct termios *t) {
    (void)fd; (void)opt; (void)t;
    return 0;
}

#endif /* _SHIM_SYS_TERMIOS_H */