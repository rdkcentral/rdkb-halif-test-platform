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

AC_PREREQ([2.69])
AC_INIT([rdkb-halif-test-platform], [1.0])
AC_CONFIG_SRCDIR([dispatcher/src/platformhal_apis.c])
AC_CONFIG_AUX_DIR([build-aux])
AM_INIT_AUTOMAKE([foreign subdir-objects -Wall nostdinc])
AC_PROG_CC
AM_PROG_AR
AC_PROG_RANLIB
AC_PROG_INSTALL
AC_CHECK_TOOL([NM], [nm], [:])

CFLAGS="$CFLAGS -std=c11"
AC_MSG_CHECKING([for ISO C11 support])
AC_COMPILE_IFELSE([AC_LANG_SOURCE([[
#if !defined(__STDC_VERSION__) || __STDC_VERSION__ < 201112L
#error ISO C11 is required
#endif
_Static_assert(_Generic(1, int: 1, default: 0), "C11 required");
int main(void) { return 0; }
]])], [AC_MSG_RESULT([yes])],
    [AC_MSG_FAILURE([a compiler supporting -std=c11 is required])])

AC_ARG_VAR([PLATFORM_HAL_LIB], [BSP HAL file; takes precedence over PLATFORM_HAL_LIBRARY])
AC_ARG_VAR([PLATFORM_HAL_LIBRARY], [legacy BSP HAL file override])
AC_ARG_VAR([PLATFORM_HAL_INCLUDE_DIR], [directory containing BSP platform_hal.h])
AC_ARG_VAR([PLATFORM_HAL_DEFINITIONS], [server-only definitions, separated by semicolons, without -D])
AC_ARG_VAR([COMMON_LIB], [additional server libraries including LED manager, separated by semicolons])
AC_ARG_VAR([LED_MANAGER_LIBRARY], [explicit BSP LED manager library file])
AC_ARG_VAR([NM_TOOL], [target nm command, optionally with arguments; defaults to NM])
AC_ARG_VAR([PLATFORM_HAL_SYMBOLS], [optional required HAL exports, separated by semicolons])
AC_ARG_ENABLE([led-manager],
    [AS_HELP_STRING([--disable-led-manager], [disable LED manager adapters (default: enabled)])],
    [], [enable_led_manager=yes])
AC_ARG_ENABLE([thermal-manager],
    [AS_HELP_STRING([--enable-thermal-manager], [enable thermal manager adapters (default: no)])],
    [], [enable_thermal_manager=no])
AS_CASE([$enable_led_manager], [yes|no], [],
    [AC_MSG_ERROR([--enable-led-manager accepts only yes or no])])
AS_CASE([$enable_thermal_manager], [yes|no], [],
    [AC_MSG_ERROR([--enable-thermal-manager accepts only yes or no])])

# Self-contained helpers. All authored configuration logic stays in this file.
vts_quote () {
    printf '"%s"' "$(printf '%s' "[$]1" | sed 's/[[\\$`"]]/\\&/g')"
}
vts_absolute () {
    (cd "$(dirname "[$]1")" && printf '%s/%s\n' "$PWD" "$(basename "[$]1")")
}
vts_find_library () {
    for vts_name in "[$]@"; do
        for vts_ext in so a; do
            vts_file=$(eval "$CC $CFLAGS $CPPFLAGS $LDFLAGS -print-file-name=lib$vts_name.$vts_ext" 2>/dev/null)
            if test -f "$vts_file"; then
                vts_absolute "$vts_file"
                return 0
            fi
        done
    done
    return 1
}
vts_find_header () {
    vts_header=[$]1
    shift
    for vts_suffix in "" "[$]@"; do
        vts_include=${vts_suffix:+$vts_suffix/}$vts_header
        vts_path=$(
            printf '#include <%s>\n' "$vts_include" |
                eval "$CC $CPPFLAGS $CFLAGS -E -x c -" 2>/dev/null |
                sed -n 's/^# [[0-9]][[0-9]]* "\(.*\)".*/\1/p' |
                while IFS= read -r vts_marker; do
                    case "$vts_marker" in
                        */"$vts_header")
                            if test -f "$vts_marker"; then
                                vts_absolute "$vts_marker"
                                break
                            fi ;;
                    esac
                done
        )
        if test -n "$vts_path"; then
            dirname "$vts_path"
            return 0
        fi
    done
    return 1
}
vts_definitions () (
    IFS=';'
    set -f
    for vts_item in [$]1; do
        test -z "$vts_item" || { vts_quote "-D$vts_item"; printf ' '; }
    done
)
vts_libraries () (
    IFS=';'
    set -f
    for vts_item in [$]1; do
        test -n "$vts_item" || continue
        case "$vts_item" in
            -*) ;;
            */*|*.a|*.so|*.so.*)
                vts_item=$(vts_absolute "$vts_item") || exit 1 ;;
            *) vts_item="-l$vts_item" ;;
        esac
        vts_quote "$vts_item"
        printf ' '
    done
)

test -n "$PLATFORM_HAL_INCLUDE_DIR" ||
    PLATFORM_HAL_INCLUDE_DIR=$(vts_find_header platform_hal.h platform ccsp hal)
test -n "$PLATFORM_HAL_LIB" || PLATFORM_HAL_LIB=$PLATFORM_HAL_LIBRARY
test -n "$PLATFORM_HAL_LIB" ||
    PLATFORM_HAL_LIB=$(vts_find_library hal_platform platform_hal)
AS_IF([test ! -f "$PLATFORM_HAL_INCLUDE_DIR/platform_hal.h" ||
       test ! -f "$PLATFORM_HAL_LIB"],
    [AC_MSG_ERROR([Platform requires a BSP HAL: set PLATFORM_HAL_LIB and PLATFORM_HAL_INCLUDE_DIR, or supply toolchain search paths])])
PLATFORM_HAL_LIB=$(vts_absolute "$PLATFORM_HAL_LIB")
PLATFORM_HAL_INCLUDE_DIR=$(cd "$PLATFORM_HAL_INCLUDE_DIR" && pwd)
PLATFORM_HAL_CPPFLAGS="-I$(vts_quote "$PLATFORM_HAL_INCLUDE_DIR")"
PLATFORM_HAL_LIBS="$(vts_quote "$PLATFORM_HAL_LIB") $(vts_libraries "$COMMON_LIB")"
PLATFORM_SERVER_DEFINITIONS=$(vts_definitions "$PLATFORM_HAL_DEFINITIONS")

AS_IF([test "$enable_led_manager" = yes], [
    PLATFORM_SERVER_DEFINITIONS="$PLATFORM_SERVER_DEFINITIONS -DFEATURE_RDKB_LED_MANAGER"
    AS_IF([test -z "$LED_MANAGER_LIBRARY" && test -z "$COMMON_LIB"], [
        LED_MANAGER_LIBRARY=$(vts_find_library ledmanager)
        AS_IF([test -z "$LED_MANAGER_LIBRARY"], [
            vts_led=$(eval "$CC $CFLAGS $CPPFLAGS $LDFLAGS -print-file-name=libledmanager.so.0.0.0" 2>/dev/null)
            test ! -f "$vts_led" || LED_MANAGER_LIBRARY=$vts_led
        ])
    ])
    AS_IF([test -n "$LED_MANAGER_LIBRARY"], [
        AS_IF([test ! -f "$LED_MANAGER_LIBRARY"],
            [AC_MSG_ERROR([LED_MANAGER_LIBRARY must name an existing BSP library])])
        LED_MANAGER_LIBRARY=$(vts_absolute "$LED_MANAGER_LIBRARY")
        PLATFORM_HAL_LIBS="$PLATFORM_HAL_LIBS $(vts_quote "$LED_MANAGER_LIBRARY")"
    ], [test -z "$COMMON_LIB"], [
        AC_MSG_ERROR([LED support requires LED_MANAGER_LIBRARY or the LED library in COMMON_LIB])
    ])
])
AS_IF([test "$enable_thermal_manager" = yes],
    [PLATFORM_SERVER_DEFINITIONS="$PLATFORM_SERVER_DEFINITIONS -DFEATURE_RDKB_THERMAL_MANAGER"])

# Optional export validation uses the target nm, never a target executable.
AS_IF([test -n "$PLATFORM_HAL_SYMBOLS"], [
    test -n "$NM_TOOL" || NM_TOOL=$NM
    AS_IF([test -z "$NM_TOOL" || test "$NM_TOOL" = :],
        [AC_MSG_ERROR([PLATFORM_HAL_SYMBOLS requires NM_TOOL or NM])])
    vts_library_arg=$(vts_quote "$PLATFORM_HAL_LIB")
    case "$PLATFORM_HAL_LIB" in
        *.a)
            vts_exports=$(eval "$NM_TOOL -g --defined-only $vts_library_arg" 2>/dev/null) ||
                AC_MSG_ERROR([cannot inspect BSP platform HAL exports with NM_TOOL])
            ;;
        *)
            vts_exports=$(eval "$NM_TOOL -D --defined-only $vts_library_arg" 2>/dev/null) ||
                vts_exports=$(eval "$NM_TOOL -g --defined-only $vts_library_arg" 2>/dev/null) ||
                AC_MSG_ERROR([cannot inspect BSP platform HAL exports with NM_TOOL])
            ;;
    esac
    vts_export_names=$(printf '%s\n' "$vts_exports" | awk '{print $NF}' | sed 's/@.*//')
    vts_saved_IFS=$IFS
    IFS=';'
    for vts_symbol in $PLATFORM_HAL_SYMBOLS; do
        test -n "$vts_symbol" || continue
        printf '%s\n' "$vts_export_names" | grep -F -x -e "$vts_symbol" >/dev/null ||
            AC_MSG_ERROR([$PLATFORM_HAL_LIB does not export $vts_symbol])
    done
    IFS=$vts_saved_IFS
])

# Preserve user globals. Only server probes see the selected HAL and features.
# Expanded command strings preserve quoted BSP paths when Autoconf evals them.
vts_saved_CPPFLAGS=$CPPFLAGS
vts_saved_LIBS=$LIBS
vts_saved_ac_compile=$ac_compile
vts_saved_ac_link=$ac_link
CPPFLAGS="$PLATFORM_HAL_CPPFLAGS $PLATFORM_SERVER_DEFINITIONS $CPPFLAGS"
LIBS="$PLATFORM_HAL_LIBS $LIBS"
ac_compile="$CC -c $CFLAGS $CPPFLAGS conftest.$ac_ext >&AS_MESSAGE_LOG_FD"
ac_link="$CC -o conftest$ac_exeext $CFLAGS $CPPFLAGS $LDFLAGS conftest.$ac_ext $LIBS >&AS_MESSAGE_LOG_FD"

# Deliberately uncached: changing the BSP must refresh all capability decisions.
AC_MSG_CHECKING([for compatible DHCP option types, signatures and HAL exports])
AC_LINK_IFELSE([AC_LANG_SOURCE([[
#include <stddef.h>
#include <platform_hal.h>
int main(void) {
    dhcp_opt_list *req = NULL, *send = NULL;
    typedef INT (*dhcp_getter)(dhcp_opt_list **, dhcp_opt_list **);
    _Static_assert(_Generic(&platform_hal_GetDhcpv4_Options,
        dhcp_getter: 1, default: 0), "Incompatible DHCPv4 signature");
    _Static_assert(_Generic(&platform_hal_GetDhcpv6_Options,
        dhcp_getter: 1, default: 0), "Incompatible DHCPv6 signature");
    dhcp_getter volatile v4 = platform_hal_GetDhcpv4_Options;
    dhcp_getter volatile v6 = platform_hal_GetDhcpv6_Options;
    return v4(&req, &send) + v6(&req, &send);
}
]])], [
    AC_MSG_RESULT([yes])
    PLATFORM_SERVER_DEFINITIONS="$PLATFORM_SERVER_DEFINITIONS -DVTS_PLATFORM_HAS_DHCP_OPTIONS"
], [
    AC_MSG_RESULT([no; omitting DHCP option adapters])
])

# The volatile address forces a link reference as well as a header declaration.
m4_define([VTS_PLATFORM_CHECK_API], [
    AC_MSG_CHECKING([whether platform_hal.h declares and the BSP links $2])
    AC_LINK_IFELSE([AC_LANG_PROGRAM([[#include <platform_hal.h>]], [[
        void (*volatile api)(void) = (void (*)(void)) &$2;
        return api == 0;
    ]])], [
        AC_MSG_RESULT([yes])
        PLATFORM_SERVER_DEFINITIONS="$PLATFORM_SERVER_DEFINITIONS -DVTS_PLATFORM_HAS_$1"
    ], [AC_MSG_RESULT([no])])
])
VTS_PLATFORM_CHECK_API([GET_RPM], [platform_hal_getRPM])
VTS_PLATFORM_CHECK_API([GET_ROTOR_LOCK], [platform_hal_getRotorLock])
VTS_PLATFORM_CHECK_API([SET_FAN_MAX_OVERRIDE], [platform_hal_setFanMaxOverride])
VTS_PLATFORM_CHECK_API([START_MACSEC], [platform_hal_StartMACsec])
VTS_PLATFORM_CHECK_API([STOP_MACSEC], [platform_hal_StopMACsec])
VTS_PLATFORM_CHECK_API([GET_MEMORY_PATHS], [platform_hal_GetMemoryPaths])
VTS_PLATFORM_CHECK_API([SET_LOW_POWER_MODE_STATE], [platform_hal_SetLowPowerModeState])
VTS_PLATFORM_CHECK_API([QOS_APPLY], [platform_hal_qos_apply])
AS_IF([test "$enable_led_manager" = yes], [
    VTS_PLATFORM_CHECK_API([GET_LED], [platform_hal_getLed])
])

CPPFLAGS=$vts_saved_CPPFLAGS
LIBS=$vts_saved_LIBS
ac_compile=$vts_saved_ac_compile
ac_link=$vts_saved_ac_link
AC_SUBST([PLATFORM_HAL_CPPFLAGS])
AC_SUBST([PLATFORM_HAL_LIBS])
AC_SUBST([PLATFORM_SERVER_DEFINITIONS])
AC_CONFIG_FILES([Makefile])
AC_OUTPUT


