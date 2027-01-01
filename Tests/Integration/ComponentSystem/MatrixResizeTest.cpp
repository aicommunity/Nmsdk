#include <cmath>
#include <Math/MDMatrix.h>
#include <cstdio>
#include <cstdlib>

namespace {
void require(bool ok, int line) {
    if (!ok) {
        std::fprintf(stderr, "Matrix resize check failed on line %d\n", line);
        std::exit(1);
    }
}
#define REQUIRE(expr) require((expr), __LINE__)

template<class T> void cases(const char* type) {
    unsigned cases = 0, copied = 0, extended = 0;
    for (int reserve = 0; reserve <= 1; ++reserve)
    for (int fromRows = 0; fromRows <= 8; ++fromRows)
    for (int fromCols = 0; fromCols <= 8; ++fromCols)
    for (int rows = 0; rows <= 8; ++rows)
    for (int cols = 0; cols <= 8; ++cols) {
        RDK::MDMatrix<T> m;
        if (reserve) m.Assign(9, 9, T(195));
        m.Resize(fromRows, fromCols);
        for (int i = 0; i < fromRows; ++i)
            for (int j = 0; j < fromCols; ++j)
                m(i, j) = T(i * 10 + j + 1);
        auto* const previous = m.Data;
        m.Resize(rows, cols, T(211));
        REQUIRE(m.GetRows() == rows && m.GetCols() == cols);
        if (reserve) {
            REQUIRE(m.Data == previous);
            if (fromRows > 1 && rows > 1 && fromCols > 0 && fromCols < cols) ++extended;
        }
        for (int i = 0; i < rows; ++i)
            for (int j = 0; j < cols; ++j) {
                const T expected = (i < fromRows && j < fromCols) ? T(i * 10 + j + 1) : T(211);
                REQUIRE(m(i, j) == expected);
                ++copied;
            }
        ++cases;
    }
    REQUIRE(cases == 13122 && extended == 1372 && copied == 209952);
    std::printf("%s shapes=%u widening-in-place=%u values=%u\n", type, cases, extended, copied);
}

void assignment() {
    RDK::MDMatrix<double> m;
    for (int cols = 0; cols < 9; ++cols) {
        m.Assign(2, cols, 2.5);
        m.Assign(2, 1, 0.0);
        REQUIRE(m.GetRows() == 2 && m.GetCols() == 1 && m(0, 0) == 0.0 && m(1, 0) == 0.0);
    }
    // Both public overloads reject negative dimensions. Inspect only the retained shape and data.
    m(0, 0) = 17.0;
    m.Resize(2, -1);
    m.Resize(-1, 2);
    REQUIRE(!m.Resize(RDK::MMatrixSize(2, -1)));
    REQUIRE(!m.Resize(RDK::MMatrixSize(-1, 2)));
    REQUIRE(m.GetRows() == 2 && m.GetCols() == 1 && m(0, 0) == 17.0);
}

void cable() {
    RDK::MDMatrix<double> m;
    m.Assign(160, 27, 0.0);
    for (int i = 0; i < 160; ++i)
        for (int j = 0; j < 27; ++j)
            m(i, j) = 100 * i + j;
    auto* const data = m.Data;
    m.Resize(637, 4, -1.0);
    REQUIRE(m.Data == data);
    for (int i = 0; i < 637; ++i)
        for (int j = 0; j < 4; ++j)
            REQUIRE(m(i, j) == (i < 160 ? 100 * i + j : -1.0));
    m.Resize(160, 27, 0.5);
    REQUIRE(m.Data == data);
    for (int i = 0; i < 160; ++i)
        for (int j = 0; j < 27; ++j)
            REQUIRE(m(i, j) == (j < 4 ? 100 * i + j : 0.5));
}
} // namespace

int main() {
    cases<double>("double");
    cases<float>("float");
    cases<int>("int");
    assignment();
    cable();
    std::puts("PASS frequency assignment, dimension checks and cable grid");
}
