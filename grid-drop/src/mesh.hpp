#pragma once

#include <algorithm>
#include <cmath>
#include <numeric>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace grid {
using Vec = std::vector<double>;

struct Workload {
    std::string name;
    Vec current_a;
};

struct Design {
    int width, height;
    double horizontal, vertical, contact;  // milliohms
    int fixed, baseline;
    std::vector<Workload> loads;

    int size() const { return width * height; }
    bool edge(int p) const {
        int x = p % width, y = p / width;
        return x == 0 || x == width - 1 || y == 0 || y == height - 1;
    }
    std::vector<int> sites() const {
        std::vector<int> result;
        for (int p = 0; p < size(); ++p)
            if (edge(p) && p != fixed) result.push_back(p);
        return result;
    }
};

inline double dot(const Vec& x, const Vec& y) {
    return std::inner_product(x.begin(), x.end(), y.begin(), 0.0);
}

// Voltage drops in mV, current in A. The reference mesh has only the fixed feed.
// Every undirected branch is stored once. No dense conductance matrix is formed.
class Mesh {
    struct Branch {
        int a, b;
        double conductance;
    };
    const Design& d;
    std::vector<Branch> branches;
    Vec diagonal;

    void connect(int a, int b, double resistance) {
        const double g = 1.0 / resistance;
        branches.push_back({a, b, g});
        diagonal[a] += g;
        diagonal[b] += g;
    }

    void apply(const Vec& x, Vec& y) const {
        std::fill(y.begin(), y.end(), 0.0);
        for (const auto& [a, b, g] : branches) {
            const double i = g * (x[a] - x[b]);
            y[a] += i;
            y[b] -= i;
        }
        y[d.fixed] += x[d.fixed] / d.contact;
    }

public:
    explicit Mesh(const Design& input) : d(input), diagonal(d.size()) {
        for (int n = 0; n < d.size(); ++n) {
            if (n % d.width + 1 < d.width) connect(n, n + 1, d.horizontal);
            if (n + d.width < d.size()) connect(n, n + d.width, d.vertical);
        }
        diagonal[d.fixed] += 1.0 / d.contact;
    }

    // Jacobi-preconditioned conjugate gradient. One connected grid plus
    // a positive conductance to the source has a positive definite operator.
    Vec solve(const Vec& rhs) const {
        Vec x(d.size()), residual = rhs, z(d.size()), p(d.size()), ap(d.size());
        const double norm2 = dot(rhs, rhs);
        if (norm2 == 0.0) return x;
        double previous = 0.0;
        for (int step = 0; step < 4 * d.size(); ++step) {
            for (int i = 0; i < d.size(); ++i) z[i] = residual[i] / diagonal[i];
            const double rz = dot(residual, z);
            const double beta = step == 0 ? 0.0 : rz / previous;
            for (int i = 0; i < d.size(); ++i) p[i] = z[i] + beta * p[i];
            apply(p, ap);
            const double curvature = dot(p, ap);
            if (!(curvature > 0.0) || !std::isfinite(curvature))
                throw std::runtime_error("invalid search direction");
            const double alpha = rz / curvature;
            for (int i = 0; i < d.size(); ++i) {
                x[i] += alpha * p[i];
                residual[i] -= alpha * ap[i];
            }
            if (dot(residual, residual) <= 1e-22 * norm2) return x;
            previous = rz;
        }
        throw std::runtime_error("iteration limit reached");
    }

    // Recompute currents on the FULL two-contact network after the update.
    double kcl_error(const Vec& x, int site, const Vec& load) const {
        Vec balance(d.size());
        apply(x, balance);
        balance[site] += x[site] / d.contact;
        double worst = 0.0;
        for (int i = 0; i < d.size(); ++i) {
            const double err = std::abs(balance[i] - load[i]);
            if (!std::isfinite(err)) throw std::runtime_error("non-finite branch current");
            worst = std::max(worst, err);
        }
        return worst;
    }
};

struct Map {
    Vec drop_mv;
    double peak_mv, loss_mw, kcl_a;
    int hot_node;
};

struct Placement {
    int site;
    double worst_mv;
    std::vector<Map> maps;
};

struct Sweep {
    std::vector<Placement> options;
    int selected = -1;
    int solves = 0;
};

inline Sweep evaluate(const Design& d) {
    const auto sites = d.sites();
    if (sites.size() * d.loads.size() * d.size() > 1048576u)
        throw std::runtime_error("too many output values, reduce mesh size or case count");
    const Mesh mesh(d);
    Sweep sweep;
    std::vector<Vec> base;
    for (const auto& load : d.loads) {
        base.push_back(mesh.solve(load.current_a));
        ++sweep.solves;
    }
    for (const int site : sites) {
        Vec unit(d.size());
        unit[site] = 1.0;
        const Vec response = mesh.solve(unit);
        ++sweep.solves;
        Placement option{site, 0.0, {}};
        for (std::size_t s = 0; s < base.size(); ++s) {
            // A second feed injects I = (original drop - response[site]*I)/R.
            const double injection = base[s][site] / (d.contact + response[site]);
            Vec drop = base[s];
            for (int i = 0; i < d.size(); ++i) drop[i] -= response[i] * injection;
            const Vec& current = d.loads[s].current_a;
            const double error = mesh.kcl_error(drop, site, current);
            const double total = std::accumulate(current.begin(), current.end(), 0.0);
            if (error > 1e-8 * std::max(1.0, total))
                throw std::runtime_error("two-contact KCL check failed");
            const auto peak = std::max_element(drop.begin(), drop.end());
            const int hot = static_cast<int>(peak - drop.begin());
            const double maximum = *peak;
            const double loss = dot(drop, current);
            option.worst_mv = std::max(option.worst_mv, maximum);
            option.maps.push_back({std::move(drop), maximum, loss, error, hot});
        }
        sweep.options.push_back(std::move(option));
    }
    const auto best = std::min_element(sweep.options.begin(), sweep.options.end(),
        [](const auto& a, const auto& b) { return a.worst_mv < b.worst_mv; });
    // Deterministic row-major tie break at the numerical resolution of the model.
    const double tol = 1e-9 * std::max(1.0, best->worst_mv);
    for (const auto& p : sweep.options) {
        if (p.worst_mv <= best->worst_mv + tol) {
            sweep.selected = p.site;
            break;
        }
    }
    return sweep;
}
} // namespace grid
