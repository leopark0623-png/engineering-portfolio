#include "bass_eq.hpp"
#include <algorithm>
#include <array>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using u32 = std::uint32_t;

void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

std::string tag(std::istream& file) {
    std::string s(4, ' ');
    require(bool(file.read(s.data(), 4)), "short WAV tag");
    return s;
}

u32 read_le(std::istream& file, int bytes) {
    u32 value = 0;
    for (int i = 0; i < bytes; ++i) {
        int byte = file.get();
        require(byte != EOF, "truncated WAV");
        value |= u32(byte) << (8 * i);
    }
    return value;
}

struct Format {
    u32 rate = 0, channels = 0, size = 0;
    std::streamoff offset = 0;
};

Format inspect(std::ifstream& file) {
    file.seekg(0, std::ios::end);
    const std::streamoff total = file.tellg();
    require(total >= 44 && total <= 0xffffffffLL, "unsupported WAV length");
    file.seekg(0);
    require(tag(file) == "RIFF" && read_le(file, 4) == total - 8 && tag(file) == "WAVE",
            "invalid RIFF/WAVE header or size");
    Format fmt;
    for (std::streamoff pos = 12; pos < total;) {
        require(total - pos >= 8, "partial chunk header");
        file.seekg(pos);
        const auto id = tag(file);
        const u32 n = read_le(file, 4);
        pos += 8;
        const auto next = pos + n + (n & 1);
        require(next <= total, "chunk extends past EOF");
        if (id == "fmt ") {
            require(!fmt.channels && n >= 16 && read_le(file, 2) == 1, "expected one PCM fmt chunk");
            fmt.channels = read_le(file, 2);
            fmt.rate = read_le(file, 4);
            require(fmt.channels == 1 || fmt.channels == 2, "expected mono or stereo");
            require(fmt.rate >= 16000 && fmt.rate <= 192000, "unsupported sample rate");
            require(read_le(file, 4) == 2 * fmt.channels * fmt.rate &&
                    read_le(file, 2) == 2 * fmt.channels && read_le(file, 2) == 16,
                    "expected aligned PCM16");
        } else if (id == "data") {
            require(!fmt.offset && n, "expected a single nonempty data chunk");
            fmt.offset = pos;
            fmt.size = n;
        }
        pos = next;
    }
    require(fmt.channels && fmt.offset && fmt.size % (2 * fmt.channels) == 0,
            "missing or incomplete frames");
    file.seekg(fmt.offset);
    return fmt;
}

void put_le(std::FILE* out, u32 n, int bytes) {
    for (int i = 0; i < bytes; ++i)
        require(std::fputc(static_cast<int>((n >> (8 * i)) & 255), out) != EOF, "write failed");
}

void header(std::FILE* out, const Format& fmt) {
    require(std::fputs("RIFF", out) >= 0, "write failed");
    put_le(out, 36 + fmt.size, 4);
    require(std::fputs("WAVEfmt ", out) >= 0, "write failed");
    put_le(out, 16, 4);
    put_le(out, 1, 2);
    put_le(out, fmt.channels, 2);
    put_le(out, fmt.rate, 4);
    put_le(out, 2 * fmt.rate * fmt.channels, 4);
    put_le(out, 2 * fmt.channels, 2);
    put_le(out, 16, 2);
    require(std::fputs("data", out) >= 0, "write failed");
    put_le(out, fmt.size, 4);
}

double gain(const std::string& s) {
    std::size_t end = 0;
    const double db = std::stod(s, &end);
    require(end == s.size(), "expected numeric gain");
    return db;
}

u32 block_size(const std::string& s) {
    u32 n = 0;
    auto last = s.data() + s.size();
    auto parsed = std::from_chars(s.data(), last, n);
    require(parsed.ec == std::errc{} && parsed.ptr == last && n >= 1 && n <= 8192,
            "block size must be 1 to 8192 whole frames");
    return n;
}

int render(char** args, u32 frames) {
    std::ifstream file(args[1], std::ios::binary);
    require(file.is_open(), "cannot read input");
    const auto fmt = inspect(file);
    bass::Equalizer eq(int(fmt.rate), fmt.channels, {gain(args[3]), gain(args[4]), gain(args[5])});
    std::vector<double> buffer(frames * fmt.channels);
    const auto close_file = [](std::FILE* fp) { std::fclose(fp); };
    std::unique_ptr<std::FILE, decltype(close_file)> output(std::fopen(args[2], "wbx"), close_file);
    require(bool(output), "choose a new writable output path");
    u32 clipped = 0;
    double peak = 0;
    try {
        header(output.get(), fmt);
        for (u32 left = fmt.size / 2; left;) {
            const u32 count = std::min(left, frames * fmt.channels);
            for (u32 i = 0; i < count; ++i) {
                const int word = int(read_le(file, 2));
                buffer[i] = (word >= 32768 ? word - 65536 : word) / 32768.0;
            }
            require(eq.process(buffer.data(), count), "invalid block");
            for (u32 i = 0; i < count; ++i) {
                peak = std::max(peak, std::abs(buffer[i]));
                const long code = std::lround(buffer[i] * 32768.0);
                const long valid = std::clamp(code, -32768L, 32767L);
                if (valid != code) ++clipped;
                put_le(output.get(), static_cast<u32>(valid), 2);
            }
            left -= count;
        }
        require(std::fclose(output.release()) == 0, "could not finalize WAV");
    } catch (...) {
        output.reset();
        std::remove(args[2]);
        throw;
    }
    std::cout << "{\"frames\":" << fmt.size / (2 * fmt.channels)
              << ",\"channels\":" << fmt.channels << ",\"rate_hz\":" << fmt.rate
              << ",\"peak_before_pcm\":" << std::setprecision(10) << peak
              << ",\"clipped_samples\":" << clipped << "}\n";
    return clipped ? 3 : 0;
}
} // namespace

int main(int argc, char** argv) {
    try {
        require(argc == 6 || argc == 7, "usage: eq input.wav output.wav low_dB mid_dB high_dB [block_frames]");
        return render(argv, argc == 7 ? block_size(argv[6]) : 128);
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
