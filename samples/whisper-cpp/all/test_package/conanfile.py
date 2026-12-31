import os

from conan import ConanFile
from conan.tools.build import can_run
from conan.tools.cmake import cmake_layout, CMake, CMakeToolchain


# It will become the standard on Conan 2.x
class TestPackageConan(ConanFile):
    settings = "os", "arch", "compiler", "build_type"
    generators = "CMakeDeps", "VirtualRunEnv"
    test_type = "explicit"

    def requirements(self):
        self.requires(self.tested_reference_str)

    def layout(self):
        cmake_layout(self)

    @property
    def _with_cuda(self):
        return self.dependencies[self.tested_reference_str].options.get_safe("with_cuda", False)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["TEST_CUDA"] = bool(self._with_cuda)
        tc.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def test(self):
        if can_run(self):
            bin_path = os.path.join(self.cpp.build.bindir, "test_package")
            self.run(bin_path, env="conanrun")
            if self._with_cuda:
                self.run(os.path.join(self.cpp.build.bindir, "test_cuda"), env="conanrun")
