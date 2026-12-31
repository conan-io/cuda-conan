import os

from conan import ConanFile
from conan.errors import ConanInvalidConfiguration
from conan.tools.apple import is_apple_os
from conan.tools.build import check_min_cppstd, stdcpp_library
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import copy, get, rm
from conan.tools.scm import Version

required_conan_version = ">=2.1"


class WhisperCppConan(ConanFile):
    name = "whisper-cpp"
    description = "High-performance inference of OpenAI's Whisper automatic speech recognition (ASR) model"
    topics = ("whisper", "asr")
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "https://github.com/ggerganov/whisper.cpp"
    license = "MIT"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        "sanitize_thread": [True, False],
        "sanitize_address": [True, False],
        "sanitize_undefined": [True, False],
        "no_avx": [True, False],
        "no_avx2": [True, False],
        "no_fma": [True, False],
        "no_f16c": [True, False],
        "no_accelerate": [True, False],
        "metal": [True, False],
        "metal_ndebug": [True, False],
        "with_coreml": [True, False],
        "coreml_allow_fallback": [True, False],
        "with_blas": [True, False],
        "with_openvino": [True, False],
        "with_cuda": [True, False],
        "with_vulkan": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "sanitize_thread": False,
        "sanitize_address": False,
        "sanitize_undefined": False,
        "no_avx": False,
        "no_avx2": False,
        "no_fma": False,
        "no_f16c": False,
        "no_accelerate": False,
        "metal": True,
        "metal_ndebug": False,
        "with_coreml": False,
        "coreml_allow_fallback": False,
        "with_blas": False,
        "with_openvino": False,
        "with_cuda": True,
        "with_vulkan": False,
    }
    package_type = "library"

    @property
    def _min_cppstd(self):
        return "14"

    @property
    def _compilers_minimum_version(self):
        return {
            "14": {
                "gcc": "9",
                "clang": "5",
                "apple-clang": "10",
                "Visual Studio": "15",
                "msvc": "191",
            },
        }.get(self._min_cppstd, {})

    def config_options(self):
        if is_apple_os(self):
            del self.options.with_blas
            del self.options.with_cuda
            del self.options.with_vulkan
        else:
            del self.options.metal
            del self.options.metal_ndebug
            del self.options.no_accelerate
            del self.options.with_coreml
            del self.options.coreml_allow_fallback

        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

        if is_apple_os(self):
            if not self.options.with_coreml:
                self.options.rm_safe("coreml_allow_fallback")

    def validate(self):
        if self.settings.compiler.cppstd:
            check_min_cppstd(self, self._min_cppstd)
        minimum_version = self._compilers_minimum_version.get(str(self.settings.compiler), False)
        if minimum_version and Version(self.settings.compiler.version) < minimum_version:
            raise ConanInvalidConfiguration(
                f"{self.ref} requires C++{self._min_cppstd}, which your compiler does not support."
            )

    def requirements(self):
        if not is_apple_os(self):
            if self.options.get_safe("with_blas"):
                self.requires("openblas/0.3.24")
        if self.options.get_safe("with_openvino"):
            self.requires("openvino/2023.2.0")
        if self.options.get_safe("with_vulkan"):
            self.requires("vulkan-loader/[>=1.3]")
        if self.options.get_safe("with_cuda"):
            # TODO: go back to <14 once cuda-toolkit 13.4 has the libcuda stub (user.cuda-toolkit:stub_driver_runtime),
            # without it the test_package cannot run on machines with no NVIDIA driver, like CI
            self.requires("cuda-toolkit/[>=12.0 <13.4]")

    def build_requirements(self):
        if self.options.get_safe("with_vulkan"):
            self.tool_requires("shaderc/[>=2025.3]")
        if self.options.get_safe("with_cuda"):
            self.tool_requires("cuda-toolkit/<host_version>")

    def layout(self):
        cmake_layout(self, src_folder="src")

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        deps = CMakeDeps(self)
        deps.set_property("openblas", "cmake_file_name", "BLAS")
        deps.generate()

        tc = CMakeToolchain(self)
        tc.variables["WHISPER_BUILD_TESTS"] = False
        tc.variables["WHISPER_BUILD_EXAMPLES"] = False

        if self.options.shared:
            tc.variables["BUILD_SHARED_LIBS"] = True
        if self.options.sanitize_thread:
            tc.variables["WHISPER_SANITIZE_THREAD"] = True
        if self.options.sanitize_address:
            tc.variables["WHISPER_SANITIZE_ADDRESS"] = True
        if self.options.sanitize_undefined:
            tc.variables["WHISPER_SANITIZE_UNDEFINED"] = True
        if self.options.no_avx:
            tc.variables["WHISPER_NO_AVX"] = True
        if self.options.no_avx2:
            tc.variables["WHISPER_NO_AVX2"] = True
        if self.options.no_fma:
            tc.variables["WHISPER_NO_FMA"] = True
        if self.options.no_f16c:
            tc.variables["WHISPER_NO_F16C"] = True

        if self.options.get_safe("with_vulkan"):
            tc.cache_variables["GGML_VULKAN"] = True
            shaderc_bin_path = os.path.join(self.dependencies.build["shaderc"].cpp_info.bindir, "glslc").replace("\\", "/")
            tc.cache_variables["Vulkan_GLSLC_EXECUTABLE"] = shaderc_bin_path


        # TODO: Implement OpenMP support
        tc.variables["GGML_OPENMP"] = False

        tc.variables["GGML_CUDA"] = bool(self.options.get_safe("with_cuda", False))
        # Otherwise it links against whatever NCCL is installed on the system
        tc.variables["GGML_CUDA_NCCL"] = False

        tc.variables["GGML_BLAS"] = bool(self.options.get_safe("with_blas", False))
        if self.options.get_safe("with_blas"):
            tc.variables["GGML_BLAS_VENDOR"] = "OpenBLAS"            

        if self.options.get_safe("with_openvino"):
            tc.variables["WHISPER_OPENVINO"] = True
            # TODO: remove with Conan 1.x support
            tc.variables["CMAKE_CXX_STANDARD"] = str(self.settings.get_safe("compiler.cppstd", 11)).replace("gnu", "")

        if is_apple_os(self):
            if self.options.no_accelerate:
                tc.variables["WHISPER_NO_ACCELERATE"] = True
            if self.options.get_safe("metal_ndebug"):
                tc.variables["WHISPER_METAL_NDEBUG"] = True
            if self.options.with_coreml:
                tc.variables["WHISPER_COREML"] = True
                if self.options.coreml_allow_fallback:
                    tc.variables["WHISPER_COREML_ALLOW_FALLBACK"] = True
            tc.variables["GGML_METAL"] = bool(self.options.get_safe("metal", False))

        tc.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        cmake = CMake(self)
        cmake.install()
        rm(self, "*.cmake", self.package_folder, recursive=True)
        rm(self, "*.pc", self.package_folder, recursive=True)
        copy(self, "*", os.path.join(self.source_folder, "models"), os.path.join(self.package_folder, "res", "models"))

    def package_info(self):
        self.cpp_info.resdirs = ["res"]

        # One component per library, CMakeConfigDeps needs it to link the CUDA libraries
        backends = ["cpu"]
        if self.options.get_safe("with_cuda"):
            backends.append("cuda")
        if self.options.get_safe("with_vulkan"):
            backends.append("vulkan")
        if self.options.get_safe("with_blas"):
            backends.append("blas")
        if self.options.get_safe("metal"):
            backends.append("metal")

        self.cpp_info.components["ggml-base"].libs = ["ggml-base"]
        # Needed by C consumers linking the static libraries, e.g. ffmpeg
        libcxx = stdcpp_library(self)
        if not self.options.shared and libcxx:
            self.cpp_info.components["ggml-base"].system_libs.append(libcxx)
        if self.settings.os in ("Linux", "FreeBSD"):
            self.cpp_info.components["ggml-base"].system_libs.extend(["dl", "m", "pthread"])

        for backend in backends:
            self.cpp_info.components[f"ggml-{backend}"].libs = [f"ggml-{backend}"]
            self.cpp_info.components[f"ggml-{backend}"].requires = ["ggml-base"]

        self.cpp_info.components["ggml"].libs = ["ggml"]
        self.cpp_info.components["ggml"].requires = [f"ggml-{backend}" for backend in backends]

        for lib in ["whisper", "parakeet"]:
            self.cpp_info.components[lib].libs = [lib]
            self.cpp_info.components[lib].requires = ["ggml"]
            self.cpp_info.components[lib].resdirs = ["res"]

        if self.options.get_safe("with_cuda"):
            self.cpp_info.components["ggml-cuda"].requires.append("cuda-toolkit::cuda-toolkit")
            if self.options.shared:
                # Without an NVIDIA driver, consumers need the libcuda stub from cuda-toolkit to link
                cuda_libs = ["CUDA::cuda_driver"]
            else:
                # ggml-cuda is a static library, consumers have to link the CUDA libraries it uses
                cuda_libs = ["CUDA::cudart", "CUDA::cublas", "CUDA::cublasLt", "CUDA::cuda_driver"]
            self.cpp_info.set_property("cmake_extra_dependencies", ["CUDAToolkit"])
            self.cpp_info.components["ggml-cuda"].set_property("cmake_extra_interface_libs", cuda_libs)
        if self.options.get_safe("with_vulkan"):
            self.cpp_info.components["ggml-vulkan"].requires.append("vulkan-loader::vulkan-loader")
        if self.options.get_safe("with_blas"):
            self.cpp_info.components["ggml-blas"].requires.append("openblas::openblas")
        if self.options.get_safe("with_openvino"):
            self.cpp_info.components["whisper"].requires.append("openvino::Runtime")

        if is_apple_os(self):
            if not self.options.no_accelerate:
                self.cpp_info.components["ggml-cpu"].frameworks.append("Accelerate")
            if self.options.with_coreml:
                self.cpp_info.components["whisper"].frameworks.append("CoreML")
            if self.options.get_safe("metal"):
                self.cpp_info.components["ggml-metal"].frameworks.extend(
                    ["CoreFoundation", "Foundation", "Metal", "MetalKit"])
