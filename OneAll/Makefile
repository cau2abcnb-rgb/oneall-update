CROSS_COMPILE ?= aarch64-linux-gnu-
CXX = $(CROSS_COMPILE)g++
SYSROOT ?=
TARGET := oneall
SRC := src/main.cpp src/ui.cpp src/ui_extra.cpp src/ui_settings.cpp src/verify.cpp src/app_manager.cpp src/system_monitor.cpp src/wifi.cpp src/ui_wifi.cpp src/pngdec.cpp \
      src/jpegdec.cpp src/imagefile.cpp src/iconstyle.cpp src/ui_bg.cpp src/i18n.cpp src/ui_bird.cpp src/bird_logic.cpp src/guard.cpp src/ui_ai.cpp
CSRC := src/third_party/monocypher.c src/third_party/monocypher-ed25519.c
CC = $(CROSS_COMPILE)gcc
OBJ := $(SRC:.cpp=.o) $(CSRC:.c=.o)
PKG_CONFIG ?= pkg-config
SYSROOT_PKG := $(if $(SYSROOT),PKG_CONFIG_SYSROOT_DIR=$(SYSROOT) PKG_CONFIG_LIBDIR=$(SYSROOT)/usr/lib/aarch64-linux-gnu/pkgconfig:$(SYSROOT)/usr/lib/pkgconfig:$(SYSROOT)/usr/share/pkgconfig,)
SDL_CFLAGS := $(shell $(SYSROOT_PKG) $(PKG_CONFIG) --cflags sdl2 2>/dev/null)
SDL_LIBS := $(shell $(SYSROOT_PKG) $(PKG_CONFIG) --libs sdl2 2>/dev/null)
CPPFLAGS += -Isrc $(if $(SYSROOT),--sysroot=$(SYSROOT)) $(SDL_CFLAGS)
CXXFLAGS ?= -O2 -pipe -std=c++17 -Wall -Wextra -Wpedantic
CXXFLAGS += $(if $(SYSROOT),--sysroot=$(SYSROOT))
LDLIBS += $(SDL_LIBS) $(EXTRA_LDLIBS)

all: $(TARGET)
$(TARGET): $(OBJ)
	$(CXX) $(if $(SYSROOT),--sysroot=$(SYSROOT)) -o $@ $^ $(LDLIBS)
%.o: %.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -MMD -MP -c -o $@ $<
%.o: %.c
	$(CC) -Isrc/third_party -O2 -MMD -MP -c -o $@ $<
-include $(OBJ:.o=.d)
clean:
	rm -f $(OBJ) $(TARGET)
.PHONY: all clean
