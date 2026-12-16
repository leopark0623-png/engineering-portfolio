#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

struct Element { std::string name, positive, negative; double value; };

static std::vector<Element> parse(const std::string& path) {
    std::ifstream input(path);
    if (!input) throw std::runtime_error("cannot open netlist");
    std::vector<Element> elements;
    std::set<std::string> names;
    std::string line;
    int line_number = 0;
    while (std::getline(input, line)) {
        ++line_number;
        const auto comment = line.find('#');
        if (comment != std::string::npos) line.erase(comment);
        std::istringstream parser(line);
        Element element{};
        std::string extra;
        if (!(parser >> element.name)) continue;
        if (!(parser >> element.positive >> element.negative >> element.value) || (parser >> extra))
            throw std::runtime_error("malformed line " + std::to_string(line_number));
        const char kind = static_cast<char>(std::toupper(element.name.front()));
        if (kind != 'R' && kind != 'I' && kind != 'V') throw std::runtime_error("unsupported element");
        if (!std::isfinite(element.value)) throw std::runtime_error("nonfinite value");
        if (kind == 'R' && element.value <= 0.0) throw std::runtime_error("nonpositive resistance");
        if (!names.insert(element.name).second) throw std::runtime_error("duplicate element");
        elements.push_back(element);
    }
    if (elements.empty()) throw std::runtime_error("empty netlist");
    return elements;
}

int main(int argc, char** argv) {
    if (argc != 2) { std::cerr << "usage: reference NETLIST\n"; return 2; }
    try {
        const auto elements = parse(argv[1]);
        std::set<std::string> node_set;
        int voltage_count = 0;
        for (const auto& element : elements) {
            if (element.positive != "0") node_set.insert(element.positive);
            if (element.negative != "0") node_set.insert(element.negative);
            if (std::toupper(element.name.front()) == 'V') ++voltage_count;
        }
        std::vector<std::string> nodes(node_set.begin(), node_set.end());
        std::map<std::string, int> node_index;
        for (std::size_t i = 0; i < nodes.size(); ++i) node_index[nodes[i]] = static_cast<int>(i);
        const int size = static_cast<int>(nodes.size()) + voltage_count;
        if (size == 0) throw std::runtime_error("no unknowns");
        std::vector<std::vector<double>> matrix(size, std::vector<double>(size, 0.0));
        std::vector<double> rhs(size, 0.0);
        std::vector<std::string> labels;
        for (const auto& node : nodes) labels.push_back("V(" + node + ")");
        for (const auto& element : elements)
            if (std::toupper(element.name.front()) == 'V') labels.push_back("I(" + element.name + ")");
        auto index = [&](const std::string& name) { return name == "0" ? -1 : node_index.at(name); };
        int source = 0;
        for (const auto& element : elements) {
            const int positive = index(element.positive), negative = index(element.negative);
            const char kind = static_cast<char>(std::toupper(element.name.front()));
            if (kind == 'R') {
                const double g = 1.0 / element.value;
                if (positive >= 0) matrix[positive][positive] += g;
                if (negative >= 0) matrix[negative][negative] += g;
                if (positive >= 0 && negative >= 0) {
                    matrix[positive][negative] -= g;
                    matrix[negative][positive] -= g;
                }
            } else if (kind == 'I') {
                if (positive >= 0) rhs[positive] -= element.value;
                if (negative >= 0) rhs[negative] += element.value;
            } else {
                const int column = static_cast<int>(nodes.size()) + source++;
                if (positive >= 0) matrix[positive][column] += 1.0, matrix[column][positive] += 1.0;
                if (negative >= 0) matrix[negative][column] -= 1.0, matrix[column][negative] -= 1.0;
                rhs[column] = element.value;
            }
        }
        const auto original = matrix;
        const auto original_rhs = rhs;
        std::vector<std::vector<double>> augmented(size, std::vector<double>(size + 1));
        for (int row = 0; row < size; ++row) {
            for (int column = 0; column < size; ++column) augmented[row][column] = matrix[row][column];
            augmented[row][size] = rhs[row];
        }
        long long updates = 0;
        for (int pivot = 0; pivot < size; ++pivot) {
            int best = pivot;
            for (int row = pivot + 1; row < size; ++row)
                if (std::abs(augmented[row][pivot]) > std::abs(augmented[best][pivot])) best = row;
            if (std::abs(augmented[best][pivot]) <= 1e-12) throw std::runtime_error("singular or floating circuit");
            std::swap(augmented[pivot], augmented[best]);
            for (int row = pivot + 1; row < size; ++row) {
                const double factor = augmented[row][pivot] / augmented[pivot][pivot];
                augmented[row][pivot] = 0.0;
                for (int column = pivot + 1; column <= size; ++column) {
                    augmented[row][column] -= factor * augmented[pivot][column];
                    ++updates;
                }
            }
        }
        std::vector<double> solution(size, 0.0);
        for (int row = size - 1; row >= 0; --row) {
            double total = augmented[row][size];
            for (int column = row + 1; column < size; ++column) {
                total -= augmented[row][column] * solution[column];
                ++updates;
            }
            solution[row] = total / augmented[row][row];
        }
        double residual = 0.0;
        for (int row = 0; row < size; ++row) {
            double sum = 0.0;
            for (int column = 0; column < size; ++column) sum += original[row][column] * solution[column];
            residual = std::max(residual, std::abs(sum - original_rhs[row]));
        }
        std::cout << std::setprecision(17);
        std::cout << "residual_inf=" << residual << '\n';
        std::cout << "elimination_updates=" << updates << '\n';
        for (int i = 0; i < size; ++i) std::cout << labels[i] << '=' << solution[i] << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
    return 0;
}

