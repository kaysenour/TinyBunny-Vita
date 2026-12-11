#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <Python.h>
#include <SDL2/SDL.h>
#include <psp2/sysmodule.h>
#include <psp2/kernel/sysmem.h>
#include <psp2/power.h>
#include <psp2/appmgr.h>
#include <psp2/io/fcntl.h>
#include <psp2/ctrl.h>
#include <psp2/kernel/threadmgr.h>
#include <psp2/kernel/processmgr.h>
#include <psp2/vshbridge.h>
#include <gpu_es4/psp2_pvr_hint.h>

#define MAX_PATH 256

int _newlib_heap_size_user = 200 * 1024 * 1024;
unsigned int sceLibcHeapSize = 10 * 1024 * 1024;

/* Ren'Py 8.4 cythonized modules (static mode names: PyInit_<parent>_<name>). */
PyMODINIT_FUNC PyInit__renpy(void);
PyMODINIT_FUNC PyInit__renpybidi(void);
PyMODINIT_FUNC PyInit__renpytfd(void);
PyMODINIT_FUNC PyInit_renpy_astsupport(void);
PyMODINIT_FUNC PyInit_renpy_audio_filter(void);
PyMODINIT_FUNC PyInit_renpy_audio_renpysound(void);
PyMODINIT_FUNC PyInit_renpy_cslots(void);
PyMODINIT_FUNC PyInit_renpy_display_accelerator(void);
PyMODINIT_FUNC PyInit_renpy_display_matrix(void);
PyMODINIT_FUNC PyInit_renpy_display_quaternion(void);
PyMODINIT_FUNC PyInit_renpy_display_render(void);
PyMODINIT_FUNC PyInit_renpy_encryption(void);
PyMODINIT_FUNC PyInit_renpy_gl2_assimp(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2draw(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2mesh(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2mesh2(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2mesh3(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2model(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2polygon(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2shader(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2texture(void);
PyMODINIT_FUNC PyInit_renpy_gl2_gl2uniform(void);
PyMODINIT_FUNC PyInit_renpy_lexersupport(void);
PyMODINIT_FUNC PyInit_renpy_pydict(void);
PyMODINIT_FUNC PyInit_renpy_style(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_activate_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_hover_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_idle_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_insensitive_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_selected_activate_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_selected_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_selected_hover_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_selected_idle_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_style_selected_insensitive_functions(void);
PyMODINIT_FUNC PyInit_renpy_styledata_styleclass(void);
PyMODINIT_FUNC PyInit_renpy_styledata_stylesets(void);
PyMODINIT_FUNC PyInit_renpy_text_ftfont(void);
PyMODINIT_FUNC PyInit_renpy_text_hbfont(void);
PyMODINIT_FUNC PyInit_renpy_text_textsupport(void);
PyMODINIT_FUNC PyInit_renpy_text_texwrap(void);
PyMODINIT_FUNC PyInit_renpy_uguu_gl(void);
PyMODINIT_FUNC PyInit_renpy_uguu_uguu(void);

/* pygame_sdl2 modules. */
PyMODINIT_FUNC PyInit_pygame_sdl2_color(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_controller(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_display(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_draw(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_error(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_event(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_font(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_gfxdraw(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_image(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_joystick(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_key(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_locals(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_mixer(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_mixer_music(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_mouse(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_power(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_pygame_time(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_rect(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_render(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_rwobject(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_scrap(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_surface(void);
PyMODINIT_FUNC PyInit_pygame_sdl2_transform(void);

char app_dir_path[0x100];
char res_1080_path[0x100];
char res_720_path[0x100];
char app_gles_module_path[0x100];
char app_program_path[0x100];
char relative_dir_path[0x400];
char python_home_buffer[0x400];
char python_snprintf_buffer[0x400];
char python_script_buffer[0x400];
char title_id[0xA];

/* Python 3.11 wchar API buffers (paths are ASCII, decoded once, live forever). */
wchar_t *w_program_name = NULL;
wchar_t *w_python_home = NULL;
wchar_t *w_argv0 = NULL;
wchar_t *w_argv1 = NULL;

SceUID pid = -1;

void stage(const char* s);

void show_error_and_exit(const char* message)
{
    stage("ERROR-EXIT");
    Py_Finalize();
    printf("%s", message);
    Py_Exit(1);
}

/* Debug trace: append a line to ux0:app/<title>/TBdebug.txt so silent
   crashes on the Vita can be located. */
void stage(const char* s)
{
    char buf[MAX_PATH];
    snprintf(buf, sizeof(buf), "%s/TBdebug.txt", app_dir_path);
    FILE* f = fopen(buf, "a");
    if (f != NULL)
    {
        fprintf(f, "%s\n", s);
        fclose(f);
    }
}

/* --- Library bugs fixed at link time (-Wl,--wrap) --------------------------
   Both were found and described by the RenPy-Vita project (FoxTrotte). */

/* pthread_cond_timedwait on the Vita always uses the realtime clock, although
   CLOCK_MONOTONIC is accepted here. Python then computes deadlines that are
   decades in the past, and every timed wait returns at once, so background
   threads spin. Refusing the monotonic clock makes Python use realtime. */
int __wrap_pthread_condattr_setclock(void *attr, int clock_id)
{
    return 22; /* EINVAL */
}

/* The SDK's FFmpeg is built with -ffast-math. For a zero timestamp this
   function asked printf for 2 billion digits, which took about half a minute
   for each sound that was opened. It is only used for debug messages. */
struct tb_rational { int num, den; };

char *__wrap_av_ts_make_time_string2(char *buf, long long ts, struct tb_rational tb)
{
    if (ts == (long long)0x8000000000000000ULL) strcpy(buf, "NOPTS");
    else snprintf(buf, 32, "%.6f", tb.den ? (double)ts * tb.num / tb.den : 0.0);
    return buf;
}

/* The kernel does not time-slice threads of equal priority. Keep the sound and
   movie decoders just below the main thread. */
SDL_Thread *__real_SDL_CreateThread(SDL_ThreadFunction fn, const char *name, void *data);

SDL_Thread *__wrap_SDL_CreateThread(SDL_ThreadFunction fn, const char *name, void *data)
{
    SDL_Thread *t = __real_SDL_CreateThread(fn, name, data);
    if (t != NULL && name != NULL && strncmp(name, "decode: ", 8) == 0)
        sceKernelChangeThreadPriority(SDL_GetThreadID(t), 0xa1);
    return t;
}

/* GL functions that exist in both GLESv1 and GLESv2. If eglGetProcAddress does
   not return them, uguu takes the address linked from the GLESv2 stub. */
extern void glActiveTexture(void);
extern void glBindBuffer(void);
extern void glBindTexture(void);
extern void glBlendFunc(void);
extern void glBufferData(void);
extern void glBufferSubData(void);
extern void glClear(void);
extern void glClearColor(void);
extern void glClearStencil(void);
extern void glColorMask(void);
extern void glCompressedTexImage2D(void);
extern void glCompressedTexSubImage2D(void);
extern void glCopyTexImage2D(void);
extern void glCopyTexSubImage2D(void);
extern void glCullFace(void);
extern void glDeleteBuffers(void);
extern void glDeleteTextures(void);
extern void glDepthFunc(void);
extern void glDepthMask(void);
extern void glDisable(void);
extern void glDrawArrays(void);
extern void glDrawElements(void);
extern void glEnable(void);
extern void glFinish(void);
extern void glFlush(void);
extern void glFrontFace(void);
extern void glGenBuffers(void);
extern void glGenTextures(void);
extern void glGetBooleanv(void);
extern void glGetBufferParameteriv(void);
extern void glGetError(void);
extern void glGetFloatv(void);
extern void glGetIntegerv(void);
extern void glGetString(void);
extern void glGetTexParameterfv(void);
extern void glGetTexParameteriv(void);
extern void glHint(void);
extern void glIsBuffer(void);
extern void glIsEnabled(void);
extern void glIsTexture(void);
extern void glLineWidth(void);
extern void glPixelStorei(void);
extern void glPolygonOffset(void);
extern void glReadPixels(void);
extern void glSampleCoverage(void);
extern void glScissor(void);
extern void glStencilFunc(void);
extern void glStencilMask(void);
extern void glStencilOp(void);
extern void glTexImage2D(void);
extern void glTexParameterf(void);
extern void glTexParameterfv(void);
extern void glTexParameteri(void);
extern void glTexParameteriv(void);
extern void glTexSubImage2D(void);
extern void glViewport(void);

void *tb_gl_static(const char *name)
{
    static const struct { const char *name; void *fn; } t[] = {
        {"glActiveTexture", (void *)glActiveTexture},
        {"glBindBuffer", (void *)glBindBuffer},
        {"glBindTexture", (void *)glBindTexture},
        {"glBlendFunc", (void *)glBlendFunc},
        {"glBufferData", (void *)glBufferData},
        {"glBufferSubData", (void *)glBufferSubData},
        {"glClear", (void *)glClear},
        {"glClearColor", (void *)glClearColor},
        {"glClearStencil", (void *)glClearStencil},
        {"glColorMask", (void *)glColorMask},
        {"glCompressedTexImage2D", (void *)glCompressedTexImage2D},
        {"glCompressedTexSubImage2D", (void *)glCompressedTexSubImage2D},
        {"glCopyTexImage2D", (void *)glCopyTexImage2D},
        {"glCopyTexSubImage2D", (void *)glCopyTexSubImage2D},
        {"glCullFace", (void *)glCullFace},
        {"glDeleteBuffers", (void *)glDeleteBuffers},
        {"glDeleteTextures", (void *)glDeleteTextures},
        {"glDepthFunc", (void *)glDepthFunc},
        {"glDepthMask", (void *)glDepthMask},
        {"glDisable", (void *)glDisable},
        {"glDrawArrays", (void *)glDrawArrays},
        {"glDrawElements", (void *)glDrawElements},
        {"glEnable", (void *)glEnable},
        {"glFinish", (void *)glFinish},
        {"glFlush", (void *)glFlush},
        {"glFrontFace", (void *)glFrontFace},
        {"glGenBuffers", (void *)glGenBuffers},
        {"glGenTextures", (void *)glGenTextures},
        {"glGetBooleanv", (void *)glGetBooleanv},
        {"glGetBufferParameteriv", (void *)glGetBufferParameteriv},
        {"glGetError", (void *)glGetError},
        {"glGetFloatv", (void *)glGetFloatv},
        {"glGetIntegerv", (void *)glGetIntegerv},
        {"glGetString", (void *)glGetString},
        {"glGetTexParameterfv", (void *)glGetTexParameterfv},
        {"glGetTexParameteriv", (void *)glGetTexParameteriv},
        {"glHint", (void *)glHint},
        {"glIsBuffer", (void *)glIsBuffer},
        {"glIsEnabled", (void *)glIsEnabled},
        {"glIsTexture", (void *)glIsTexture},
        {"glLineWidth", (void *)glLineWidth},
        {"glPixelStorei", (void *)glPixelStorei},
        {"glPolygonOffset", (void *)glPolygonOffset},
        {"glReadPixels", (void *)glReadPixels},
        {"glSampleCoverage", (void *)glSampleCoverage},
        {"glScissor", (void *)glScissor},
        {"glStencilFunc", (void *)glStencilFunc},
        {"glStencilMask", (void *)glStencilMask},
        {"glStencilOp", (void *)glStencilOp},
        {"glTexImage2D", (void *)glTexImage2D},
        {"glTexParameterf", (void *)glTexParameterf},
        {"glTexParameterfv", (void *)glTexParameterfv},
        {"glTexParameteri", (void *)glTexParameteri},
        {"glTexParameteriv", (void *)glTexParameteriv},
        {"glTexSubImage2D", (void *)glTexSubImage2D},
        {"glViewport", (void *)glViewport},
    };
    for (unsigned i = 0; i < sizeof(t) / sizeof(t[0]); i++)
        if (strcmp(t[i].name, name) == 0) return t[i].fn;
    return NULL;
}

/* Failed allocations are logged to ux0:tb/oom.txt (linked with -Wl,--wrap).
   Uses no heap itself. */
void *__real_malloc(size_t n);
void *__real_calloc(size_t n, size_t m);
void *__real_realloc(void *p, size_t n);
void *__real_memalign(size_t a, size_t n);

static volatile int oom_count = 0;

static void oom_log(const char *what, size_t n)
{
    if (oom_count >= 40) return;
    oom_count++;

    /* Largest block that can still be allocated. */
    size_t lo = 0, hi = n;
    while (hi - lo > 4096)
    {
        size_t mid = lo + (hi - lo) / 2;
        void *p = __real_malloc(mid);
        if (p != NULL) { free(p); lo = mid; } else hi = mid;
    }

    struct mallinfo mi = mallinfo();
    char buf[200];
    int len = snprintf(buf, sizeof(buf), "%s(%u) FAILED, largest free=%u, used=%u, arena=%u\n",
                       what, (unsigned)n, (unsigned)lo, (unsigned)mi.uordblks, (unsigned)mi.arena);
    SceUID f = sceIoOpen("ux0:tb/oom.txt", SCE_O_WRONLY | SCE_O_CREAT | SCE_O_APPEND, 0777);
    if (f >= 0) { sceIoWrite(f, buf, len); sceIoClose(f); }
}

void *__wrap_malloc(size_t n)
{
    void *p = __real_malloc(n);
    if (p == NULL && n != 0) oom_log("malloc", n);
    return p;
}
void *__wrap_calloc(size_t n, size_t m)
{
    void *p = __real_calloc(n, m);
    if (p == NULL && n != 0 && m != 0) oom_log("calloc", n * m);
    return p;
}
void *__wrap_realloc(void *o, size_t n)
{
    void *p = __real_realloc(o, n);
    if (p == NULL && n != 0) oom_log("realloc", n);
    return p;
}
void *__wrap_memalign(size_t a, size_t n)
{
    void *p = __real_memalign(a, n);
    if (p == NULL && n != 0) oom_log("memalign", n);
    return p;
}

/* tbmem.info() -> (arena, uordblks, size_user, size_cdram, size_phycont).
   arena/uordblks = newlib heap used/total, the rest = free memory of the
   normal (non-newlib) pools. Lets the Python side log memory per phase. */
static PyObject *tbmem_info(PyObject *self, PyObject *args)
{
    struct mallinfo mi = mallinfo();
    SceKernelFreeMemorySizeInfo fi;
    memset(&fi, 0, sizeof(fi));
    fi.size = sizeof(fi);
    sceKernelGetFreeMemorySize(&fi);
    return Py_BuildValue("(iiiii)", (int)mi.arena, (int)mi.uordblks,
                         fi.size_user, fi.size_cdram, fi.size_phycont);
}
/* --- Packed images ---------------------------------------------------------
   tbmem.pack_read(path, offset, size, raw_size) reads an LZ4 block from a file
   and returns the uncompressed bytes. It runs without the GIL. */

static int lz4_unpack(const unsigned char *s, int slen, unsigned char *d, int dlen)
{
    const unsigned char *se = s + slen;
    unsigned char *o = d, *oe = d + dlen;

    while (s < se)
    {
        unsigned int token = *s++;
        unsigned int n = token >> 4, b;

        if (n == 15)
            do { if (s >= se) return -1; b = *s++; n += b; } while (b == 255);

        if (n > (unsigned int)(se - s) || n > (unsigned int)(oe - o)) return -1;
        memcpy(o, s, n);
        o += n;
        s += n;

        if (s >= se) break;
        if (se - s < 2) return -1;

        unsigned int off = s[0] | (s[1] << 8);
        s += 2;
        if (off == 0 || off > (unsigned int)(o - d)) return -1;

        n = token & 15;
        if (n == 15)
            do { if (s >= se) return -1; b = *s++; n += b; } while (b == 255);
        n += 4;

        if (n > (unsigned int)(oe - o)) return -1;

        const unsigned char *m = o - off;

        if (off >= n) { memcpy(o, m, n); o += n; }
        else if (off == 1) { memset(o, *m, n); o += n; }
        else if (off >= 8)
        {
            while (n >= 8) { memcpy(o, m, 8); o += 8; m += 8; n -= 8; }
            while (n--) *o++ = *m++;
        }
        else while (n--) *o++ = *m++;
    }

    return o == oe ? 0 : -1;
}

#define MAX_PACKS 16
static struct { char path[128]; SceUID fd; } packs[MAX_PACKS];

static PyObject *tbmem_pack_read(PyObject *self, PyObject *args)
{
    const char *path;
    unsigned int offset, size, raw_size;
    int i, ok = 0;

    if (!PyArg_ParseTuple(args, "sIII", &path, &offset, &size, &raw_size)) return NULL;

    for (i = 0; i < MAX_PACKS && packs[i].path[0]; i++)
        if (strcmp(packs[i].path, path) == 0) break;

    if (i == MAX_PACKS || strlen(path) >= sizeof(packs[i].path))
    {
        PyErr_SetString(PyExc_ValueError, "Can't open another pack.");
        return NULL;
    }

    if (!packs[i].path[0])
    {
        strcpy(packs[i].path, path);
        packs[i].fd = -1;
    }

    PyObject *rv = PyBytes_FromStringAndSize(NULL, raw_size);
    if (rv == NULL) return NULL;
    unsigned char *out = (unsigned char *)PyBytes_AS_STRING(rv);

    Py_BEGIN_ALLOW_THREADS
    unsigned char *in = malloc(size);

    if (in != NULL)
    {
        /* Files that were open when the console was suspended can't be read any
           more, so open the file again if reading fails. */
        for (int attempt = 0; attempt < 3 && !ok; attempt++)
        {
            SceUID fd = packs[i].fd;
            if (fd < 0)
            {
                fd = sceIoOpen(path, SCE_O_RDONLY, 0);
                if (fd < 0) { sceKernelDelayThread(20000); continue; }
                packs[i].fd = fd;
            }

            if (sceIoPread(fd, in, size, offset) == (int)size) ok = 1;
            else packs[i].fd = -1; /* Not closed, as another thread may use it. */
        }

        if (ok) ok = lz4_unpack(in, size, out, raw_size) == 0;
        free(in);
    }
    Py_END_ALLOW_THREADS

    if (!ok)
    {
        Py_DECREF(rv);
        PyErr_Format(PyExc_OSError, "Can't read %s at %u.", path, offset);
        return NULL;
    }

    return rv;
}

/* tbmem.png_rows(data, w, h, bpp, x, y, width, height): turns packed pixels
   into the rows of a width x height RGBA PNG, with straight alpha. */
static PyObject *tbmem_png_rows(PyObject *self, PyObject *args)
{
    Py_buffer b;
    int w, h, bpp, x, y, fw, fh;

    if (!PyArg_ParseTuple(args, "y*iiiiiii", &b, &w, &h, &bpp, &x, &y, &fw, &fh)) return NULL;

    if (w < 1 || h < 1 || x < 0 || y < 0 || x + w > fw || y + h > fh ||
        (bpp != 1 && bpp != 2 && bpp != 4) || b.len < (Py_ssize_t)w * h * bpp)
    {
        PyBuffer_Release(&b);
        PyErr_SetString(PyExc_ValueError, "Bad image size.");
        return NULL;
    }

    PyObject *rv = PyBytes_FromStringAndSize(NULL, (Py_ssize_t)(fw * 4 + 1) * fh);
    if (rv == NULL) { PyBuffer_Release(&b); return NULL; }
    unsigned char *out = (unsigned char *)PyBytes_AS_STRING(rv);
    const unsigned char *s = b.buf;

    Py_BEGIN_ALLOW_THREADS
    memset(out, 0, (size_t)(fw * 4 + 1) * fh);

    for (int j = 0; j < h; j++)
    {
        unsigned char *d = out + (size_t)(fw * 4 + 1) * (y + j) + 1 + x * 4;

        for (int i = 0; i < w; i++, d += 4, s += bpp)
        {
            unsigned int r = s[0], g = r, bl = r, a = 255;
            if (bpp == 2) a = s[1];
            if (bpp == 4) { g = s[1]; bl = s[2]; a = s[3]; }

            if (a != 0 && a != 255)
            {
                r = (r * 255 + a / 2) / a; if (r > 255) r = 255;
                g = (g * 255 + a / 2) / a; if (g > 255) g = 255;
                bl = (bl * 255 + a / 2) / a; if (bl > 255) bl = 255;
            }

            d[0] = r; d[1] = g; d[2] = bl; d[3] = a;
        }
    }
    Py_END_ALLOW_THREADS

    PyBuffer_Release(&b);
    return rv;
}

static int mini_mode = 0;

static PyObject *tbmem_mini(PyObject *self, PyObject *args)
{
    return PyLong_FromLong(mini_mode);
}

/* Ends the process at once. The regular exit() frees the heap while the SDL
   timer thread is still using it. */
static PyObject *tbmem_exit(PyObject *self, PyObject *args)
{
    sceKernelExitProcess(0);
    Py_RETURN_NONE;
}

static PyMethodDef tbmem_methods[] = {
    {"pack_read", tbmem_pack_read, METH_VARARGS, NULL},
    {"png_rows", tbmem_png_rows, METH_VARARGS, NULL},
    {"mini", tbmem_mini, METH_NOARGS, NULL},
    {"exit", tbmem_exit, METH_NOARGS, NULL},
    {"info", tbmem_info, METH_NOARGS, NULL}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef tbmem_def = {
    PyModuleDef_HEAD_INIT, "tbmem", NULL, -1, tbmem_methods};
PyMODINIT_FUNC PyInit_tbmem(void) { return PyModule_Create(&tbmem_def); }

int main(int argc, char* argv[])
{
    PVRSRV_PSP2_APPHINT hint;
    SceUID fd = -1;
    SceBool override = SCE_FALSE;
    char target_path[MAX_PATH];

    Py_NoSiteFlag = 1;
    Py_IgnoreEnvironmentFlag = 1;
    Py_NoUserSiteDirectory = 1;
    Py_OptimizeFlag = 2;

    /* Ren'Py is a bit CPU heavy. Increase CPU clocks */
    scePowerSetArmClockFrequency(444);
    scePowerSetBusClockFrequency(222);
    scePowerSetGpuClockFrequency(222);
    scePowerSetGpuXbarClockFrequency(166);
    /* Ren'Py requires full RW access */
    sceAppMgrUmount("app0:");

    /* Because locations can be all over the place, get TITLEID to find the application directory */
    pid = sceKernelGetProcessId();
    sceAppMgrAppParamGetString(pid, 12, title_id, sizeof(title_id));

    /* Generate full path to application directory and set relative paths */
    snprintf(app_dir_path, sizeof(app_dir_path), "ux0:app/%s", title_id);
    snprintf(res_1080_path, sizeof(res_1080_path), "%s/1080", app_dir_path);
    snprintf(res_720_path, sizeof(res_720_path), "%s/720", app_dir_path);
    snprintf(app_gles_module_path, sizeof(app_gles_module_path), "%s/module", app_dir_path);
    snprintf(app_program_path, sizeof(app_program_path), "%s/eboot.bin", app_dir_path);

    /* Fresh trace file each launch. */
    {
        char buf[MAX_PATH];
        snprintf(buf, sizeof(buf), "%s/TBdebug.txt", app_dir_path);
        FILE* f = fopen(buf, "w");
        if (f != NULL) fclose(f);
        /* Capture Python fatal errors and tracebacks. */
        stderr = fopen(buf, "a");
        stdout = fopen(buf, "a");
    }
    stage("boot");
    {
        /* mini/mode.txt: "1" starts the mini test, anything else the game. */
        char mode = '0';
        SceUID f = sceIoOpen("ux0:app/TINYBUNNY/mini/mode.txt", SCE_O_RDONLY, 0);
        if (f >= 0)
        {
            sceIoRead(f, &mode, 1);
            sceIoClose(f);
        }
        mini_mode = mode == '1';
        if (mini_mode)
        {
            /* One test run, then the game again. */
            f = sceIoOpen("ux0:app/TINYBUNNY/mini/mode.txt", SCE_O_WRONLY | SCE_O_TRUNC, 0777);
            if (f >= 0)
            {
                sceIoWrite(f, "0", 1);
                sceIoClose(f);
            }
        }
    }
    stage(mini_mode ? "mode: mini test" : "mode: game");
    {
        SceUID f = sceIoOpen("ux0:tb/oom.txt", SCE_O_WRONLY | SCE_O_CREAT | SCE_O_TRUNC, 0777);
        if (f >= 0) sceIoClose(f);
    }

    /* SDL only turns touches into mouse events for the panel named by this hint. */
    SDL_SetHint(SDL_HINT_VITA_TOUCH_MOUSE_DEVICE, "0");

    /* Disable Back Touchpad to prevent "misclicks" */
    SDL_setenv("VITA_DISABLE_TOUCH_BACK", "1", 1);

    /* Check Custom Resolutions */
    if (fd = sceIoOpen(res_1080_path, SCE_O_RDONLY, 0777) > 0) {
        sceIoClose(fd);
        override = SCE_TRUE;
        scePowerSetGpuClockFrequency(222);
        SDL_setenv("VITA_RESOLUTION", "1080", 1);
    }
    else if (fd = sceIoOpen(res_720_path, SCE_O_RDONLY, 0777) > 0) {
        sceIoClose(fd);
        override = SCE_TRUE;
        scePowerSetGpuClockFrequency(166);
        SDL_setenv("VITA_RESOLUTION", "720", 1);
    }
    /* At least Set 720p for PSTV and force 222MHz GPU since it's running on AC anyway */
    if (vshSblAimgrIsDolce()) {
        scePowerSetGpuClockFrequency(222);
        if (!override)
            SDL_setenv("VITA_RESOLUTION", "720", 1);
    }

    /* We need to use some custom hints */
    SDL_setenv("VITA_PVR_SKIP_INIT", "yeet", 1);

    /* Load Modules */
    sceKernelLoadStartModule("vs0:sys/external/libfios2.suprx", 0, NULL, 0, NULL, NULL);
    sceKernelLoadStartModule("vs0:sys/external/libc.suprx", 0, NULL, 0, NULL, NULL);
    snprintf(target_path, MAX_PATH, "%s/%s", app_gles_module_path, "libgpu_es4_ext.suprx");
    sceKernelLoadStartModule(target_path, 0, NULL, 0, NULL, NULL);
    snprintf(target_path, MAX_PATH, "%s/%s", app_gles_module_path, "libIMGEGL.suprx");
    sceKernelLoadStartModule(target_path, 0, NULL, 0, NULL, NULL);
    stage("modules-loaded");

    /* Set PVR Hints */
    PVRSRVInitializeAppHint(&hint);
    snprintf(hint.szGLES1, MAX_PATH, "%s/%s", app_gles_module_path, "none.suprx"); /* ES1 makes eglGetProcAddress ambiguous */
    snprintf(hint.szGLES2, MAX_PATH, "%s/%s", app_gles_module_path, "libGLESv2.suprx");
    snprintf(hint.szWindowSystem, MAX_PATH, "%s/%s", app_gles_module_path, "libpvrPSP2_WSEGL.suprx");
    hint.ui32SwTexOpCleanupDelay = 16000; /* 16 ms, prevents a pool of unfreed memory */
    PVRSRVCreateVirtualAppHint(&hint);
    stage("pvr-hints");

    /* Now let's start the Ren'Py Process */
    stage("pre-python");
    w_program_name = Py_DecodeLocale(app_program_path, NULL);
    Py_SetProgramName(w_program_name);
    stage("program-name");

    static struct _inittab builtins[] = {

        {"pygame_sdl2.color", PyInit_pygame_sdl2_color},
        {"pygame_sdl2.controller", PyInit_pygame_sdl2_controller},
        {"pygame_sdl2.display", PyInit_pygame_sdl2_display},
        {"pygame_sdl2.draw", PyInit_pygame_sdl2_draw},
        {"pygame_sdl2.error", PyInit_pygame_sdl2_error},
        {"pygame_sdl2.event", PyInit_pygame_sdl2_event},
        {"pygame_sdl2.font", PyInit_pygame_sdl2_font},
        {"pygame_sdl2.gfxdraw", PyInit_pygame_sdl2_gfxdraw},
        {"pygame_sdl2.image", PyInit_pygame_sdl2_image},
        {"pygame_sdl2.joystick", PyInit_pygame_sdl2_joystick},
        {"pygame_sdl2.key", PyInit_pygame_sdl2_key},
        {"pygame_sdl2.locals", PyInit_pygame_sdl2_locals},
        {"pygame_sdl2.mixer", PyInit_pygame_sdl2_mixer},
        {"pygame_sdl2.mixer_music", PyInit_pygame_sdl2_mixer_music},
        {"pygame_sdl2.mouse", PyInit_pygame_sdl2_mouse},
        {"pygame_sdl2.power", PyInit_pygame_sdl2_power},
        {"pygame_sdl2.pygame_time", PyInit_pygame_sdl2_pygame_time},
        {"pygame_sdl2.rect", PyInit_pygame_sdl2_rect},
        {"pygame_sdl2.render", PyInit_pygame_sdl2_render},
        {"pygame_sdl2.rwobject", PyInit_pygame_sdl2_rwobject},
        {"pygame_sdl2.scrap", PyInit_pygame_sdl2_scrap},
        {"pygame_sdl2.surface", PyInit_pygame_sdl2_surface},
        {"pygame_sdl2.transform", PyInit_pygame_sdl2_transform},

        {"_renpy", PyInit__renpy},
        {"_renpybidi", PyInit__renpybidi},
        {"_renpytfd", PyInit__renpytfd},
        {"renpy.astsupport", PyInit_renpy_astsupport},
        {"renpy.audio.filter", PyInit_renpy_audio_filter},
        {"renpy.audio.renpysound", PyInit_renpy_audio_renpysound},
        {"renpy.cslots", PyInit_renpy_cslots},
        {"renpy.display.accelerator", PyInit_renpy_display_accelerator},
        {"renpy.display.matrix", PyInit_renpy_display_matrix},
        {"renpy.display.quaternion", PyInit_renpy_display_quaternion},
        {"renpy.display.render", PyInit_renpy_display_render},
        {"renpy.encryption", PyInit_renpy_encryption},
        {"renpy.gl2.assimp", PyInit_renpy_gl2_assimp},
        {"renpy.gl2.gl2draw", PyInit_renpy_gl2_gl2draw},
        {"renpy.gl2.gl2mesh", PyInit_renpy_gl2_gl2mesh},
        {"renpy.gl2.gl2mesh2", PyInit_renpy_gl2_gl2mesh2},
        {"renpy.gl2.gl2mesh3", PyInit_renpy_gl2_gl2mesh3},
        {"renpy.gl2.gl2model", PyInit_renpy_gl2_gl2model},
        {"renpy.gl2.gl2polygon", PyInit_renpy_gl2_gl2polygon},
        {"renpy.gl2.gl2shader", PyInit_renpy_gl2_gl2shader},
        {"renpy.gl2.gl2texture", PyInit_renpy_gl2_gl2texture},
        {"renpy.gl2.gl2uniform", PyInit_renpy_gl2_gl2uniform},
        {"renpy.lexersupport", PyInit_renpy_lexersupport},
        {"renpy.pydict", PyInit_renpy_pydict},
        {"renpy.style", PyInit_renpy_style},
        {"renpy.styledata.style_activate_functions", PyInit_renpy_styledata_style_activate_functions},
        {"renpy.styledata.style_functions", PyInit_renpy_styledata_style_functions},
        {"renpy.styledata.style_hover_functions", PyInit_renpy_styledata_style_hover_functions},
        {"renpy.styledata.style_idle_functions", PyInit_renpy_styledata_style_idle_functions},
        {"renpy.styledata.style_insensitive_functions", PyInit_renpy_styledata_style_insensitive_functions},
        {"renpy.styledata.style_selected_activate_functions", PyInit_renpy_styledata_style_selected_activate_functions},
        {"renpy.styledata.style_selected_functions", PyInit_renpy_styledata_style_selected_functions},
        {"renpy.styledata.style_selected_hover_functions", PyInit_renpy_styledata_style_selected_hover_functions},
        {"renpy.styledata.style_selected_idle_functions", PyInit_renpy_styledata_style_selected_idle_functions},
        {"renpy.styledata.style_selected_insensitive_functions", PyInit_renpy_styledata_style_selected_insensitive_functions},
        {"renpy.styledata.styleclass", PyInit_renpy_styledata_styleclass},
        {"renpy.styledata.stylesets", PyInit_renpy_styledata_stylesets},
        {"renpy.text.ftfont", PyInit_renpy_text_ftfont},
        {"renpy.text.hbfont", PyInit_renpy_text_hbfont},
        {"renpy.text.textsupport", PyInit_renpy_text_textsupport},
        {"renpy.text.texwrap", PyInit_renpy_text_texwrap},
        {"renpy.uguu.gl", PyInit_renpy_uguu_gl},
        {"renpy.uguu.uguu", PyInit_renpy_uguu_uguu},

        /* TinyBunny memory probe (tbmem.info). */
        {"tbmem", PyInit_tbmem},

        {NULL, NULL}
    };

    getcwd(relative_dir_path, sizeof(relative_dir_path));

    char* dir_paths[] = {
        app_dir_path,
        relative_dir_path,
        NULL,
    };

    int found_zip = 0;
    int found_renpy = 0;

    for (int i = 0; i < sizeof(dir_paths); i += 1)
    {
        if (dir_paths[i] == NULL)
        {
            break;
        }
        snprintf(python_home_buffer, sizeof(python_home_buffer), "%s/lib/python311.zip", dir_paths[i]);
        FILE* zip_file = fopen((const char*)python_home_buffer, "rb");
        if (zip_file != NULL)
        {
            found_zip = 1;
            fclose(zip_file);
        }

        snprintf(python_script_buffer, sizeof(python_script_buffer), "%s/renpy.py", dir_paths[i]);
        FILE* renpy_file = fopen((const char*)python_script_buffer, "rb");
        if (renpy_file != NULL)
        {
            found_renpy = 1;
            fclose(renpy_file);
        }

        if (found_zip == 1 && found_renpy == 1)
        {
            /* Home = app dir (NOT the zip): getpath then finds
               lib/python311.zip via its ZIP_LANDMARK and imports
               encodings during Py_InitializeEx. */
            snprintf(python_home_buffer, sizeof(python_home_buffer), "%s", dir_paths[i]);
            w_python_home = Py_DecodeLocale(python_home_buffer, NULL);
            Py_SetPythonHome(w_python_home);
            snprintf(python_snprintf_buffer, sizeof(python_snprintf_buffer), "import sys\nsys.path = ['%s/lib/python311.zip']", dir_paths[i]);
            break;
        }
    }

    if (found_zip == 0)
    {
        show_error_and_exit("Could not find python311.zip.\n");
    }

    if (found_renpy == 0)
    {
        show_error_and_exit("Could not find renpy.py.\n");
    }

#ifdef MINIMAL_TEST
    /* Bisect: does bare Py_InitializeEx survive (with python home set)? */
    stage("minimal-init-begin");
    Py_InitializeEx(0);
    stage("minimal-init-ok");
    int mr = PyRun_SimpleString("print('hello')\n");
    stage("minimal-print");
    Py_Finalize();
    stage("minimal-finalized");
    Py_Exit(0);
    (void)mr;
#endif

    /* Must happen BEFORE Py_InitializeEx: sys.builtin_module_names is
       built from PyImport_Inittab during init, and BuiltinImporter
       checks that list for our static C modules. */
    PyImport_ExtendInittab(builtins);
    stage("inittab");

    Py_InitializeEx(0);
    stage("python-initialized");

    w_argv0 = Py_DecodeLocale(python_script_buffer, NULL);
    w_argv1 = Py_DecodeLocale(app_dir_path, NULL);

    wchar_t* pyargs[] = {
        w_argv0,
        w_argv1,
        NULL,
    };

    PySys_SetArgvEx(2, pyargs, 1);
    stage("argv-set");

    int python_result;

    python_result = PyRun_SimpleString(python_snprintf_buffer);
    stage("syspath-set");

    if (python_result == -1)
    {
        show_error_and_exit("Could not set the Python path.\n\nThis is an internal error and should not occur during normal usage.");
    }

#define x(lib) \
    { \
        stage("import " lib); \
        if (PyRun_SimpleString("import " lib) == -1) \
        { \
            show_error_and_exit("Could not import python library " lib ".\n"); \
        } \
        stage("imported " lib); \
    }

    x("os");
    x("pygame_sdl2");
    x("encodings");

#undef x

    stage("python-imports-ok");

    FILE* renpy_file = fopen((const char*)python_script_buffer, "rb");
    if (renpy_file == NULL)
    {
        show_error_and_exit("Could not open renpy.py after Python initialization.\n\nThis is an internal error and should not occur during normal usage.");
    }
    else
    {
        /* This is where the fun begins */
        stage("running-renpy.py");
        python_result = PyRun_SimpleFileEx(renpy_file, (const char*)python_script_buffer, 1);
        stage("renpy.py-returned");
    }

    if (python_result == -1)
    {
        show_error_and_exit("An uncaught Python exception occurred during renpy.py execution.\n\nPlease look in the \"Ren'Py Logs\" folder on the SD card root for more information about this exception.");
    }

    Py_Exit(0);
    return 0;
}