#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>

int main(int argc, char** argv) {
    if (argc != 4) {
        std::cerr << "usage: reference KIND A B\n";
        return 2;
    }
    const std::string kind = argv[1];
    const int a = std::stoi(argv[2]);
    const int b = std::stoi(argv[3]);
    if (kind != "healthy" && kind != "open" && kind != "short" && kind != "swap") {
        std::cerr << "invalid fault kind\n";
        return 2;
    }

    std::uint32_t signature = 0;
    for (int test = 0; test < 4; ++test) {
        int reading[8];
        for (int wire = 0; wire < 8; ++wire) {
            const int code = wire + 1;
            reading[wire] = (code >> test) & 1;
        }
        if (kind == "open") {
            reading[a] = 0;
        } else if (kind == "short") {
            const int merged = reading[a] | reading[b];
            reading[a] = merged;
            reading[b] = merged;
        } else if (kind == "swap") {
            const int temporary = reading[a];
            reading[a] = reading[b];
            reading[b] = temporary;
        }
        for (int wire = 0; wire < 8; ++wire) {
            signature |= static_cast<std::uint32_t>(reading[wire]) << (test * 8 + wire);
        }
    }
    std::cout << signature << "\n";
    return 0;
}

