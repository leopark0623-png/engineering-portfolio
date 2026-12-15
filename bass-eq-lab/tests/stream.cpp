// Run one named, deterministic stream invariant per invocation.
#include "../src/bass_eq.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using Buffer = std::vector<double>;
using EQ = bass::Equalizer;
constexpr bass::Gains settings{5, -5, 3};

void check(bool valid) {
    if (!valid) throw std::runtime_error("stream invariant failed");
}

Buffer tone(std::size_t count) {
    Buffer out(count);
    for (std::size_t i = 0; i < count; ++i)
        out[i] = 0.2 * std::cos(i * 0.011) - 0.3 * std::sin(i * 0.431);
    return out;
}

void run(const std::string& name) {
    const int rate = 48000;
    const Buffer source = tone(3014);
    Buffer target = source;
    EQ eq(rate, 2, settings);
    if (name == "blocks") {
        check(eq.process(target.data(), target.size()));
        for (std::size_t frames : {1, 13, 64, 128, 257, 1024}) {
            Buffer b = source;
            eq.reset();
            for (std::size_t i = 0; i < b.size(); i += frames*2)
                check(eq.process(b.data()+i, std::min(frames*2, b.size()-i)));
            check(target == b);
        }
    } else if (name == "stereo") {
        Buffer left, right;
        for (std::size_t i=0; i<source.size(); i+=2) {
            left.push_back(source[i]);
            right.push_back(source[i+1]);
        }
        check(eq.process(target.data(), target.size()));
        for (int ch : {0,1}) {
            EQ mono(rate, 1, settings);
            Buffer& b = ch ? right : left;
            check(mono.process(b.data(), b.size()));
            for (std::size_t i=0; i<b.size(); ++i) check(target[2*i+ch] == b[i]);
        }
    } else if (name == "bypass") {
        EQ wet(rate, 2, settings);
        Buffer y = source;
        check(wet.process(y.data(), y.size()));
        eq.set_bypass(true);
        check(eq.process(target.data(), 1200));
        eq.set_bypass(false);
        check(eq.process(target.data()+1200, target.size()-1200));
        for (std::size_t i=0; i<target.size(); ++i) {
            int frame = int(i/2);
            double mix = std::clamp(frame<600 ? 239-frame : frame-599,0,240)/240.0;
            check(std::abs(target[i]-(mix*y[i]+(1-mix)*source[i])) < 1e-13);
        }
    } else if (name == "reverse") {
        Buffer wet = source;
        EQ reference(rate, 2, settings);
        check(reference.process(wet.data(), wet.size()));
        eq.set_bypass(true);
        check(eq.process(target.data(), 160));
        eq.set_bypass(false);
        check(eq.process(target.data()+160, target.size()-160));
        for (std::size_t i=0; i<target.size(); ++i) {
            int frame = int(i/2);
            double mix = std::min(240, frame<80 ? 239-frame : 161+frame-80)/240.0;
            check(std::abs(target[i]-(mix*wet[i]+(1-mix)*source[i])) < 1e-13);
        }
    } else if (name == "reject") {
        EQ reference(rate, 2, settings);
        check(eq.process(nullptr, 0));
        check(!eq.process(nullptr, 2));
        check(!eq.process(target.data(), 3));
        check(target == source);
        for (double bad : {1.01, -1.01, std::numeric_limits<double>::infinity(),
                           std::numeric_limits<double>::quiet_NaN()}) {
            double samples[] = {0.25,0.5,0.1,bad};
            check(!eq.process(samples, 4));
            check(samples[0] == 0.25 && samples[1] == 0.5);
        }
        Buffer b = source;
        check(reference.process(b.data(),b.size()) && eq.process(target.data(),target.size()));
        check(target == b);
    } else if (name == "reset") {
        check(eq.process(target.data(), target.size()));
        eq.reset();
        Buffer b = source;
        check(eq.process(b.data(), b.size()));
        check(target == b);
        eq.set_bypass(true);
        eq.reset();
        b = source;
        check(eq.process(b.data(), b.size()) && b == source);
    } else if (name == "tails") {
        for (int fs : {16000,44100,192000}) {
            for (int mask=0; mask<8; ++mask) {
                EQ extreme(fs, 1, {mask&1 ? 12. : -12.,mask&2 ? 12. : -12.,mask&4 ? 12. : -12.});
                Buffer b(fs);
                b[0] = 1.0;
                check(extreme.process(b.data(), b.size()));
                for (double y : b) check(std::isfinite(y));
                for (auto it=b.end()-100; it!=b.end(); ++it) check(std::abs(*it)<1e-12);
            }
        }
    } else if (name == "symmetry") {
        EQ up(rate,1,settings), down(rate,1,{-5,5,-3});
        Buffer b=source;
        for(auto& v:b) v*=0.15;
        const auto in=b;
        check(up.process(b.data(),b.size()) && down.process(b.data(),b.size()));
        for (std::size_t i=0; i<b.size(); ++i) check(std::abs(b[i]-in[i]) < 1e-10);
    } else if (name == "center") {
        for (int band : {0,1,2}) {
            const int centers[] = {80,450,2400};
            bass::Gains gains{0,0,0};
            gains[band] = 6.0;
            EQ single(rate, 1, gains);
            Buffer b(rate);
            for (int i=0; i<rate; ++i) b[i]=0.2*std::sin(2*std::acos(-1.0)*centers[band]*i/rate);
            check(single.process(b.data(),b.size()));
            double energy=0;
            for (int i=rate/2; i<rate; ++i) energy+=b[i]*b[i];
            check(std::abs(10*std::log10(energy/(0.01*rate))-6)<1e-9);
        }
    } else throw std::invalid_argument("unknown test");
}

int main(int argc, char** argv) {
    try {
        check(argc==2);
        run(argv[1]);
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
    return 0;
}
