#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

struct Result {
    std::uint32_t data;
    std::string status;
    unsigned syndrome;
    std::uint64_t corrected;
    bool valid;
    bool scrub;
};

static bool is_parity_position(unsigned position) {
    return position == 1 || position == 2 || position == 4 || position == 8 ||
           position == 16 || position == 32;
}

static unsigned parity(std::uint64_t value) {
    unsigned result = 0;
    while (value) { result ^= 1U; value &= value - 1U; }
    return result;
}

static std::uint64_t encode(std::uint32_t data) {
    std::uint64_t codeword = 0;
    unsigned data_bit = 0;
    for (unsigned position = 1; position <= 38; ++position) {
        if (!is_parity_position(position)) {
            codeword |= static_cast<std::uint64_t>((data >> data_bit) & 1U) << (position - 1U);
            ++data_bit;
        }
    }
    for (unsigned check = 1; check <= 32; check <<= 1U) {
        unsigned check_parity = 0;
        for (unsigned position = 1; position <= 38; ++position)
            if (position & check) check_parity ^= static_cast<unsigned>((codeword >> (position - 1U)) & 1U);
        codeword |= static_cast<std::uint64_t>(check_parity) << (check - 1U);
    }
    codeword |= static_cast<std::uint64_t>(parity(codeword)) << 38U;
    return codeword;
}

static std::uint32_t extract(std::uint64_t codeword) {
    std::uint32_t data = 0;
    unsigned data_bit = 0;
    for (unsigned position = 1; position <= 38; ++position) {
        if (!is_parity_position(position)) {
            data |= static_cast<std::uint32_t>((codeword >> (position - 1U)) & 1U) << data_bit;
            ++data_bit;
        }
    }
    return data;
}

static Result decode(std::uint64_t received) {
    unsigned syndrome = 0;
    for (unsigned position = 1; position <= 38; ++position)
        if ((received >> (position - 1U)) & 1U) syndrome ^= position;
    const unsigned mismatch = parity(received);
    std::uint64_t corrected = received;
    std::string status = "clean";
    bool valid = true, scrub = false;
    if (syndrome && mismatch) {
        if (syndrome <= 38) {
            corrected ^= std::uint64_t{1} << (syndrome - 1U);
            status = "corrected";
            scrub = true;
        } else {
            status = "uncorrectable";
            valid = false;
        }
    } else if (!syndrome && mismatch) {
        corrected ^= std::uint64_t{1} << 38U;
        status = "corrected";
        scrub = true;
    } else if (syndrome && !mismatch) {
        status = "double_error";
        valid = false;
    }
    return Result{extract(corrected), status, syndrome, corrected, valid, scrub};
}

int main(int argc, char** argv) {
    if (argc != 2) { std::cerr << "usage: reference vectors.csv\n"; return 2; }
    std::ifstream input(argv[1]);
    if (!input) { std::cerr << "cannot open vectors\n"; return 2; }
    std::string line;
    std::getline(input, line);
    if (!line.empty() && line.back() == '\r') line.pop_back();
    if (line != "id,data_hex,flip_mask_hex") { std::cerr << "bad header\n"; return 2; }
    std::cout << "id,encoded_hex,received_hex,decoded_hex,status,corrected_hex,syndrome,valid,scrub\n";
    while (std::getline(input, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        for (char& character : line) if (character == ',') character = ' ';
        std::istringstream parser(line);
        std::string id, data_token, mask_token;
        if (!(parser >> id >> data_token >> mask_token)) { std::cerr << "bad row\n"; return 2; }
        const auto data = static_cast<std::uint32_t>(std::stoull(data_token, nullptr, 16));
        const auto mask = std::stoull(mask_token, nullptr, 16);
        const auto encoded = encode(data);
        const auto received = encoded ^ mask;
        const auto result = decode(received);
        std::cout << id << ',' << std::hex << encoded << ',' << received << ',' << result.data << ','
                  << result.status << ',' << result.corrected << std::dec << ',' << result.syndrome << ','
                  << (result.valid ? 1 : 0) << ',' << (result.scrub ? 1 : 0) << '\n';
    }
    return 0;
}

