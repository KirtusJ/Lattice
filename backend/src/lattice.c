/*
 * Writer for the Lattice Canary module. The linker uses canary object exports.
 * All arrays are disjoint. CSR first[] is monotone and first[n] == m. Bounds
 * checks are explicit because a contract does not prove the CSR data valid.
 */
#include <stddef.h>
#include <stdint.h>
typedef uint32_t u32;

/* The caller supplies the source role explicitly. Never infer it from graph position. */
int lattice_pins(const u32 *restrict rows, size_t n, u32 *restrict flags) {
    for (size_t i = 0; i < n; ++i) {
        u32 role = rows[3*i + 2];
        if (role > 2) return 0;
        flags[i] = rows[3*i] == rows[3*i + 1] ? 0 : 1 + (role == 2);
    }
    return 1;
}

void lattice_degrees(const u32 *restrict forward, const u32 *restrict reverse, size_t n,
                     u32 *restrict incoming, u32 *restrict outgoing, u32 *restrict orphan) {
    for (size_t i = 0; i < n; ++i) {
        u32 in = reverse[i+1] - reverse[i];
        u32 out = forward[i+1] - forward[i];
        incoming[i] = in;
        outgoing[i] = out;
        orphan[i] = (in | out) == 0;
    }
}

/*
 * Kosaraju first pass. The live DFS stack grows from the left and vertices
 * in decreasing finish time accumulate from the right. Each step starts one
 * vertex scan, pops a frame, or consumes one edge. No recursion.
 */
int lattice_finish(const u32 *restrict first, size_t n, const u32 *restrict to, size_t m,
                   u32 *restrict cursor, u32 *restrict order) {
    for (size_t i = 0; i < n; ++i) cursor[i] = UINT32_MAX;
    size_t root = 0, top = 0, free_end = n;
    for (size_t step = 0; step < 2*n + m; ++step) {
        if (!top) {
            if (root >= n) break;
            size_t v = root++;
            if (cursor[v] == UINT32_MAX) {
                cursor[v] = first[v];
                order[0] = (u32)v;
                top = 1;
            }
            continue;
        }
        if (top > n) return 0;
        size_t v = order[top - 1];
        if (v >= n) return 0;
        size_t j = cursor[v];
        if (j < first[v+1]) {
            if (j >= m) return 0;
            size_t w = to[j];
            if (w >= n) return 0;
            cursor[v] = (u32)(j + 1);
            if (cursor[w] == UINT32_MAX) {
                if (top >= n) return 0;
                order[top++] = (u32)w;
                cursor[w] = first[w];
            }
        } else {
            if (!free_end || free_end > n) return 0;
            --top;
            order[--free_end] = (u32)v;
        }
    }
    return free_end == 0;
}

/*
 * Kosaraju second pass on the transpose. Use the upper half of work[] as
 * the component queue, and the lower half for 0 unseen, 1 seen, 2 cyclic.
 * A singleton counts as cyclic precisely when it has a self-reference.
 */
int lattice_cycles(const u32 *restrict first, size_t n, const u32 *restrict to, size_t m,
                   const u32 *restrict order, u32 *restrict work) {
    for (size_t i = 0; i < n; ++i) work[i] = 0;
    for (size_t i = 0; i < n; ++i) {
        size_t start = order[i];
        if (start >= n) return 0;
        if (work[start]) continue;
        size_t tail = 1;
        work[n] = (u32)start;
        work[start] = 1;
        for (size_t head = 0; head < tail; ++head) {
            if (head >= n) return 0;
            size_t v = work[n + head];
            if (v >= n) return 0;
            size_t end = first[v+1];
            if (end > m) return 0;
            for (size_t j = first[v]; j < end; ++j) {
                size_t w = to[j];
                if (w >= n) return 0;
                if (v == w) work[v] = 2;
                if (!work[w]) {
                    if (tail >= n) return 0;
                    work[w] = 1;
                    work[n + tail++] = (u32)w;
                }
            }
        }
        if (tail > 1) {
            for (size_t k = 0; k < tail; ++k) {
                if (k >= n) return 0;
                size_t v = work[n + k];
                if (v >= n) return 0;
                work[v] = 2;
            }
        }
    }
    return 1;
}
