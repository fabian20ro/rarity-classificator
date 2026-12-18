// Count one serialized payload per line. Vocabulary only, no tensors or inference.
#include <llama.h>
#include <iostream>
#include <string>
#include <vector>

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    auto params = llama_model_default_params();
    params.vocab_only = true;
    auto model = llama_model_load_from_file(argv[1], params);
    if (!model) return 2;
    auto vocab = llama_model_get_vocab(model);
    std::string line;
    while (std::getline(std::cin, line)) {
        std::vector<llama_token> ids(line.size() + 8);
        auto n = llama_tokenize(vocab, line.data(), line.size(), ids.data(), ids.size(), false, false);
        if (n <= 0) return 3;
        std::cout << n << '\n';
    }
    llama_model_free(model);
}
