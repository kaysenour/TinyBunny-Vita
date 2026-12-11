cmake_minimum_required(VERSION 3.0)

set(CMAKE_TOOLCHAIN_FILE "$ENV{VITASDK}/share/vita.toolchain.cmake" CACHE PATH "VitaSDK toolchain file")
set(VITASDK_CMAKE_FILE "$ENV{VITASDK}/share/vita.cmake" CACHE PATH "VitaSDK CMake functions file")
include("${VITASDK_CMAKE_FILE}" REQUIRED)

project(Renpy LANGUAGES C CXX)

set(VITA_MKSFOEX_FLAGS "${VITA_MKSFOEX_FLAGS} -d ATTRIBUTE2=12")

add_compile_definitions(__psp2__)

add_compile_options(
  -O2
  -w
  -fsingle-precision-constant -fno-common
)

set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -std=gnu99")
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -std=gnu++17 -fno-exceptions -fno-rtti")

# Where the prepared sources and libraries are. scripts/env.sh exports these;
# the fallbacks are the original layout in the developer's home folder.
macro(tb_path var default)
  if(DEFINED ENV{${var}})
    set(${var} "$ENV{${var}}")
  else()
    set(${var} "${default}")
  endif()
endmacro()
tb_path(RENPY_DIR "$ENV{HOME}/renpy-84")
tb_path(PS2_DIR "$ENV{HOME}/pygame_sdl2-84")
tb_path(SDL2_PVR_DIR "$ENV{HOME}/sdl2-pvr")
tb_path(PVR_INC_DIR "$ENV{HOME}/pvr-include")
tb_path(PVR_STUBS_DIR "$ENV{HOME}/pvr-stubs-flat")
tb_path(PYTHON_LIB "${CMAKE_CURRENT_SOURCE_DIR}/lib/libpython3.11.a")

include_directories(
    "${CMAKE_CURRENT_SOURCE_DIR}/shim"
    "${PVR_INC_DIR}"
    "$ENV{VITASDK}/arm-vita-eabi/include/python3.11"
    "${SDL2_PVR_DIR}/include"
    "${SDL2_PVR_DIR}/include/SDL2"
    "${PS2_DIR}/src"
    "$ENV{VITASDK}/arm-vita-eabi/include"
    "$ENV{VITASDK}/arm-vita-eabi/include/SDL2"
    "$ENV{VITASDK}/arm-vita-eabi/include/freetype2"
    "$ENV{VITASDK}/arm-vita-eabi/include/harfbuzz"
    "$ENV{VITASDK}/arm-vita-eabi/include/assimp"
    "${RENPY_DIR}"
    "${RENPY_DIR}/src"
    "${RENPY_DIR}/tmp/gen3-static"
    "${PS2_DIR}"
    "${PS2_DIR}/gen3-static"
    "${PS2_DIR}/include"
)

# Ren'Py 8.4 cythonized C modules.
file(GLOB RENPY_SRC "${RENPY_DIR}/tmp/gen3-static/*.c")
file(GLOB RENPY_CXX_SRC "${RENPY_DIR}/tmp/gen3-static/*.cc")
# Ren'Py C support sources (src/Setup recipe: renpybidicore, renpysound_core+ffmedia,
# ftsupport, ttgsubtable, core, IMG_savepng, tinyfiledialogs) + assimpio backend.
file(GLOB RENPY_SUPPORT_SRC "${RENPY_DIR}/src/*.c" "${RENPY_DIR}/src/tinyfiledialogs/*.c")
list(APPEND RENPY_CXX_SRC "${RENPY_DIR}/src/assimpio.cc")
# pygame_sdl2 cythonized C modules.
file(GLOB PS2_SRC "${PS2_DIR}/gen3-static/pygame_sdl2.*.c")
# pygame_sdl2 C support sources (alphablit, rotozoom, gfxprimitives, png/jpeg writers).
file(GLOB PS2_SUPPORT_SRC "${PS2_DIR}/src/*.c")

add_executable(eboot.elf
    source/main.c
    shim/decimal_stub.c
    ${RENPY_SRC}
    ${RENPY_SUPPORT_SRC}
    ${RENPY_CXX_SRC}
    ${PS2_SRC}
    ${PS2_SUPPORT_SRC}
)

target_link_libraries(eboot.elf
  # Media stack: circular deps (assimp<->minizip, swscale<->avutil, mp3lame<->mpg123,
  # SDL2_mixer<->PVR libSDL2 iconv). Group resolves everything to a fixed point.
  -Wl,--start-group
  # Our PVR-enabled SDL2 (SDK SDL2_mixer/ttf/image depend on its symbols).
  "${SDL2_PVR_DIR}/lib/libSDL2.a"
  "${PYTHON_LIB}"
  SDL2_mixer
  SDL2_ttf
  SDL2_image
  assimp
  minizip
  ppmd
  zstd
  lzma
  crypto
  ssl
  avformat
  avcodec
  avutil
  swresample
  swscale
  harfbuzz
  freetype
  bz2
  fribidi
  png
  z
  vorbisfile
  vorbis
  ogg
  mpg123
  FLAC
  mikmod
  xmp
  modplug
  opus
  opusfile
  opusurl
  mp3lame
  jpeg
  webp
  webpdemux
  -Wl,--end-group
  # PVR weak stubs.
  "${PVR_STUBS_DIR}/liblibgpu_es4_ext_stub_weak.a"
  "${PVR_STUBS_DIR}/liblibIMGEGL_stub_weak.a"
  "${PVR_STUBS_DIR}/liblibGLESv2_stub_weak.a"
  "${PVR_STUBS_DIR}/liblibGLESv1_CM_stub_weak.a"
  taihen_stub
  SceAppMgr_stub
  SceSysmem_stub
  SceProcessmgr_stub
  SceIme_stub_weak
  SceMotion_stub
  SceCommonDialog_stub
  SceHid_stub
  SceGxm_stub
  SceAudio_stub
  SceAudioIn_stub
  ScePower_stub
  SceDisplay_stub
  SceCtrl_stub
  SceTouch_stub
  SceIofilemgr_stub
  SceNet_stub
  SceNetCtl_stub
  SceSsl_stub
  SceVshBridge_stub
  SceSysmodule_stub
  pthread
  m
  -Wl,--wrap=malloc
  -Wl,--wrap=calloc
  -Wl,--wrap=realloc
  -Wl,--wrap=memalign
  -Wl,--wrap=pthread_condattr_setclock
  -Wl,--wrap=av_ts_make_time_string2
  -Wl,--wrap=SDL_CreateThread
)

vita_create_self(eboot.bin
  eboot.elf
  UNSAFE
  NOASLR
)