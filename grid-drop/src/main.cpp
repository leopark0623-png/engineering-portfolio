#include "mesh.hpp"
#include <charconv>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>

namespace {
using namespace grid;

void check(bool ok, const std::string& message) {
    if (!ok) throw std::runtime_error(message);
}

// Parse individual whitespace-delimited tokens so "1.5" cannot silently
// become a coordinate of 1 and a separate current of 0.5 A.
template <typename T>
bool number(std::istream& row, T& value) {
    std::string token;
    if (!(row >> token)) return false;
    const char* end = token.data() + token.size();
    const auto parsed = std::from_chars(token.data(), end, value);
    return parsed.ec == std::errc{} && parsed.ptr == end;
}

Design read_design(std::istream& input) {
    Design d{};
    int line_no = 0;
    int stage = 0;
    std::vector<bool> assigned;
    for (std::string line; std::getline(input, line);) {
        ++line_no;
        std::istringstream row(line.substr(0, line.find('#')));
        std::string tag;
        if (!(row >> tag)) continue;
        const std::string prefix = "line " + std::to_string(line_no) + " / ";
        auto require = [&](bool ok, const std::string& msg) { check(ok, prefix + msg); };
        auto node = [&]() {
            int x, y;
            require(number(row, x) && number(row, y) && x >= 0 && y >= 0 && x < d.width && y < d.height,
                    "expected valid zero-based x y");
            return y * d.width + x;
        };
        if (stage == 0) {
            require(tag == "mesh" && number(row, d.width) && number(row, d.height) &&
                    d.width >= 2 && d.width <= 64 && d.height >= 2 && d.height <= 64,
                    "expected mesh width height in [2,64]");
            ++stage;
        } else if (stage == 1) {
            require(tag == "mohm" && number(row, d.horizontal) && number(row, d.vertical) && number(row, d.contact),
                    "expected mohm horizontal vertical contact");
            for (double r : {d.horizontal, d.vertical, d.contact})
                require(r >= 0.01 && r <= 1000.0, "resistance outside [0.01,1000] mOhm");
            ++stage;
        } else if (stage == 2 || stage == 3) {
            const std::string key = stage == 2 ? "fixed" : "baseline";
            require(tag == key, "expected " + key + " x y");
            const int p = node();
            require(d.edge(p), "contact must be on perimeter");
            if (stage == 2) d.fixed = p;
            else {
                require(p != d.fixed, "contacts must be distinct");
                d.baseline = p;
            }
            ++stage;
        } else if (tag == "case") {
            std::string name;
            const std::string allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-";
            require(bool(row >> name) && name.size() <= 32 && name.find_first_not_of(allowed)
                    == std::string::npos && name[0] != '-', "invalid case name");
            require(d.loads.size() < 16, "more than 16 cases");
            for (const auto& w : d.loads) require(w.name != name, "duplicate case");
            require(d.loads.empty() || std::count(assigned.begin(), assigned.end(), true) != 0,
                    "empty case");
            d.loads.push_back({name, Vec(d.size())});
            assigned.assign(d.size(), false);
        } else {
            require(tag == "load" && !d.loads.empty(), "expected case NAME or load x y amperes");
            const int p = node();
            double a;
            require(number(row, a) && (a == 0 || (a >= 1e-9 && a <= 100)), "invalid load");
            require(!assigned[p], "duplicate load in one case");
            assigned[p] = true;
            d.loads.back().current_a[p] = a;
        }
        std::string extra;
        require(!(row >> extra), "unexpected trailing field");
    }
    check(input.eof(), "input read error");
    check(!d.loads.empty() && std::count(assigned.begin(), assigned.end(), true) != 0,
          "incomplete design or empty case");
    return d;
}

void write_report(const Design& d, const Sweep& s) {
    std::cout << std::setprecision(15)
        << "{\"width\":" << d.width << ",\"height\":" << d.height
        << ",\"fixed\":" << d.fixed << ",\"baseline\":" << d.baseline
        << ",\"selected\":" << s.selected << ",\"solves\":" << s.solves
        << ",\"options\":[";
    const char* sep = "";
    for (const auto& p : s.options) {
        std::cout << sep << "\n{\"site\":" << p.site << ",\"worst_mv\":" << p.worst_mv
                  << ",\"cases\":{";
        sep = ",";
        for (std::size_t j = 0; j < p.maps.size(); ++j) {
            const Map& m = p.maps[j];
            std::cout << (j ? "," : "") << '"' << d.loads[j].name
                      << "\":{\"peak_mv\":" << m.peak_mv << ",\"hot_node\":" << m.hot_node
                      << ",\"loss_mw\":" << m.loss_mw << ",\"kcl_a\":" << m.kcl_a
                      << ",\"drop_mv\":[";
            for (int i = 0; i < d.size(); ++i)
                std::cout << (i ? "," : "") << m.drop_mv[i];
            std::cout << "]}";
        }
        std::cout << "}}";
    }
    std::cout << "]}\n" << std::flush;
    check(bool(std::cout), "output write failed");
}
} // namespace

int main(int argc, char** argv) {
    try {
        check(argc == 2, "usage: grid-drop design.grid");
        std::ifstream file(argv[1]);
        check(file.is_open(), "cannot read design");
        const auto design = read_design(file);
        write_report(design, grid::evaluate(design));
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 2;
    }
}
