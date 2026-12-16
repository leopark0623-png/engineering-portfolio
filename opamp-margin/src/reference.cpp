#include <cmath>
#include <complex>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <stdexcept>

using complex = std::complex<double>;
constexpr double pi = 3.14159265358979323846;

complex loop_gain(double frequency, double capacitance, double isolation) {
    constexpr double a0 = 100000.0;
    constexpr double fp1 = 10.0;
    constexpr double fp2 = 2000000.0;
    constexpr double output_ohm = 40.0;
    constexpr double noise_gain = 10.0;
    const complex s(0.0, 2.0 * pi * frequency);
    const complex amplifier = a0 / ((1.0 + s / (2.0 * pi * fp1))
                                    * (1.0 + s / (2.0 * pi * fp2)));
    const complex output = capacitance == 0.0
        ? complex(1.0, 0.0)
        : (1.0 + s * isolation * capacitance)
          / (1.0 + s * (output_ohm + isolation) * capacitance);
    return amplifier * output / noise_gain;
}

double parse(const char *text) {
    char *end = nullptr;
    const double value = std::strtod(text, &end);
    if (*text == '\0' || *end != '\0' || !std::isfinite(value) || value < 0.0)
        throw std::invalid_argument("component value");
    return value;
}

int main(int argc, char **argv) {
    if (argc != 3) {
        std::cerr << "usage: reference CAPACITANCE_NF ISOLATION_OHM\n";
        return 2;
    }
    try {
        const double capacitance = parse(argv[1]) * 1e-9;
        const double isolation = parse(argv[2]);
        constexpr int points = 200001;
        constexpr double log_start = 0.0;
        constexpr double log_stop = 9.0;
        double previous_f = std::pow(10.0, log_start);
        double previous_db = 20.0 * std::log10(std::abs(loop_gain(
            previous_f, capacitance, isolation)));
        double crossover = -1.0;
        for (int index = 1; index < points; ++index) {
            const double fraction = static_cast<double>(index) / (points - 1);
            const double frequency = std::pow(10.0, log_start
                + fraction * (log_stop - log_start));
            const double db = 20.0 * std::log10(std::abs(loop_gain(
                frequency, capacitance, isolation)));
            if (previous_db >= 0.0 && db <= 0.0) {
                const double weight = previous_db / (previous_db - db);
                crossover = std::exp(std::log(previous_f)
                    + weight * (std::log(frequency) - std::log(previous_f)));
                break;
            }
            previous_f = frequency;
            previous_db = db;
        }
        if (crossover < 0.0)
            throw std::runtime_error("unity crossing not found");
        const double phase_margin = 180.0
            + std::arg(loop_gain(crossover, capacitance, isolation)) * 180.0 / pi;
        const double load_pole = isolation == 0.0 || capacitance == 0.0
            ? 0.0 : 1.0 / (2.0 * pi * isolation * capacitance);
        std::cout << std::setprecision(12) << crossover << ',' << phase_margin
                  << ',' << load_pole << '\n';
    } catch (const std::exception &error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
