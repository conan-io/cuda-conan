cmake_minimum_required(VERSION 3.15)
project(test_package LANGUAGES CXX)

find_package(zfp REQUIRED CONFIG)

add_executable(${PROJECT_NAME} test_package.cpp)
target_link_libraries(${PROJECT_NAME} PRIVATE zfp::zfp)

if(TEST_CUDA)
  find_package(CUDAToolkit REQUIRED)
  add_executable(test_cuda test_cuda.cpp)
  target_link_libraries(test_cuda PRIVATE zfp::zfp CUDA::cudart)
endif()
