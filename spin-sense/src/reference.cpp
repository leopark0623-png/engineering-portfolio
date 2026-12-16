#include <algorithm>
#include <cmath>
#include <complex>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

using complex = std::complex<double>;
constexpr double pi = 3.14159265358979323846;

double parse_positive(const char *text) {
    char *end = nullptr;
    const double value = std::strtod(text, &end);
    if (*text == '\0' || *end != '\0' || !std::isfinite(value) || value <= 0)
        throw std::invalid_argument("sample rate");
    return value;
}

int main(int argc, char **argv) {
    if (argc != 3) {
        std::cerr << "usage: reference SAMPLE_RATE_HZ SAMPLE_FILE\n";
        return 2;
    }
    try {
        const double sample_rate = parse_positive(argv[1]);
        std::ifstream input(argv[2]);
        if (!input)
            throw std::runtime_error("cannot open samples");
        std::vector<double> data;
        double value;
        while (input >> value) {
            if (!std::isfinite(value))
                throw std::invalid_argument("non-finite sample");
            data.push_back(value);
        }
        if (data.size() < 256)
            throw std::invalid_argument("too few samples");
        const std::size_t count = data.size();
        const int low = static_cast<int>(std::ceil(5.0 * count / sample_rate));
        const int high = static_cast<int>(std::floor(100.0 * count / sample_rate));
        const int max_bin = 3 * high + 1;
        if (low < 1 || max_bin >= static_cast<int>(count / 2 + 1))
            throw std::invalid_argument("harmonic range exceeds Nyquist");

        const double mean = std::accumulate(data.begin(), data.end(), 0.0) / count;
        std::vector<double> windowed(count);
        for (std::size_t index = 0; index < count; ++index) {
            const double window = 0.5 - 0.5 * std::cos(2.0 * pi * index / (count - 1));
            windowed[index] = (data[index] - mean) * window;
        }
        std::vector<double> magnitude(max_bin + 1);
        for (int bin = 0; bin <= max_bin; ++bin) {
            const complex step = std::polar(1.0, -2.0 * pi * bin / count);
            complex oscillator(1.0, 0.0);
            complex sum(0.0, 0.0);
            for (double sample : windowed) {
                sum += sample * oscillator;
                oscillator *= step;
            }
            magnitude[bin] = std::abs(sum);
        }
        auto local_peak = [&magnitude](int bin) {
            return std::max({magnitude[bin - 1], magnitude[bin],
                             magnitude[bin + 1]});
        };
        int selected = low;
        double best_score = -1.0;
        for (int bin = low; bin <= high; ++bin) {
            const double score = magnitude[bin] + 0.5 * local_peak(2 * bin)
                                 + 0.25 * local_peak(3 * bin);
            if (score > best_score) {
                best_score = score;
                selected = bin;
            }
        }
        std::vector<double> noise(magnitude.begin() + low,
                                  magnitude.begin() + high + 1);
        const std::size_t middle = noise.size() / 2;
        std::nth_element(noise.begin(), noise.begin() + middle, noise.end());
        double median = noise[middle];
        if (noise.size() % 2 == 0) {
            const double lower = *std::max_element(noise.begin(), noise.begin() + middle);
            median = 0.5 * (lower + median);
        }
        const double confidence = magnitude[selected] / std::max(median, 1e-30);
        if (confidence < 8.0) {
            std::cout << "REJECT," << std::setprecision(12) << confidence << '\n';
            return 3;
        }
        const double left = magnitude[selected - 1];
        const double center = magnitude[selected];
        const double right = magnitude[selected + 1];
        const double denominator = left - 2.0 * center + right;
        const double offset = denominator == 0.0 ? 0.0
            : 0.5 * (left - right) / denominator;
        const double frequency = (selected + offset) * sample_rate / count;
        std::cout << std::setprecision(12) << frequency << ','
                  << frequency * 60.0 << ',' << confidence << '\n';
    } catch (const std::exception &error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
