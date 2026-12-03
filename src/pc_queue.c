#define _POSIX_C_SOURCE 200809L
#include "pc_queue.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static const char *buffer_error(int status)
{
    switch (status) {
    case BUFFER_OK: return "BUFFER_OK";
    case BUFFER_INVALID_ARGUMENT: return "BUFFER_INVALID_ARGUMENT";
    case BUFFER_FULL: return "BUFFER_FULL";
    case BUFFER_EMPTY: return "BUFFER_EMPTY";
    case BUFFER_SIZE_OVERFLOW: return "BUFFER_SIZE_OVERFLOW";
    case BUFFER_ALREADY_INITIALIZED: return "BUFFER_ALREADY_INITIALIZED";
    case BUFFER_NO_MEMORY: return "BUFFER_NO_MEMORY";
    default: return "unknown buffer status";
    }
}

_Noreturn void pc_sync_fatal(const char *operation, int error)
{
    fprintf(stderr, "fatal: %s: %s; terminating process (workers may be live)\n",
            operation, strerror(error));
    fflush(stderr);
    _Exit(PC_RUNTIME_ERROR);
}

static _Noreturn void fatal_buffer(const char *operation, int error)
{
    fprintf(stderr, "fatal: %s: %s (%d); terminating process\n",
            operation, buffer_error(error), error);
    fflush(stderr);
    _Exit(PC_RUNTIME_ERROR);
}

static int wait_retry(sem_t *semaphore)
{
    while (sem_wait(semaphore) == -1) {
        if (errno != EINTR) return errno;
    }
    return 0;
}

static enum pc_wait_reason take_permission(struct pc_queue *queue, sem_t *semaphore,
                                           enum pc_wait_reason reason, struct item item)
{
    for (;;) {
        if (sem_trywait(semaphore) == 0) return PC_WAIT_NONE;
        int error = errno;
        if (error == EINTR) continue;
        if (error != EAGAIN) pc_sync_fatal("sem_trywait permission", error);
        if (queue->waiting != NULL) queue->waiting(queue->observer_context, reason, item);
        error = wait_retry(semaphore);
        if (error != 0) pc_sync_fatal("sem_wait permission", error);
        return reason;
    }
}

static void post_checked(sem_t *semaphore, const char *operation)
{
    if (sem_post(semaphore) == -1) pc_sync_fatal(operation, errno);
}

static void take_guard(struct pc_queue *queue, sem_t *reserved)
{
    int error = wait_retry(&queue->guard);
    if (error != 0) {
        if (reserved != NULL) post_checked(reserved, "sem_post restore reserved permission");
        pc_sync_fatal("sem_wait guard", error);
    }
}

int pc_queue_init_buffer(struct pc_queue *queue, size_t capacity)
{
    int error = buffer_init(&queue->buffer, capacity);
    if (error == BUFFER_OK) return PC_OK;
    fprintf(stderr, "buffer_init: %s (%d)\n", buffer_error(error), error);
    return PC_RUNTIME_ERROR;
}

int pc_queue_init_semaphores(struct pc_queue *queue)
{
    if (sem_init(&queue->empty, 0, (unsigned int)queue->buffer.capacity) == -1) {
        fprintf(stderr, "sem_init empty: %s\n", strerror(errno));
        return PC_RUNTIME_ERROR;
    }
    queue->empty_initialized = 1;
    if (sem_init(&queue->full, 0, 0) == -1) {
        fprintf(stderr, "sem_init full: %s\n", strerror(errno));
        return PC_RUNTIME_ERROR;
    }
    queue->full_initialized = 1;
    if (sem_init(&queue->guard, 0, 1) == -1) {
        fprintf(stderr, "sem_init guard: %s\n", strerror(errno));
        return PC_RUNTIME_ERROR;
    }
    queue->guard_initialized = 1;
    return PC_OK;
}

static int destroy_semaphore(sem_t *semaphore, int initialized, const char *name)
{
    if (initialized && sem_destroy(semaphore) == -1) {
        fprintf(stderr, "sem_destroy %s: %s\n", name, strerror(errno));
        return PC_RUNTIME_ERROR;
    }
    return PC_OK;
}

int pc_queue_destroy(struct pc_queue *queue)
{
    /* The caller has joined all workers. */
    int status = destroy_semaphore(&queue->guard, queue->guard_initialized, "guard");
    if (destroy_semaphore(&queue->full, queue->full_initialized, "full") != PC_OK)
        status = PC_RUNTIME_ERROR;
    if (destroy_semaphore(&queue->empty, queue->empty_initialized, "empty") != PC_OK)
        status = PC_RUNTIME_ERROR;
    buffer_destroy(&queue->buffer);
    return status;
}

static void record_operation(struct pc_queue *queue, enum pc_operation op,
                             enum pc_actor actor, size_t actor_index, struct item item,
                             uint64_t sequence, enum pc_wait_reason reason)
{
    struct pc_record operation = {
        .op_seq = queue->enqueues + queue->dequeues,
        .op = op, .actor = actor, .actor_index = actor_index, .item = item,
        .enqueue_seq = sequence, .count_after = queue->buffer.count,
        .capacity = queue->buffer.capacity, .wait_reason = reason
    };
    queue->record(queue->observer_context, &operation);
}

void pc_queue_enqueue(struct pc_queue *queue, struct item item,
                      enum pc_actor actor, size_t actor_index)
{
    enum pc_wait_reason reason = take_permission(queue, &queue->empty, PC_WAIT_SLOT, item);
    take_guard(queue, &queue->empty);
    size_t slot = queue->buffer.tail;
    int error = buffer_push(&queue->buffer, item);
    if (error != BUFFER_OK) {
        post_checked(&queue->guard, "sem_post guard after failed push");
        post_checked(&queue->empty, "sem_post empty after failed push");
        fatal_buffer("buffer_push", error);
    }
    queue->slot_sequence[slot] = ++queue->enqueues;
    record_operation(queue, PC_ENQUEUE, actor, actor_index, item, queue->enqueues, reason);
    post_checked(&queue->guard, "sem_post guard after enqueue");
    post_checked(&queue->full, "sem_post full after enqueue");
}

struct item pc_queue_dequeue(struct pc_queue *queue, size_t consumer_index)
{
    enum pc_wait_reason reason = take_permission(queue, &queue->full, PC_WAIT_ITEM,
                                                 (struct item){.kind = ITEM_STOP});
    take_guard(queue, &queue->full);
    uint64_t sequence = queue->slot_sequence[queue->buffer.head];
    struct item item;
    int error = buffer_pop(&queue->buffer, &item);
    if (error != BUFFER_OK) {
        post_checked(&queue->guard, "sem_post guard after failed pop");
        post_checked(&queue->full, "sem_post full after failed pop");
        fatal_buffer("buffer_pop", error);
    }
    ++queue->dequeues;
    record_operation(queue, PC_DEQUEUE, PC_CONSUMER, consumer_index, item, sequence, reason);
    post_checked(&queue->guard, "sem_post guard after dequeue");
    post_checked(&queue->empty, "sem_post empty after dequeue");
    return item;
}

size_t pc_queue_count(struct pc_queue *queue)
{
    take_guard(queue, NULL);
    size_t count = queue->buffer.count;
    post_checked(&queue->guard, "sem_post guard after count snapshot");
    return count;
}

void pc_join_checked(pthread_t thread, const char *operation)
{
    int error = pthread_join(thread, NULL);
    if (error != 0) pc_sync_fatal(operation, error);
}

void pc_sleep_ms(unsigned int milliseconds)
{
    if (milliseconds == 0) return;
    struct timespec remaining = {
        .tv_sec = (time_t)(milliseconds / 1000U),
        .tv_nsec = (long)(milliseconds % 1000U) * 1000000L
    };
    while (nanosleep(&remaining, &remaining) == -1) {
        if (errno != EINTR) pc_sync_fatal("nanosleep", errno);
    }
}
