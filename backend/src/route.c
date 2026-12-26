/*
 * Reconstruct a shortest directed path from the root in route[0] to the
 * unique vertex at distance zero. Distances come from a reverse BFS. Choose
 * the least admissible index at every step, regardless of input edge order.
 * Return length in vertices, 0 for unreachable or n + 1 for inconsistent data.
 */
#include <stddef.h>
#include <stdint.h>
typedef uint32_t u32;

size_t lattice_path(const u32 *restrict first, size_t n, const u32 *restrict to, size_t m,
                    const u32 *restrict distance, u32 *restrict route) {
    size_t v = route[0];
    for (size_t k = 0; k < n; ++k) {
        if (v >= n) return n + 1;
        u32 d = distance[v];
        if (d == UINT32_MAX) return 0;
        route[k] = (u32)v;
        if (d == 0) return k + 1;

        size_t end = first[v + 1];
        if (end > m) return n + 1;
        size_t best = n;
        for (size_t j = first[v]; j < end; ++j) {
            size_t w = to[j];
            if (w >= n) return n + 1;
            if (w < best && distance[w] == d - 1) best = w;
        }
        v = best;
    }
    return n + 1;
}
