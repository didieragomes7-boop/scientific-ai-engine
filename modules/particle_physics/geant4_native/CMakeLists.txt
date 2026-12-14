cmake_minimum_required(VERSION 3.16)

project(SiliconDetector LANGUAGES CXX)

find_package(Geant4 REQUIRED)

include(${Geant4_USE_FILE})

add_executable(silicon_detector detector.cc)

target_link_libraries(
    silicon_detector PRIVATE ${Geant4_LIBRARIES}
)
