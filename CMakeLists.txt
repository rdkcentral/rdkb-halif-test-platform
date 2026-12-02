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

cmake_minimum_required(VERSION 3.10)
project(rdkb_halif_test_platform LANGUAGES C)

include(GNUInstallDirs)
include(CheckCSourceCompiles)
include(CheckSymbolExists)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

# This directory is also the root of the standalone component repository.
# Build against the BSP HAL only; never build or install a replacement HAL.
set(PLATFORM_HAL_LIB "" CACHE FILEPATH "BSP platform HAL library (recipe interface)")
set(PLATFORM_HAL_DEFINITIONS "" CACHE STRING "Additional BSP macros (semicolon-separated)")
set(COMMON_LIB "" CACHE STRING "Additional BSP libraries, including LED manager when enabled")
option(FEATURE_RDKB_LED_MANAGER "Enable platform LED manager adapters" ON)
option(FEATURE_RDKB_THERMAL_MANAGER "Enable platform thermal manager adapters" OFF)
set(NM_TOOL "${CMAKE_NM}" CACHE STRING "Target nm command, optionally with arguments")
set(PLATFORM_HAL_SYMBOLS "" CACHE STRING "Required HAL exports to validate (semicolon-separated)")

# Recipes provide the BSP header directory through CMAKE_C_FLAGS. Decode quoted
# -I paths without changing architecture/sysroot/compiler flags.
separate_arguments(platform_c_flags UNIX_COMMAND "${CMAKE_C_FLAGS}")
set(platform_header_hints "")
set(platform_next_include FALSE)
foreach(flag IN LISTS platform_c_flags)
    if(platform_next_include)
        list(APPEND platform_header_hints "${flag}")
        set(platform_next_include FALSE)
    elseif(flag STREQUAL "-I" OR flag STREQUAL "-isystem")
        set(platform_next_include TRUE)
    elseif(flag MATCHES "^-I(.+)$")
        list(APPEND platform_header_hints "${CMAKE_MATCH_1}")
    endif()
endforeach()
find_path(PLATFORM_HAL_INCLUDE_DIR NAMES platform_hal.h
    HINTS ${platform_header_hints} ${CMAKE_C_IMPLICIT_INCLUDE_DIRECTORIES}
    PATH_SUFFIXES platform ccsp hal)
if(PLATFORM_HAL_LIB)
    set(PLATFORM_HAL_LIBRARY "${PLATFORM_HAL_LIB}")
else()
    find_library(PLATFORM_HAL_LIBRARY NAMES hal_platform platform_hal)
endif()
if(NOT EXISTS "${PLATFORM_HAL_INCLUDE_DIR}/platform_hal.h"
   OR NOT EXISTS "${PLATFORM_HAL_LIBRARY}" OR IS_DIRECTORY "${PLATFORM_HAL_LIBRARY}")
    message(FATAL_ERROR "Platform requires a BSP HAL: set PLATFORM_HAL_LIB (or "
        "PLATFORM_HAL_LIBRARY) and PLATFORM_HAL_INCLUDE_DIR, or stage them in the toolchain sysroot")
endif()
# CMake may classify recipe -I paths as implicit and otherwise omit their
# explicit position ahead of any bundled/local headers.
list(REMOVE_ITEM CMAKE_C_IMPLICIT_INCLUDE_DIRECTORIES "${PLATFORM_HAL_INCLUDE_DIR}")

set(platform_definitions ${PLATFORM_HAL_DEFINITIONS})
set(platform_extra_libraries ${COMMON_LIB})
if(FEATURE_RDKB_LED_MANAGER)
    list(APPEND platform_definitions FEATURE_RDKB_LED_MANAGER)
    # The recipe supplies its resolved LED library in COMMON_LIB. Standalone
    # users may supply LED_MANAGER_LIBRARY or let CMake discover it.
    if(NOT LED_MANAGER_LIBRARY AND NOT COMMON_LIB)
        find_library(LED_MANAGER_LIBRARY NAMES ledmanager libledmanager.so.0.0.0)
    endif()
    if(LED_MANAGER_LIBRARY)
        if(NOT EXISTS "${LED_MANAGER_LIBRARY}" OR IS_DIRECTORY "${LED_MANAGER_LIBRARY}")
            message(FATAL_ERROR "LED_MANAGER_LIBRARY must name an existing BSP library")
        endif()
        list(APPEND platform_extra_libraries "${LED_MANAGER_LIBRARY}")
    elseif(NOT COMMON_LIB)
        message(FATAL_ERROR "LED support requires LED_MANAGER_LIBRARY or the LED library in COMMON_LIB")
    endif()
endif()
if(FEATURE_RDKB_THERMAL_MANAGER)
    list(APPEND platform_definitions FEATURE_RDKB_THERMAL_MANAGER)
endif()
list(REMOVE_DUPLICATES platform_definitions)

# Optional upstream symbol-list validation. Use target nm; do not run target
# executables while cross compiling. nm's dynamic mode also handles stripped SOs.
if(PLATFORM_HAL_SYMBOLS)
    if(NOT NM_TOOL)
        message(FATAL_ERROR "PLATFORM_HAL_SYMBOLS requires NM_TOOL or CMAKE_NM")
    endif()
    separate_arguments(platform_nm UNIX_COMMAND "${NM_TOOL}")
    execute_process(COMMAND ${platform_nm} -D --defined-only "${PLATFORM_HAL_LIBRARY}"
        RESULT_VARIABLE platform_nm_rc OUTPUT_VARIABLE platform_exports ERROR_QUIET)
    if(NOT platform_nm_rc EQUAL 0)
        execute_process(COMMAND ${platform_nm} -g --defined-only "${PLATFORM_HAL_LIBRARY}"
            RESULT_VARIABLE platform_nm_rc OUTPUT_VARIABLE platform_exports ERROR_QUIET)
    endif()
    if(NOT platform_nm_rc EQUAL 0)
        message(FATAL_ERROR "Cannot inspect BSP platform HAL exports with NM_TOOL")
    endif()
    foreach(symbol IN LISTS PLATFORM_HAL_SYMBOLS)
        if(NOT platform_exports MATCHES "[ \t]${symbol}(@[^ \t\r\n]+)?([\r\n]|$)")
            message(FATAL_ERROR "${PLATFORM_HAL_LIBRARY} does not export ${symbol}")
        endif()
    endforeach()
endif()

# Function scope keeps probe settings out of the parent/toolchain context.
function(platform_detect_capabilities)
    set(CMAKE_REQUIRED_INCLUDES "${PLATFORM_HAL_INCLUDE_DIR}")
    set(CMAKE_REQUIRED_LIBRARIES "${PLATFORM_HAL_LIBRARY}" ${platform_extra_libraries})
    set(CMAKE_REQUIRED_DEFINITIONS "")
    foreach(definition IN LISTS platform_definitions)
        list(APPEND CMAKE_REQUIRED_DEFINITIONS "-D${definition}")
    endforeach()
    # A static-library try_compile would miss absent HAL exports.
    set(CMAKE_TRY_COMPILE_TARGET_TYPE EXECUTABLE)
    unset(PLATFORM_HAL_HAS_DHCP_OPTIONS)
    unset(PLATFORM_HAL_HAS_DHCP_OPTIONS CACHE)
    check_c_source_compiles([=[
#include <stddef.h>
#include "platform_hal.h"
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
]=] PLATFORM_HAL_HAS_DHCP_OPTIONS)
    set(capabilities "")
    if(PLATFORM_HAL_HAS_DHCP_OPTIONS)
        list(APPEND capabilities VTS_PLATFORM_HAS_DHCP_OPTIONS)
    else()
        message(STATUS "Platform DHCP options APIs unavailable; omitting their adapters")
    endif()

    # These guards already exist in the dispatcher. Enable an adapter only when
    # the selected header declares its API and the selected libraries link it.
    set(optional_apis
        "GET_RPM|platform_hal_getRPM"
        "GET_ROTOR_LOCK|platform_hal_getRotorLock"
        "SET_FAN_MAX_OVERRIDE|platform_hal_setFanMaxOverride"
        "START_MACSEC|platform_hal_StartMACsec"
        "STOP_MACSEC|platform_hal_StopMACsec"
        "GET_MEMORY_PATHS|platform_hal_GetMemoryPaths"
        "SET_LOW_POWER_MODE_STATE|platform_hal_SetLowPowerModeState"
        "QOS_APPLY|platform_hal_qos_apply")
    if(FEATURE_RDKB_LED_MANAGER)
        list(APPEND optional_apis "GET_LED|platform_hal_getLed")
    endif()
    foreach(api IN LISTS optional_apis)
        string(REPLACE "|" ";" fields "${api}")
        list(GET fields 0 capability)
        list(GET fields 1 symbol)
        set(result "PLATFORM_HAL_HAS_${capability}")
        unset(${result})
        unset(${result} CACHE)
        check_symbol_exists("${symbol}" "platform_hal.h" ${result})
        if(${result})
            list(APPEND capabilities "VTS_PLATFORM_HAS_${capability}")
        endif()
    endforeach()
    set(platform_capability_definitions "${capabilities}" PARENT_SCOPE)
endfunction()
platform_detect_capabilities()

add_library(platform_transport STATIC dispatcher/src/vl_transport.c)
target_include_directories(platform_transport PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/cli"
    "${CMAKE_CURRENT_SOURCE_DIR}/dispatcher/include")
# The descriptor lives in platform_vl_main.c; main() there is VL_SERVER-only.
add_executable(platform_vl_cli cli/platform_vl_cli.c dispatcher/src/platform_vl_main.c)
target_link_libraries(platform_vl_cli PRIVATE platform_transport)

add_executable(platform_vl
    dispatcher/src/platform_vl_main.c
    dispatcher/src/vl_server.c
    dispatcher/src/platformhal_apis.c)
target_include_directories(platform_vl BEFORE PRIVATE "${PLATFORM_HAL_INCLUDE_DIR}")
target_compile_definitions(platform_vl PRIVATE VL_SERVER
    ${platform_definitions} ${platform_capability_definitions})
target_link_libraries(platform_vl PRIVATE platform_transport
    "${PLATFORM_HAL_LIBRARY}" ${platform_extra_libraries})

# Build filenames match vts-platform.bb; standalone installation uses the same
# public names as that recipe. BSP HAL libraries are never installed here.
install(PROGRAMS "$<TARGET_FILE:platform_vl_cli>"
    DESTINATION "${CMAKE_INSTALL_BINDIR}" RENAME platform_cli)
install(TARGETS platform_vl RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}")
