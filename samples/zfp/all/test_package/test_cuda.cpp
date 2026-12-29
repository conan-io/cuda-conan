#include <cstdio>
#include <cstring>
#include <cuda_runtime.h>
#include "zfp.h"

// Compresses a 2D array with the given execution policy, returns the compressed size
static size_t compress(zfp_exec_policy policy, float* data, unsigned char* out, size_t capacity)
{
  zfp_field* field = zfp_field_2d(data, zfp_type_float, 64, 64);
  zfp_stream* zfp = zfp_stream_open(NULL);
  bitstream* stream = stream_open(out, capacity);
  zfp_stream_set_bit_stream(zfp, stream);
  zfp_stream_set_rate(zfp, 16, zfp_type_float, 2, zfp_false); // CUDA only supports fixed rate
  size_t size = zfp_stream_set_execution(zfp, policy) ? zfp_compress(zfp, field) : 0;
  zfp_field_free(field);
  zfp_stream_close(zfp);
  stream_close(stream);
  return size;
}

int main()
{
  // Fails if zfp was built without CUDA, no GPU needed
  zfp_stream* zfp = zfp_stream_open(NULL);
  int has_cuda = zfp_stream_set_execution(zfp, zfp_exec_cuda);
  zfp_stream_close(zfp);
  if (!has_cuda) {
    std::puts("zfp was built without CUDA");
    return 1;
  }

  int devices = 0;
  if (cudaGetDeviceCount(&devices) != cudaSuccess || devices == 0) {
    std::puts("CUDA enabled, no GPU found: skipping compression on the GPU");
    return 0;
  }

  float data[64 * 64];
  for (int i = 0; i < 64 * 64; i++)
    data[i] = static_cast<float>(i % 64);
  unsigned char cpu[64 * 64 * 4] = {0}, gpu[64 * 64 * 4] = {0};

  size_t cpu_size = compress(zfp_exec_serial, data, cpu, sizeof(cpu));
  size_t gpu_size = compress(zfp_exec_cuda, data, gpu, sizeof(gpu));
  if (gpu_size == 0 || gpu_size != cpu_size || std::memcmp(cpu, gpu, cpu_size) != 0) {
    std::puts("GPU and CPU compression differ");
    return 1;
  }
  std::printf("GPU compression matches CPU (%zu bytes)\n", gpu_size);
  return 0;
}
