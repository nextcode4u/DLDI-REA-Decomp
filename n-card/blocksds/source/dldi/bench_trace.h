#ifndef NRIO_BENCH_TRACE_H
#define NRIO_BENCH_TRACE_H

#include <stdint.h>

#define NRIO_TRACE_OFFSET 0x80u
#define NRIO_TRACE_MAGIC 0x544F4952u /* "RIOT" */
#define NRIO_TRACE_VERSION 1u
#define NRIO_TRACE_NO_STATUS 0x100u

enum nrio_trace_error {
    NRIO_TRACE_OK, NRIO_TRACE_ARGUMENT, NRIO_TRACE_NOT_READY,
    NRIO_TRACE_RANGE, NRIO_TRACE_BUS, NRIO_TRACE_NAND, NRIO_TRACE_FTL
};

struct nrio_bench_trace {
    uint32_t magic, version;
    uint32_t calls, successes;
    uint32_t error, sector, count, capacity, nand_status;
};

#ifdef NRIO_BENCH_TRACE
extern volatile struct nrio_bench_trace nrio_bench_trace;
extern unsigned nrio_trace_nand_status;
#endif

#endif
