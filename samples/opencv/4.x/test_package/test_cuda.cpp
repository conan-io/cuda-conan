#include <iostream>
#include <opencv2/core.hpp>
#include <opencv2/core/cuda.hpp>
#include <opencv2/cvconfig.h>
#include <opencv2/opencv_modules.hpp>
#if defined(HAVE_OPENCV_CUDAARITHM) && defined(HAVE_CUFFT)
#include <opencv2/cudaarithm.hpp>
#endif

#ifndef HAVE_CUDA
#error "OpenCV was built without CUDA"
#endif

int main() {
    int devices = 0;
    try { devices = cv::cuda::getCudaEnabledDeviceCount(); } catch (const cv::Exception&) {}
    if (devices <= 0) {
        std::cout << "CUDA enabled, no GPU found: skipping\n";
        return 0;
    }

    // Runs a CUDA kernel: multiply a matrix of 2s by 10 on the GPU
    cv::cuda::GpuMat src(cv::Mat(8, 8, CV_8UC1, cv::Scalar(2))), dst;
    src.convertTo(dst, CV_32F, 10.0);
    cv::Mat result;
    dst.download(result);
    bool ok = cv::countNonZero(result != 20.0f) == 0;

#if defined(HAVE_OPENCV_CUDAARITHM) && defined(HAVE_CUFFT)
    // cudaarithm: the DC term of the DFT is the sum of all the elements
    cv::cuda::GpuMat spectrum;
    cv::cuda::dft(dst, spectrum, dst.size());
    cv::Mat spectrum_cpu;
    spectrum.download(spectrum_cpu);
    ok = ok && cv::norm(spectrum_cpu.at<cv::Vec2f>(0, 0), cv::Vec2f(64 * 20.0f, 0)) < 1e-2;
#endif
    std::cout << "GPU result " << (ok ? "is correct\n" : "is wrong\n");
    return ok ? 0 : 1;
}
