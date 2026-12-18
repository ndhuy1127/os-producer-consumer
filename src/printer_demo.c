#define _POSIX_C_SOURCE 200809L
#include "printer_demo.h"
#include "pc_queue.h"

#include <errno.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <string.h>
#include <time.h>

enum { QUEUE_CAPACITY = 2, PAGE_MS = 200 };
enum sender { SENDER_A, SENDER_B, SENDER_C, SENDER_COUNT };
enum job_id { J01, J02, J03, J04, JOB_COUNT };
enum { TRACE_CAPACITY = 4 * (JOB_COUNT + 1) + 2 * JOB_COUNT };

struct job {
    const char *id, *file;
    enum sender sender;
    int pages;
};

static const struct job jobs[] = {
    [J01] = {"J01", "BaoCao.pdf", SENDER_A, 8},
    [J02] = {"J02", "DeCuong.pdf", SENDER_B, 2},
    [J03] = {"J03", "BaiTap.pdf", SENDER_C, 3},
    [J04] = {"J04", "PhuLuc.pdf", SENDER_A, 1}
};

enum milestone {
    READY = 0,
    MACHINE_WAITING = 1 << 0,
    FIRST_PRINTING = 1 << 1,
    SECOND_QUEUED = 1 << 2,
    THIRD_QUEUED = 1 << 3,
    FOURTH_WAITING = 1 << 4,
    FOURTH_QUEUED = 1 << 5
};

struct submission {
    enum job_id job;
    enum milestone prerequisite;
};

static const struct submission submissions[SENDER_COUNT][2] = {
    [SENDER_A] = {{J01, READY}, {J04, THIRD_QUEUED}},
    [SENDER_B] = {{J02, FIRST_PRINTING}},
    [SENDER_C] = {{J03, SECOND_QUEUED}}
};
static const size_t submission_counts[SENDER_COUNT] = {2, 1, 1};
static const enum milestone queued_milestone[] = {
    [J01] = READY, [J02] = SECOND_QUEUED, [J03] = THIRD_QUEUED, [J04] = FOURTH_QUEUED
};

enum event_type {
    WAIT_SLOT, WAIT_ITEM, ENQUEUE, DEQUEUE, PRINT_START, PRINT_DONE, STOP_ENQUEUE, STOP_DEQUEUE
};

struct printer_event {
    enum event_type type;
    uint64_t elapsed_ms;
    struct pc_record record;
};

static const struct {
    const char *name, *label;
} event_labels[] = {
    [WAIT_SLOT] = {"WAIT_SLOT", "CHỜ CHỖ TRỐNG"},
    [WAIT_ITEM] = {"WAIT_ITEM", "MÁY CHỜ LỆNH"},
    [ENQUEUE] = {"ENQUEUE", "ĐÃ GỬI"},
    [DEQUEUE] = {"DEQUEUE", "ĐÃ LẤY LỆNH"},
    [PRINT_START] = {"PRINT_START", "BẮT ĐẦU IN"},
    [PRINT_DONE] = {"PRINT_DONE", "IN XONG"},
    [STOP_ENQUEUE] = {"STOP_ENQUEUE", "GỬI STOP"},
    [STOP_DEQUEUE] = {"STOP_DEQUEUE", "NHẬN STOP"}
};

struct printer_demo {
    enum printer_scenario scenario;
    struct pc_queue queue;
    pthread_mutex_t gate_mutex;
    pthread_cond_t gate_changed;
    unsigned int milestones;
    bool cancelled;
    struct timespec started_at;
    atomic_size_t event_count;
    struct printer_event events[TRACE_CAPACITY];
    size_t documents, pages; /* Written only by the printer. Read after join. */
    size_t final_count;
    size_t senders_created, senders_joined;
    size_t printers_created, printers_joined;
};

struct sender_args {
    struct printer_demo *demo;
    enum sender sender;
};

static void check_thread(int error, const char *operation)
{
    if (error != 0) pc_sync_fatal(operation, error);
}

static void announce(struct printer_demo *demo, enum milestone milestone)
{
    if (milestone == READY) return;
    check_thread(pthread_mutex_lock(&demo->gate_mutex), "pthread_mutex_lock printer gate");
    demo->milestones |= (unsigned int)milestone;
    check_thread(pthread_cond_broadcast(&demo->gate_changed), "pthread_cond_broadcast printer gate");
    check_thread(pthread_mutex_unlock(&demo->gate_mutex), "pthread_mutex_unlock printer gate");
}

static bool wait_for(struct printer_demo *demo, enum milestone milestone)
{
    check_thread(pthread_mutex_lock(&demo->gate_mutex), "pthread_mutex_lock printer gate");
    while (milestone != READY && !demo->cancelled &&
           (demo->milestones & (unsigned int)milestone) == 0) {
        check_thread(pthread_cond_wait(&demo->gate_changed, &demo->gate_mutex), "pthread_cond_wait printer gate");
    }
    bool proceed = !demo->cancelled;
    check_thread(pthread_mutex_unlock(&demo->gate_mutex), "pthread_mutex_unlock printer gate");
    return proceed;
}

static void cancel_gates(struct printer_demo *demo)
{
    check_thread(pthread_mutex_lock(&demo->gate_mutex), "pthread_mutex_lock printer gate");
    demo->cancelled = true;
    check_thread(pthread_cond_broadcast(&demo->gate_changed), "pthread_cond_broadcast printer gate");
    check_thread(pthread_mutex_unlock(&demo->gate_mutex), "pthread_mutex_unlock printer gate");
}

static void capture(struct printer_demo *demo, enum event_type type, struct pc_record record)
{
    /* Each thread owns its reserved entry. Main reads the trace after all joins. */
    size_t index = atomic_fetch_add_explicit(&demo->event_count, 1, memory_order_relaxed);
    if (index >= TRACE_CAPACITY) pc_sync_fatal("printer event capacity", EOVERFLOW);
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) == -1) pc_sync_fatal("clock_gettime printer", errno);
    int64_t elapsed_ns = (int64_t)(now.tv_sec - demo->started_at.tv_sec) * 1000000000 +
                         (now.tv_nsec - demo->started_at.tv_nsec);
    demo->events[index] = (struct printer_event){type, (uint64_t)(elapsed_ns / 1000000), record};
}

static void capture_queue(void *opaque, const struct pc_record *record)
{
    enum event_type type;
    if (record->item.kind == ITEM_STOP) {
        type = record->op == PC_ENQUEUE ? STOP_ENQUEUE : STOP_DEQUEUE;
    } else {
        type = record->op == PC_ENQUEUE ? ENQUEUE : DEQUEUE;
    }
    capture(opaque, type, *record);
}

static void capture_wait(void *opaque, enum pc_wait_reason reason, struct item item)
{
    struct printer_demo *demo = opaque;
    if (reason == PC_WAIT_ITEM) {
        capture(demo, WAIT_ITEM, (struct pc_record){.item = item});
        if (demo->scenario == PRINTER_EMPTY) announce(demo, MACHINE_WAITING);
    } else if (item.kind == ITEM_DATA) {
        capture(demo, WAIT_SLOT, (struct pc_record){.item = item});
        if (demo->scenario == PRINTER_FULL && item.id == J04) announce(demo, FOURTH_WAITING);
    }
}

static bool all_senders(enum printer_scenario scenario)
{
    return scenario == PRINTER_FULL || scenario == PRINTER_FREE;
}

static void *send_jobs(void *opaque)
{
    const struct sender_args *args = opaque;
    struct printer_demo *demo = args->demo;
    size_t count = all_senders(demo->scenario) ? submission_counts[args->sender] : 1;
    for (size_t i = 0; i < count; ++i) {
        struct submission entry = submissions[args->sender][i];
        /* free has no milestones: each sender submits its own list at once. */
        enum milestone prerequisite = demo->scenario == PRINTER_EMPTY ? MACHINE_WAITING :
                                      demo->scenario == PRINTER_FREE ? READY : entry.prerequisite;
        if (!wait_for(demo, prerequisite)) break;
        struct item item = {ITEM_DATA, entry.job, jobs[entry.job].pages};
        pc_queue_enqueue(&demo->queue, item, PC_PRODUCER, args->sender);
        if (demo->scenario == PRINTER_FULL) announce(demo, queued_milestone[entry.job]);
    }
    return NULL;
}

static void *print_jobs(void *opaque)
{
    struct printer_demo *demo = opaque;
    for (;;) {
        struct item item = pc_queue_dequeue(&demo->queue, 0);
        if (item.kind == ITEM_STOP) return NULL;
        if (item.id >= JOB_COUNT || item.value != jobs[item.id].pages)
            pc_sync_fatal("printer job payload", EINVAL);

        struct pc_record event_record = {.item = item};
        capture(demo, PRINT_START, event_record);
        if (demo->scenario == PRINTER_FULL && item.id == J01) announce(demo, FIRST_PRINTING);
        pc_sleep_ms(PAGE_MS * (unsigned int)item.value);
        if (demo->scenario == PRINTER_FULL && item.id == J01) wait_for(demo, FOURTH_WAITING);
        capture(demo, PRINT_DONE, event_record);
        ++demo->documents;
        demo->pages += (size_t)item.value;
        if (demo->scenario == PRINTER_FULL && item.id == J02) wait_for(demo, FOURTH_QUEUED);
    }
}

static int run_workers(struct printer_demo *demo, size_t sender_count)
{
    pthread_t printer, senders[SENDER_COUNT];
    struct sender_args args[SENDER_COUNT];
    int error = pthread_create(&printer, NULL, print_jobs, demo);
    if (error != 0) {
        fprintf(stderr, "printer demo: pthread_create printer: %s\n", strerror(error));
        return PC_RUNTIME_ERROR;
    }
    demo->printers_created = 1;
    for (size_t p = 0; p < sender_count; ++p) {
        args[p] = (struct sender_args){demo, (enum sender)p};
        error = pthread_create(&senders[p], NULL, send_jobs, &args[p]);
        if (error != 0) {
            fprintf(stderr, "printer demo: pthread_create sender %c: %s\n", 'A' + (int)p, strerror(error));
            cancel_gates(demo);
            break;
        }
        ++demo->senders_created;
    }
    for (size_t p = 0; p < demo->senders_created; ++p) {
        pc_join_checked(senders[p], "pthread_join printer sender");
        ++demo->senders_joined;
    }
    pc_queue_enqueue(&demo->queue, (struct item){.kind = ITEM_STOP}, PC_MAIN, 0);
    pc_join_checked(printer, "pthread_join printer");
    demo->printers_joined = 1;
    return error == 0 ? PC_OK : PC_RUNTIME_ERROR;
}

/* Replay the trace: FIFO, one job printed at a time, slot counts and STOP.
 * order[] holds DATA jobs in enqueue order; scripted scenarios also require
 * that order to be J01, J02, J03, J04. */
static bool verify_trace(const struct printer_demo *demo, size_t job_count)
{
    size_t enqueues = 0, dequeues = 0, started = 0, done = 0, pages = 0;
    uint64_t order[JOB_COUNT] = {0};
    bool seen[JOB_COUNT] = {false};
    bool required_wait = false, scripted = demo->scenario != PRINTER_FREE;
    size_t count = atomic_load_explicit(&demo->event_count, memory_order_relaxed);
    for (size_t i = 0; i < count; ++i) {
        const struct printer_event *event = &demo->events[i];
        const struct pc_record *record = &event->record;
        const struct item item = record->item;
        if (item.kind == ITEM_DATA && (item.id >= job_count || item.value != jobs[item.id].pages))
            return false;
        switch (event->type) {
        case WAIT_ITEM:
            if (demo->scenario == PRINTER_EMPTY && enqueues == 0) required_wait = true;
            continue;
        case WAIT_SLOT:
            if (demo->scenario == PRINTER_FULL && item.id == J04 && enqueues == 3 &&
                dequeues == 1 && started == 1 && done == 0) required_wait = true;
            continue;
        case PRINT_START:
            if (started != done || dequeues != started + 1 || item.id != order[started]) return false;
            ++started;
            continue;
        case PRINT_DONE:
            if (started != done + 1 || item.id != order[done]) return false;
            ++done;
            pages += (size_t)item.value;
            continue;
        case ENQUEUE:
            if (enqueues >= job_count || seen[item.id] || record->actor != PC_PRODUCER ||
                record->actor_index != jobs[item.id].sender) return false;
            if (scripted && item.id != enqueues) return false;
            /* Sender A submits J01 before J04 in every scenario. */
            if (item.id == J04 && !seen[J01]) return false;
            if (demo->scenario == PRINTER_FULL && item.id == J04 &&
                (!required_wait || dequeues != 2)) return false;
            seen[item.id] = true;
            order[enqueues] = item.id;
            break;
        case DEQUEUE:
            if (dequeues >= job_count || dequeues >= enqueues ||
                item.id != order[dequeues] || dequeues != done) return false;
            break;
        case STOP_ENQUEUE:
            if (enqueues != job_count || record->actor != PC_MAIN) return false;
            break;
        case STOP_DEQUEUE:
            if (dequeues != job_count || done != job_count) return false;
            break;
        }
        size_t enqueue_seq;
        if (record->op == PC_ENQUEUE) enqueue_seq = ++enqueues;
        else enqueue_seq = ++dequeues;
        if (dequeues > enqueues || enqueues - dequeues > QUEUE_CAPACITY ||
            record->capacity != QUEUE_CAPACITY || record->count_after != enqueues - dequeues ||
            record->op_seq != enqueues + dequeues || record->enqueue_seq != enqueue_seq)
            return false;
    }
    return enqueues == job_count + 1 && dequeues == enqueues && started == job_count &&
           done == job_count && demo->documents == done && demo->pages == pages &&
           (demo->scenario == PRINTER_ONE || demo->scenario == PRINTER_FREE || required_wait) &&
           demo->final_count == 0;
}

static int print_trace(FILE *output, const struct printer_demo *demo, int status)
{
    size_t count = atomic_load_explicit(&demo->event_count, memory_order_relaxed);
    size_t stop_enqueued = 0, stop_dequeued = 0;
    for (size_t i = 0; i < count; ++i) {
        const struct printer_event *event = &demo->events[i];
        const struct pc_record *record = &event->record;
        if (fprintf(output, "t_ms=%" PRIu64 " event_seq=%zu event=%s",
                    event->elapsed_ms, i + 1, event_labels[event->type].name) < 0) return PC_RUNTIME_ERROR;
        if (record->item.kind == ITEM_DATA && record->item.id < JOB_COUNT) {
            const struct job *job = &jobs[record->item.id];
            if (fprintf(output, " id=%s user=%c file=%s pages=%d",
                        job->id, 'A' + (int)job->sender, job->file, record->item.value) < 0)
                return PC_RUNTIME_ERROR;
        } else if (fputs(" id=- user=- file=- pages=-", output) == EOF) {
            return PC_RUNTIME_ERROR;
        }
        if (record->op_seq != 0 &&
            fprintf(output, " op_seq=%" PRIu64 " enqueue_seq=%" PRIu64 " count_after=%zu capacity=%zu",
                    record->op_seq, record->enqueue_seq, record->count_after, record->capacity) < 0)
            return PC_RUNTIME_ERROR;
        if (fprintf(output, " | %s\n", event_labels[event->type].label) < 0) return PC_RUNTIME_ERROR;
        stop_enqueued += event->type == STOP_ENQUEUE;
        stop_dequeued += event->type == STOP_DEQUEUE;
    }
    if (fprintf(output,
                "printer: documents=%zu pages=%zu final_count=%zu stop_enqueued=%zu stop_dequeued=%zu "
                "created=%zuP/%zuC joined=%zuP/%zuC verification=%s run_status=%d\n",
                demo->documents, demo->pages, demo->final_count, stop_enqueued, stop_dequeued,
                demo->senders_created, demo->printers_created, demo->senders_joined, demo->printers_joined,
                status == PC_OK ? "PASS" : "FAIL", status) < 0 || fflush(output) == EOF)
        return PC_RUNTIME_ERROR;
    return PC_OK;
}

int printer_demo_run(enum printer_scenario scenario, FILE *output)
{
    if (scenario < PRINTER_ONE || scenario > PRINTER_FREE || output == NULL) return PC_CONFIG_ERROR;
    struct printer_demo demo = {.scenario = scenario};
    uint64_t slot_sequence[QUEUE_CAPACITY];
    demo.queue.slot_sequence = slot_sequence;
    demo.queue.observer_context = &demo;
    demo.queue.record = capture_queue;
    demo.queue.waiting = capture_wait;
    atomic_init(&demo.event_count, 0);

    if (clock_gettime(CLOCK_MONOTONIC, &demo.started_at) == -1) {
        fprintf(stderr, "printer demo: clock_gettime: %s\n", strerror(errno));
        return PC_RUNTIME_ERROR;
    }
    int error = pthread_mutex_init(&demo.gate_mutex, NULL);
    if (error != 0) {
        fprintf(stderr, "printer demo: pthread_mutex_init: %s\n", strerror(error));
        return PC_RUNTIME_ERROR;
    }
    error = pthread_cond_init(&demo.gate_changed, NULL);
    if (error != 0) {
        fprintf(stderr, "printer demo: pthread_cond_init: %s\n", strerror(error));
        pthread_mutex_destroy(&demo.gate_mutex);
        return PC_RUNTIME_ERROR;
    }

    int status = pc_queue_init_buffer(&demo.queue, QUEUE_CAPACITY);
    if (status == PC_OK) status = pc_queue_init_semaphores(&demo.queue);
    bool initialized = status == PC_OK;
    if (initialized) {
        size_t sender_count = all_senders(scenario) ? SENDER_COUNT : 1;
        size_t job_count = all_senders(scenario) ? JOB_COUNT : 1;
        status = run_workers(&demo, sender_count);
        demo.final_count = demo.queue.buffer.count;
        if (status == PC_OK && !verify_trace(&demo, job_count)) {
            fprintf(stderr, "printer demo: trace verification failed\n");
            status = PC_RUNTIME_ERROR;
        }
    }
    if (pc_queue_destroy(&demo.queue) != PC_OK) status = PC_RUNTIME_ERROR;
    int cond_error = pthread_cond_destroy(&demo.gate_changed);
    int mutex_error = pthread_mutex_destroy(&demo.gate_mutex);
    if (cond_error != 0 || mutex_error != 0) {
        fprintf(stderr, "printer demo: gate cleanup: %s\n", strerror(cond_error != 0 ? cond_error : mutex_error));
        status = PC_RUNTIME_ERROR;
    }
    if (initialized && print_trace(output, &demo, status) != PC_OK) {
        fprintf(stderr, "printer demo: log output failed: %s\n", strerror(errno));
        status = PC_RUNTIME_ERROR;
    }
    return status;
}
