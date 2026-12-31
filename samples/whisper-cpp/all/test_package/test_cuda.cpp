#include <iostream>
#include <ggml-alloc.h>
#include <ggml-backend.h>
#include <ggml-cuda.h>

int main() {
    if (ggml_backend_cuda_get_device_count() == 0) {
        std::cout << "CUDA enabled, no GPU found: skipping\n";
        return 0;
    }

    // Runs a CUDA kernel: square a number on the GPU
    ggml_backend_t backend = ggml_backend_cuda_init(0);
    ggml_context * ctx = ggml_init({ggml_tensor_overhead() * 2 + ggml_graph_overhead(), nullptr, true});
    ggml_tensor * x = ggml_new_tensor_1d(ctx, GGML_TYPE_F32, 1);
    ggml_tensor * y = ggml_sqr(ctx, x);
    ggml_cgraph * graph = ggml_new_graph(ctx);
    ggml_build_forward_expand(graph, y);
    ggml_backend_alloc_ctx_tensors(ctx, backend);

    float value = 3.0f;
    ggml_backend_tensor_set(x, &value, 0, sizeof(value));
    ggml_backend_graph_compute(backend, graph);
    ggml_backend_tensor_get(y, &value, 0, sizeof(value));
    std::cout << "GPU result: " << value << "\n";
    return value == 9.0f ? 0 : 1;
}
