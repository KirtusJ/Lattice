/* The checked code uses the x86-64 System V ABI. Clang preserves the
   additional Win64 nonvolatile registers and arranges stack arguments. */
typedef unsigned long long Size;
typedef unsigned int *Rows;

#define BRIDGE(result, name, params, args)                 \
    extern result __attribute__((sysv_abi)) name params;   \
    __declspec(dllexport) result win_##name params { return name args; }

#define WALK(result, name) \
    BRIDGE(result, name, (Rows a, Size b, Rows c, Size d, Rows e, Rows f), (a,b,c,d,e,f))

BRIDGE(int, canary_links, (Rows a, Rows b, Size c, Rows d, Size e, Rows f), (a,b,c,d,e,f))
WALK(Size, canary_reach)
WALK(int, lattice_finish)
WALK(int, lattice_cycles)
BRIDGE(void, lattice_degrees, (Rows a, Rows b, Size c, Rows d, Rows e, Rows f), (a,b,c,d,e,f))
BRIDGE(int, lattice_pins, (Rows a, Size b, Rows c), (a,b,c))
WALK(Size, lattice_path)
