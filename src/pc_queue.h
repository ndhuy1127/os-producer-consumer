#ifndef OS_PC_QUEUE_H
#define OS_PC_QUEUE_H

#include <pthread.h>
#include <semaphore.h>
#include "buffer.h"
#include "pc.h"

/* Internal shared FIFO. The caller owns slot_sequence and observer_context.
 * The record observer runs inside guard. The waiting observer runs outside it,
 * after EAGAIN and before sem_wait. Neither observer may enter the queue. */
struct pc_queue {
    struct buffer buffer;
    sem_t empty, full, guard;
    int empty_initialized, full_initialized, guard_initialized;
    uint64_t *slot_sequence;
    uint64_t enqueues, dequeues;
    void *observer_context;
    void (*record)(void *context, const struct pc_record *operation);
    void (*waiting)(void *context, enum pc_wait_reason reason, struct item item);
};

int pc_queue_init_buffer(struct pc_queue *queue, size_t capacity);
int pc_queue_init_semaphores(struct pc_queue *queue);
int pc_queue_destroy(struct pc_queue *queue);
void pc_queue_enqueue(struct pc_queue *queue, struct item item,
                      enum pc_actor actor, size_t actor_index);
struct item pc_queue_dequeue(struct pc_queue *queue, size_t consumer_index);
size_t pc_queue_count(struct pc_queue *queue);

_Noreturn void pc_sync_fatal(const char *operation, int error);
void pc_join_checked(pthread_t thread, const char *operation);
void pc_sleep_ms(unsigned int milliseconds);

#endif
