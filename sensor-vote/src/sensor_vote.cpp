#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct ChannelState {
    int bad_count = 0;
    int good_count = 0;
    bool isolated = false;
};

struct Config {
    double minimum = 0.0;
    double maximum = 100.0;
    double disagreement = 2.5;
    int trip_count = 3;
    int recover_count = 5;
};

struct InputRow {
    double time = 0.0;
    double truth = 0.0;
    std::array<double, 3> values{};
};

struct OutputRow {
    InputRow input;
    bool fused_valid = false;
    double fused = std::numeric_limits<double>::quiet_NaN();
    std::array<double, 3> residuals{};
    std::array<bool, 3> isolated{};
};

double median(std::vector<double> values) {
    if (values.empty()) {
        return std::numeric_limits<double>::quiet_NaN();
    }
    std::sort(values.begin(), values.end());
    const std::size_t middle = values.size() / 2;
    if (values.size() % 2 == 1) {
        return values[middle];
    }
    return 0.5 * (values[middle - 1] + values[middle]);
}

bool in_range(double value, const Config& config) {
    return std::isfinite(value) && value >= config.minimum && value <= config.maximum;
}

std::vector<std::string> split(const std::string& line) {
    std::vector<std::string> values;
    std::stringstream stream(line);
    std::string value;
    while (std::getline(stream, value, ',')) {
        values.push_back(value);
    }
    return values;
}

double parse_double(const std::string& text, std::size_t line) {
    std::size_t used = 0;
    double value = 0.0;
    try {
        value = std::stod(text, &used);
    } catch (const std::exception&) {
        throw std::runtime_error("line " + std::to_string(line) + " contains a non-numeric value");
    }
    if (used != text.size()) {
        throw std::runtime_error("line " + std::to_string(line) + " contains trailing text");
    }
    return value;
}

std::vector<InputRow> read_input(const std::string& path) {
    std::ifstream input(path);
    if (!input) {
        throw std::runtime_error("cannot open input CSV");
    }
    std::string line;
    if (!std::getline(input, line)) {
        throw std::runtime_error("unexpected CSV header");
    }
    if (!line.empty() && line.back() == '\r') {
        line.pop_back();
    }
    if (line != "time_s,true_value,sensor_a,sensor_b,sensor_c") {
        throw std::runtime_error("unexpected CSV header");
    }
    std::vector<InputRow> rows;
    std::size_t line_number = 1;
    while (std::getline(input, line)) {
        ++line_number;
        if (!line.empty() && line.back() == '\r') {
            line.pop_back();
        }
        if (line.empty()) {
            continue;
        }
        const auto columns = split(line);
        if (columns.size() != 5) {
            throw std::runtime_error("line " + std::to_string(line_number) + " must have five columns");
        }
        InputRow row;
        row.time = parse_double(columns[0], line_number);
        row.truth = parse_double(columns[1], line_number);
        for (std::size_t index = 0; index < 3; ++index) {
            row.values[index] = parse_double(columns[index + 2], line_number);
        }
        if (!rows.empty() && row.time <= rows.back().time) {
            throw std::runtime_error("timestamps must be strictly increasing");
        }
        if (!std::isfinite(row.time) || !std::isfinite(row.truth)) {
            throw std::runtime_error("time and truth must be finite");
        }
        rows.push_back(row);
    }
    if (rows.empty()) {
        throw std::runtime_error("input CSV has no samples");
    }
    return rows;
}

std::vector<OutputRow> process(const std::vector<InputRow>& rows, const Config& config) {
    if (!(config.minimum < config.maximum) || config.disagreement <= 0.0 || config.trip_count < 1 || config.recover_count < 1) {
        throw std::runtime_error("invalid voter configuration");
    }
    std::array<ChannelState, 3> states{};
    std::vector<OutputRow> output;
    for (const auto& input : rows) {
        std::vector<double> reference_values;
        for (std::size_t index = 0; index < 3; ++index) {
            if (!states[index].isolated && in_range(input.values[index], config)) {
                reference_values.push_back(input.values[index]);
            }
        }
        const double reference = median(reference_values);
        OutputRow row;
        row.input = input;
        for (std::size_t index = 0; index < 3; ++index) {
            const bool valid = in_range(input.values[index], config);
            row.residuals[index] = valid && std::isfinite(reference) ? std::abs(input.values[index] - reference) : std::numeric_limits<double>::infinity();
            const bool suspicious = !valid || !std::isfinite(reference) || row.residuals[index] > config.disagreement;
            auto& state = states[index];
            if (state.isolated) {
                if (!suspicious) {
                    ++state.good_count;
                    if (state.good_count >= config.recover_count) {
                        state = ChannelState{};
                    }
                } else {
                    state.good_count = 0;
                }
            } else if (suspicious) {
                state.good_count = 0;
                ++state.bad_count;
                if (state.bad_count >= config.trip_count) {
                    state.isolated = true;
                    state.good_count = 0;
                }
            } else {
                state.bad_count = 0;
            }
            row.isolated[index] = state.isolated;
        }
        std::vector<double> healthy;
        for (std::size_t index = 0; index < 3; ++index) {
            if (!states[index].isolated && in_range(input.values[index], config)) {
                healthy.push_back(input.values[index]);
            }
        }
        row.fused_valid = healthy.size() >= 2;
        if (row.fused_valid) {
            row.fused = median(healthy);
        }
        output.push_back(row);
    }
    return output;
}

void write_output(const std::string& path, const std::vector<OutputRow>& rows) {
    std::ofstream output(path);
    if (!output) {
        throw std::runtime_error("cannot open output CSV");
    }
    output << "time_s,true_value,sensor_a,sensor_b,sensor_c,fused_valid,fused,residual_a,residual_b,residual_c,isolated_a,isolated_b,isolated_c\n";
    output << std::setprecision(10);
    for (const auto& row : rows) {
        output << row.input.time << ',' << row.input.truth;
        for (double value : row.input.values) output << ',' << value;
        output << ',' << (row.fused_valid ? "true" : "false") << ',';
        if (row.fused_valid) output << row.fused;
        for (double residual : row.residuals) {
            output << ',';
            if (std::isfinite(residual)) output << residual;
            else output << "inf";
        }
        for (bool isolated : row.isolated) output << ',' << (isolated ? "true" : "false");
        output << '\n';
    }
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: sensor_vote INPUT.csv OUTPUT.csv\n";
        return 2;
    }
    try {
        const auto input = read_input(argv[1]);
        const auto output = process(input, Config{});
        write_output(argv[2], output);
    } catch (const std::exception& error) {
        std::cerr << "error: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
