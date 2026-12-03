# If not stated otherwise in this file or this component's LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# nostdinc keeps BSP includes ahead of local includes; no config.h is used.
AM_CPPFLAGS = -I"$(srcdir)/cli" -I"$(srcdir)/dispatcher/include"

noinst_LIBRARIES = libplatform_transport.a
libplatform_transport_a_SOURCES = dispatcher/src/vl_transport.c
noinst_HEADERS = cli/vl_generic.h dispatcher/include/vl_common.h \
    dispatcher/include/platformhal_apis.h

# The shared descriptor is compiled separately for CLI and server.
noinst_PROGRAMS = platform_vl_cli
platform_vl_cli_SOURCES = cli/platform_vl_cli.c dispatcher/src/platform_vl_main.c
platform_vl_cli_CPPFLAGS = $(AM_CPPFLAGS)
platform_vl_cli_LDADD = libplatform_transport.a

bin_PROGRAMS = platform_vl
platform_vl_SOURCES = dispatcher/src/platform_vl_main.c \
    dispatcher/src/vl_server.c dispatcher/src/platformhal_apis.c
platform_vl_CPPFLAGS = $(PLATFORM_HAL_CPPFLAGS) $(AM_CPPFLAGS) \
    -DVL_SERVER $(PLATFORM_SERVER_DEFINITIONS)
platform_vl_LDADD = libplatform_transport.a $(PLATFORM_HAL_LIBS)

# Match the existing build filename and install only its public CLI name.
install-exec-local: platform_vl_cli$(EXEEXT)
  $(MKDIR_P) "$(DESTDIR)$(bindir)"
  $(INSTALL_PROGRAM) platform_vl_cli$(EXEEXT) "$(DESTDIR)$(bindir)/platform_cli$(EXEEXT)"

uninstall-local:
  rm -f "$(DESTDIR)$(bindir)/platform_cli$(EXEEXT)"

# The HAL and the internal transport archive are never installed.
EXTRA_DIST = LICENSE

 
