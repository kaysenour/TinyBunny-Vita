/* Vita stubs for bits missing from the Vita C library. */
#include <Python.h>
#include <stdio.h>

PyObject *PyInit__decimal(void) {
    PyErr_SetString(PyExc_ImportError, "_decimal not linked (no libmpc on Vita)");
    return NULL;
}

/* tinyfiledialogs probes external tools via popen; Vita has no shell. */
FILE *popen(const char *cmd, const char *type) {
    (void)cmd; (void)type;
    return NULL;
}

int pclose(FILE *f) {
    (void)f;
    return -1;
}

/* ffmedia.c uses posix_memalign (ROW_ALIGNMENT); Vita libc only has memalign. */
void *memalign(size_t alignment, size_t size);
int posix_memalign(void **memptr, size_t alignment, size_t size) {
    void *p = memalign(alignment, size);
    if (!p) return ENOMEM;
    *memptr = p;
    return 0;
}

#ifdef MINIMAL_TEST
/* Pad segment 0 so vita-elf-create has room for its SCE footer. */
__attribute__((used, section(".minimal_pad")))
const char minimal_pad[8192] = {0};
#endif