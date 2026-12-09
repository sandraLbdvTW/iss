cmake_minimum_required(VERSION 3.16)
project(nnlab_lane_tracker LANGUAGES CXX)

set(ISS_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../.." CACHE PATH "ISS checkout root")
set(NNLAB "${ISS_ROOT}/NNLab" CACHE PATH "NNLab source tree")
set(OPENCV_INCLUDE "${ISS_ROOT}/Frameworks/opencv/include" CACHE PATH "OpenCV SDK headers")

set(CORE "${NNLAB}/DeepSort/src/DeepSort")
add_library(nnlab_lane_tracker SHARED bridge.cpp distance.cpp
    "${CORE}/Bbox.cpp" "${CORE}/CostComputer.cpp" "${CORE}/hungarian.cpp"
    "${CORE}/KalmanFilter.cpp" "${CORE}/KalmanFilterManager.cpp" "${CORE}/Matcher.cpp"
    "${CORE}/MathHelper.cpp" "${CORE}/TrackController.cpp" "${CORE}/TrackingStatus.cpp")
target_compile_features(nnlab_lane_tracker PRIVATE cxx_std_17)
target_include_directories(nnlab_lane_tracker PRIVATE "${NNLAB}/DeepSort/include"
    "${NNLAB}/third_party" "${OPENCV_INCLUDE}" "${CORE}")
if(MSVC)
    target_compile_options(nnlab_lane_tracker PRIVATE /utf-8 /bigobj /MP)
    set_property(TARGET nnlab_lane_tracker PROPERTY MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
endif()
install(TARGETS nnlab_lane_tracker RUNTIME DESTINATION . LIBRARY DESTINATION .)
