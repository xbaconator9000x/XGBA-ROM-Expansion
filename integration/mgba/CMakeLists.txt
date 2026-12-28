cmake_minimum_required(VERSION 3.16)
project(XGBA_R7_mGBA_core C)

# Builds the actual pinned mGBA library with an optional per-instance guest
# mailbox in its native GBA memory.c read/write path. It is not a test-only
# host-side injection wrapper. The emulator is otherwise standard.
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(BUILD_QT OFF CACHE BOOL "" FORCE)
set(BUILD_SDL OFF CACHE BOOL "" FORCE)
set(BUILD_LIBRETRO OFF CACHE BOOL "" FORCE)
set(BUILD_TEST OFF CACHE BOOL "" FORCE)
set(BUILD_STATIC ON CACHE BOOL "" FORCE)
set(BUILD_SHARED OFF CACHE BOOL "" FORCE)
set(BUILD_HEADLESS OFF CACHE BOOL "" FORCE)
set(ENABLE_SCRIPTING OFF CACHE BOOL "" FORCE)
set(BUILD_PYTHON OFF CACHE BOOL "" FORCE)
set(USE_PNG ON CACHE BOOL "" FORCE)  # R8: real framebuffer screenshot via libpng
set(USE_ZLIB OFF CACHE BOOL "" FORCE)
set(ENABLE_GDB_STUB OFF CACHE BOOL "" FORCE)

get_filename_component(XGBA_ROOT "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
set(XGBA_MGBA_CHECKOUT "${XGBA_ROOT}/upstream/mgba"
    CACHE PATH "Pinned patched native mGBA checkout")
if(NOT EXISTS "${XGBA_MGBA_CHECKOUT}/.git")
    message(FATAL_ERROR "Pinned mGBA checkout missing")
endif()

add_subdirectory("${XGBA_MGBA_CHECKOUT}" upstream-mgba)
if(NOT TARGET mgba)
    message(FATAL_ERROR "Pinned mGBA native library target unavailable")
endif()
target_sources(mgba PRIVATE
    "${XGBA_ROOT}/integration/mgba/xgba_mgba_device.c"
    "${XGBA_ROOT}/tools/xgba_resource_mgba_adapter.c"
)
target_include_directories(mgba PRIVATE
    "${XGBA_ROOT}/integration/mgba")

add_executable(xgba-mgba-headless
    "${XGBA_ROOT}/integration/mgba/xgba_mgba_headless.c")
target_link_libraries(xgba-mgba-headless PRIVATE mgba)
get_target_property(_mgba_defs mgba COMPILE_DEFINITIONS)
if(NOT _mgba_defs)
    message(FATAL_ERROR "Pinned mGBA native compile definitions unavailable")
endif()
target_compile_definitions(xgba-mgba-headless PRIVATE ${_mgba_defs})
target_include_directories(xgba-mgba-headless PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")
install(TARGETS xgba-mgba-headless RUNTIME DESTINATION bin)

# Opt-in native request-only acceptance, not the release frontend or transfer coordinator.
add_executable(xgba-tardis-native-request-probe "${XGBA_ROOT}/integration/mgba/xgba_tardis_native_request_probe.c")
target_link_libraries(xgba-tardis-native-request-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-native-request-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-native-request-probe PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Real guest-triggered local FireRed mount with suspended H&S source.
# Developer acceptance only; not a production shared-save coordinator.
add_executable(xgba-tardis-first-trip "${XGBA_ROOT}/integration/mgba/xgba_tardis_first_trip.c")
target_link_libraries(xgba-tardis-first-trip PRIVATE mgba)
target_compile_definitions(xgba-tardis-first-trip PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-first-trip PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Real native return guest request from a reviewed local FireRed source build.
add_executable(xgba-tardis-return-probe "${XGBA_ROOT}/integration/mgba/xgba_tardis_return_probe.c")
target_link_libraries(xgba-tardis-return-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-return-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-return-probe PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Native shadow visual regression on a fixed-time exact local fixture.
add_executable(xgba-tardis-shadow-probe "${XGBA_ROOT}/integration/mgba/xgba_tardis_shadow_probe.c")
target_link_libraries(xgba-tardis-shadow-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-shadow-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-shadow-probe PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Real third-campaign guest-directed native Emerald Expansion return.
add_executable(xgba-tardis-emerald-probe "${XGBA_ROOT}/integration/mgba/xgba_tardis_emerald_probe.c")
target_link_libraries(xgba-tardis-emerald-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-emerald-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-emerald-probe PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")


# Actual direct Hoenn <-> Kanto guest routes; no Johto core in this witness.
add_executable(xgba-tardis-direct-probe "${XGBA_ROOT}/integration/mgba/xgba_tardis_direct_probe.c")
target_link_libraries(xgba-tardis-direct-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-direct-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-direct-probe PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")
add_executable(xgba-tardis-coordinator "${XGBA_ROOT}/integration/mgba/xgba_tardis_coordinator.c")
target_link_libraries(xgba-tardis-coordinator PRIVATE mgba)
target_compile_definitions(xgba-tardis-coordinator PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-coordinator PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Scoped H&S live bag projection test; requires private diagnostic fixture.
add_executable(xgba-tardis-hns-bag-native-probe "${XGBA_ROOT}/tests/xgba_tardis_hns_bag_native_probe.c")
target_link_libraries(xgba-tardis-hns-bag-native-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-hns-bag-native-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-hns-bag-native-probe PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

add_executable(xgba-tardis-fr-bag-native-probe "${XGBA_ROOT}/tests/xgba_tardis_fr_bag_native_probe.c")
target_link_libraries(xgba-tardis-fr-bag-native-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-fr-bag-native-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-fr-bag-native-probe PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Developer witness: actual same-mounted FR diagnostic first-arrival, private inputs.
add_executable(xgba-tardis-fr-first-live-probe "${XGBA_ROOT}/tests/xgba_tardis_fr_first_live_probe.c")
target_link_libraries(xgba-tardis-fr-first-live-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-fr-first-live-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-fr-first-live-probe PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Source-only checkpoint diagnostics. The replay requires private local exact
# inputs; the mock target exercises the planner without any ROM or save.
add_executable(xgba-tardis-r40-three-resident "${XGBA_ROOT}/tests/xgba_tardis_r40_three_resident.c")
add_executable(xgba-tardis-r40-live-plan-test "${XGBA_ROOT}/tests/xgba_tardis_r40_live_plan_test.c")
foreach(target IN ITEMS xgba-tardis-r40-three-resident xgba-tardis-r40-live-plan-test)
    target_link_libraries(${target} PRIVATE mgba)
    target_compile_definitions(${target} PRIVATE ${_mgba_defs})
    target_include_directories(${target} PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")
endforeach()

# R44: private native Hoenn first-arrival and authenticated guest-request witness.
add_executable(xgba-tardis-ee-r44-native-probe "${XGBA_ROOT}/tests/xgba_tardis_ee_r44_native_probe.c")
target_link_libraries(xgba-tardis-ee-r44-native-probe PRIVATE mgba)
target_compile_definitions(xgba-tardis-ee-r44-native-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-ee-r44-native-probe PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# R46: direct native Johto-Hoenn-Johto resident journey, private fixture only.
add_executable(xgba-tardis-r46-two-resident "${XGBA_ROOT}/tests/xgba_tardis_r46_two_resident.c")
target_link_libraries(xgba-tardis-r46-two-resident PRIVATE mgba)
target_compile_definitions(xgba-tardis-r46-two-resident PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-r46-two-resident PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# R47: joined Johto -> Hoenn -> gated Unbound -> Johto resident journey.
add_executable(xgba-tardis-r47-three-resident "${XGBA_ROOT}/tests/xgba_tardis_r47_three_resident.c")
target_link_libraries(xgba-tardis-r47-three-resident PRIVATE mgba)
target_compile_definitions(xgba-tardis-r47-three-resident PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-r47-three-resident PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# R48: production coordinator adapter and real staged-ledger failure tests.
add_executable(xgba-tardis-r48-transaction-test "${XGBA_ROOT}/tests/xgba_tardis_r48_coordinator_transaction_test.c")
target_link_libraries(xgba-tardis-r48-transaction-test PRIVATE mgba)
target_compile_definitions(xgba-tardis-r48-transaction-test PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-r48-transaction-test PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# R49: exact natural Odyssey resident planner with multi-sector native PC.
add_executable(xgba-tardis-r49-odyssey-live-test "${XGBA_ROOT}/tests/xgba_tardis_r49_odyssey_live_test.c")
target_link_libraries(xgba-tardis-r49-odyssey-live-test PRIVATE mgba)
target_compile_definitions(xgba-tardis-r49-odyssey-live-test PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-r49-odyssey-live-test PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# R50: joined four resident campaign proof; private user-owned inputs only.
add_executable(xgba-tardis-r50-four-resident "${XGBA_ROOT}/tests/xgba_tardis_r50_four_resident.c")
target_link_libraries(xgba-tardis-r50-four-resident PRIVATE mgba)
target_compile_definitions(xgba-tardis-r50-four-resident PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-r50-four-resident PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# R51: joined five resident stock FireRed plus four previous exact worlds.
add_executable(xgba-tardis-r51-five-resident "${XGBA_ROOT}/tests/xgba_tardis_r51_five_resident.c")
target_link_libraries(xgba-tardis-r51-five-resident PRIVATE mgba)
target_compile_definitions(xgba-tardis-r51-five-resident PRIVATE ${_mgba_defs})
target_include_directories(xgba-tardis-r51-five-resident PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Private two-origin Radical Red diagnostic, not a production transfer path.
add_executable(xgba-foreign-rr-battle-diagnostic "${XGBA_ROOT}/tests/xgba_foreign_rr_battle_diagnostic_probe.c")
target_link_libraries(xgba-foreign-rr-battle-diagnostic PRIVATE mgba)
target_compile_definitions(xgba-foreign-rr-battle-diagnostic PRIVATE ${_mgba_defs})
target_include_directories(xgba-foreign-rr-battle-diagnostic PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

add_executable(xgba-rr-resident-showcase "${XGBA_ROOT}/tests/xgba_rr_resident_showcase_probe.c")
target_link_libraries(xgba-rr-resident-showcase PRIVATE mgba)
target_compile_definitions(xgba-rr-resident-showcase PRIVATE ${_mgba_defs})
target_include_directories(xgba-rr-resident-showcase PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

add_executable(xgba-rr-resident-town "${XGBA_ROOT}/tests/xgba_rr_resident_town_probe.c")
target_link_libraries(xgba-rr-resident-town PRIVATE mgba)
target_compile_definitions(xgba-rr-resident-town PRIVATE ${_mgba_defs})
target_include_directories(xgba-rr-resident-town PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")
add_executable(xgba-ghost-foreign-summary "${XGBA_ROOT}/tests/xgba_ghost_foreign_summary_probe.c")
target_link_libraries(xgba-ghost-foreign-summary PRIVATE mgba)
target_compile_definitions(xgba-ghost-foreign-summary PRIVATE ${_mgba_defs})
target_include_directories(xgba-ghost-foreign-summary PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Exact private Ghost -> RR post-battle resident return witness.
add_executable(xgba-ghost-postbattle-rr-resident "${XGBA_ROOT}/tests/xgba_ghost_postbattle_rr_resident.c")
target_link_libraries(xgba-ghost-postbattle-rr-resident PRIVATE mgba)
target_compile_definitions(xgba-ghost-postbattle-rr-resident PRIVATE ${_mgba_defs})
target_include_directories(xgba-ghost-postbattle-rr-resident PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Exact private evolved Quilava -> origin RR resident continuation.
add_executable(xgba-ghost-evolved-rr-resident "${XGBA_ROOT}/tests/xgba_ghost_evolved_rr_resident.c")
target_link_libraries(xgba-ghost-evolved-rr-resident PRIVATE mgba)
target_compile_definitions(xgba-ghost-evolved-rr-resident PRIVATE ${_mgba_defs})
target_include_directories(xgba-ghost-evolved-rr-resident PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Exact private Radical Red native PC custody witness.
add_executable(xgba-rr-foreign-pc "${XGBA_ROOT}/tests/xgba_rr_foreign_pc_probe.c")
target_link_libraries(xgba-rr-foreign-pc PRIVATE mgba)
target_compile_definitions(xgba-rr-foreign-pc PRIVATE ${_mgba_defs})
target_include_directories(xgba-rr-foreign-pc PRIVATE "${XGBA_ROOT}/integration/mgba" "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Disposable exact native trainer ownership/badge decision diagnostic.
add_executable(xgba-trainer-identity-native-probe "${XGBA_ROOT}/tests/xgba_trainer_identity_native_probe.c")
target_link_libraries(xgba-trainer-identity-native-probe PRIVATE mgba)
target_compile_definitions(xgba-trainer-identity-native-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-trainer-identity-native-probe PRIVATE "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")
add_executable(xgba-trainer-first-visit-cold-probe "${XGBA_ROOT}/tests/xgba_trainer_first_visit_cold_probe.c")
target_link_libraries(xgba-trainer-first-visit-cold-probe PRIVATE mgba)
target_compile_definitions(xgba-trainer-first-visit-cold-probe PRIVATE ${_mgba_defs})
target_include_directories(xgba-trainer-first-visit-cold-probe PRIVATE "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Exact owner-private R104 one-way Ghost -> Hoenn resident acceptance only.
add_executable(xgba-r104-hoenn-resident EXCLUDE_FROM_ALL
    "${XGBA_ROOT}/integration/mgba/xgba_r104_hoenn_resident.c")
target_link_libraries(xgba-r104-hoenn-resident PRIVATE mgba)
target_compile_definitions(xgba-r104-hoenn-resident PRIVATE ${_mgba_defs})
target_include_directories(xgba-r104-hoenn-resident PRIVATE
    "${XGBA_ROOT}/integration/mgba"
    "${XGBA_MGBA_CHECKOUT}/include"
    "${CMAKE_BINARY_DIR}/upstream-mgba/include")

# Direct native mCore shared-PC host (no libretro singleton).
add_library(xgba_pc_core SHARED EXCLUDE_FROM_ALL xgba_pc_core.c)
target_compile_definitions(xgba_pc_core PRIVATE ${_mgba_defs})
target_include_directories(xgba_pc_core PRIVATE "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")
target_link_libraries(xgba_pc_core PRIVATE mgba)
add_executable(xgba_pc_core_smoke EXCLUDE_FROM_ALL "${XGBA_ROOT}/tests/xgba_pc_core_smoke.c")
target_compile_definitions(xgba_pc_core_smoke PRIVATE ${_mgba_defs})
target_include_directories(xgba_pc_core_smoke PRIVATE "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")
target_link_libraries(xgba_pc_core_smoke PRIVATE mgba)

# Trusted desktop paired-owner entry point. The public visual manifest
# remains unchanged; no fixture-only symbols are included.
add_library(xgba_resident_pc SHARED EXCLUDE_FROM_ALL xgba_tardis_coordinator.c)
target_compile_definitions(xgba_resident_pc PRIVATE ${_mgba_defs} XGBA_VISUAL_API=1)
target_include_directories(xgba_resident_pc PRIVATE "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")
target_link_libraries(xgba_resident_pc PRIVATE mgba)

add_executable(xgba_resident_pc_handoff_native EXCLUDE_FROM_ALL "${XGBA_ROOT}/tests/xgba_resident_pc_handoff_native.c")
target_compile_definitions(xgba_resident_pc_handoff_native PRIVATE ${_mgba_defs})
target_include_directories(xgba_resident_pc_handoff_native PRIVATE "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include")
target_link_libraries(xgba_resident_pc_handoff_native PRIVATE mgba)

# Optional Linux JDK verification of the same JNI source used by Android.
# The fixture opener is a separate test-only symbol and never in the app.
option(XGBA_PC_JNI_HOST_TEST "Build private native shared-PC handoff JNI fixture" OFF)
if(XGBA_PC_JNI_HOST_TEST AND NOT ANDROID)
  find_package(JNI REQUIRED COMPONENTS JVM)
  add_library(xgba_pc_handoff_jni_test SHARED EXCLUDE_FROM_ALL
    "${XGBA_ROOT}/tests/xgba_resident_pc_handoff_native.c"
    "${XGBA_ROOT}/android/resident-common/visual_jni.c")
  set_target_properties(xgba_pc_handoff_jni_test PROPERTIES OUTPUT_NAME xgba_visual)
  target_compile_definitions(xgba_pc_handoff_jni_test PRIVATE ${_mgba_defs} XGBA_PC_JNI_TEST=1)
  target_include_directories(xgba_pc_handoff_jni_test PRIVATE "${XGBA_MGBA_CHECKOUT}/include" "${CMAKE_BINARY_DIR}/upstream-mgba/include" "${XGBA_ROOT}/integration/mgba" ${JNI_INCLUDE_DIRS})
  target_link_libraries(xgba_pc_handoff_jni_test PRIVATE mgba)
endif()
