cmake_minimum_required(VERSION 3.22)
project(xgba_resident_common C)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
# Reuse the exact same patched core configuration as the existing Android
# tester, never link an unrelated downloaded binary or the GBA-Recomp backend.
add_subdirectory(../tardis-private/app/src/main/cpp existing-android)
get_filename_component(XGBA_ROOT "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
get_target_property(_mgba_defs mgba COMPILE_DEFINITIONS)
# A cross-build of the actual common coordinator is useful for ABI/link
# verification. It is NOT an Android app: shared modes still require Python.
add_executable(xgba_common_coordinator "${XGBA_ROOT}/integration/mgba/xgba_tardis_coordinator.c")
target_compile_definitions(xgba_common_coordinator PRIVATE ${_mgba_defs})
target_include_directories(xgba_common_coordinator PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_ROOT}/upstream/mgba/include" "${CMAKE_BINARY_DIR}/existing-android/upstream-mgba/include")
target_link_libraries(xgba_common_coordinator PRIVATE mgba)
add_library(xgba_bundlecheck SHARED bundlecheck.c)
if(ANDROID)
  target_sources(xgba_bundlecheck PRIVATE bundlecheck_jni.c)
  target_link_options(xgba_bundlecheck PRIVATE "-Wl,-z,max-page-size=16384")
endif()
target_link_libraries(xgba_bundlecheck PRIVATE mgba)
# Host test exercises the exact same library ABI without any game's files.
if(NOT ANDROID)
  add_executable(xgba_bundlecheck_test bundlecheck_test.c)
  target_link_libraries(xgba_bundlecheck_test PRIVATE xgba_bundlecheck)
endif()
