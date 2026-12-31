cmake_minimum_required(VERSION 3.15)

project(test_package CXX)

find_package(whisper-cpp REQUIRED CONFIG)

add_executable(${PROJECT_NAME} test_package.cpp)
target_link_libraries(${PROJECT_NAME} PRIVATE whisper-cpp::whisper-cpp)

if(TEST_CUDA)
    add_executable(test_cuda test_cuda.cpp)
    target_link_libraries(test_cuda PRIVATE whisper-cpp::whisper-cpp)
    target_compile_features(test_cuda PRIVATE cxx_std_11)
endif()
