CC ?= cc
CPPFLAGS += -Iinclude
CFLAGS ?= -std=c11 -Wall -Wextra -Wpedantic -O2
CFLAGS += -pthread -MMD -MP
LDLIBS += -pthread
SOURCES := $(wildcard src/*.c)
OBJECTS := $(patsubst src/%.c,build/%.o,$(SOURCES))
TARGET := bin/producer-consumer
THREAD_TARGET := bin/thread-demo
THREAD_OBJECT := build/thread_lifecycle.o
BUFFER_TARGET := bin/buffer-test
BUFFER_OBJECTS := build/buffer.o build/test_buffer.o
PC_TARGET := bin/pc-test
PC_CORE_OBJECTS := build/buffer.o build/pc_queue.o build/pc.o
PC_OBJECTS := $(PC_CORE_OBJECTS) build/test_pc.o
ERROR_TARGET := bin/pc-error-test
ERROR_OBJECTS := $(PC_CORE_OBJECTS) build/test_pc_faults.o
ERROR_WRAPS := sem_init sem_wait sem_trywait sem_post sem_destroy pthread_create pthread_join malloc calloc free buffer_push buffer_pop
CLI_PARSE_TARGET := bin/cli-parse-test
CLI_PARSE_OBJECTS := $(PC_CORE_OBJECTS) build/cli.o build/test_cli.o
LOG_TARGET := bin/log-test
LOG_OBJECTS := build/runtime_log.o build/test_runtime_log.o
MAIN_HOOK_TARGET := bin/main-hook-test
MAIN_HOOK_OBJECTS := $(OBJECTS) build/test_main_hooks.o
MAIN_HOOK_WRAPS := pc_run pc_result_destroy pthread_create sem_init sem_destroy
comma := ,
PRINTER_RUNS ?= 10
DIST_NAME := os-producer-consumer

.DEFAULT_GOAL := all
.PHONY: all clean test help thread-demo buffer-test test-buffer pc-test pc-error-test test-pc test-errors cli-tests test-cli test-printer test-printer-stress test-stress dist

all: $(TARGET)

$(TARGET): $(OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

build/%.o: src/%.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

$(THREAD_OBJECT): examples/thread_lifecycle.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

thread-demo: $(THREAD_TARGET)

$(THREAD_TARGET): $(THREAD_OBJECT)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

build/test_buffer.o: tests/test_buffer.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -DBUFFER_TEST_WRAP_ALLOC -c $< -o $@

buffer-test: $(BUFFER_TARGET)

$(BUFFER_TARGET): $(BUFFER_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ -Wl,--wrap=malloc,--wrap=free $(LDLIBS) -o $@

test-buffer: buffer-test
	@printf '%s\n' 'Pham vi: bo dem FIFO TUAN TU; chua kiem thu Producer-Consumer/semaphore/CLI.'
	./$(BUFFER_TARGET)

build/test_pc.o: tests/test_pc.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

build/test_pc_faults.o: tests/test_pc_faults.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

pc-test: $(PC_TARGET)

$(PC_TARGET): $(PC_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

pc-error-test: $(ERROR_TARGET)

$(ERROR_TARGET): $(ERROR_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(addprefix -Wl$(comma)--wrap=,$(ERROR_WRAPS)) $(LDLIBS) -o $@

test-pc: pc-test
	timeout 60s ./$(PC_TARGET) all

test-errors: pc-error-test
	python3 scripts/check_pc_errors.py

build/test_cli.o: tests/test_cli.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

build/test_runtime_log.o: tests/test_runtime_log.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

build/test_main_hooks.o: tests/test_main_hooks.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

cli-tests: $(CLI_PARSE_TARGET) $(LOG_TARGET) $(MAIN_HOOK_TARGET) $(TARGET)

$(CLI_PARSE_TARGET): $(CLI_PARSE_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

$(LOG_TARGET): $(LOG_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

$(MAIN_HOOK_TARGET): $(MAIN_HOOK_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(addprefix -Wl$(comma)--wrap=,$(MAIN_HOOK_WRAPS)) $(LDLIBS) -o $@

test-cli: cli-tests
	python3 scripts/check_cli_log.py

test-printer: $(TARGET) $(MAIN_HOOK_TARGET)
	python3 scripts/check_printer_demo.py

test-printer-stress: $(TARGET)
	python3 scripts/check_printer_demo.py --scenario empty --scenario full --scenario free --repeat $(PRINTER_RUNS)

test: test-buffer test-pc test-errors test-cli test-printer

test-stress: $(TARGET)
	python3 scripts/check_stress.py

-include $(sort $(OBJECTS:.o=.d) $(BUFFER_OBJECTS:.o=.d) $(THREAD_OBJECT:.o=.d) $(PC_OBJECTS:.o=.d) $(ERROR_OBJECTS:.o=.d) $(CLI_PARSE_OBJECTS:.o=.d) $(LOG_OBJECTS:.o=.d) $(MAIN_HOOK_OBJECTS:.o=.d))

# Package the committed tree (HEAD) only; untracked local files such as
# AGENTS.md are never included. Commit before packaging.
dist:
	@mkdir -p dist
	git archive --format=tar.gz --prefix=$(DIST_NAME)/ -o dist/$(DIST_NAME).tar.gz HEAD
	@git rev-parse HEAD
	@sha256sum dist/$(DIST_NAME).tar.gz

clean:
	rm -rf -- build bin

help:
	@printf '%s\n' 'make: build bin/producer-consumer (P,C=1..64; mac dinh N=8 P=C=1 K=20), --help/--quiet.' 'make thread-demo: build bin/thread-demo.' 'make test-buffer: 12 ca bo dem tuan tu.' 'make test-pc: 16 preset loi 1P/1C va nhieu luong, timeout 60s.' 'make test-errors: 32 ca loi API/semaphore/tao luong, timeout tung ca.' 'make test-cli: CLI/log production, quiet, parser bounds va main error hooks.' 'make test-printer: demo one/empty/full/free, tham so sai va loi tao luong.' 'make test-printer-stress: chay lap empty/full/free PRINTER_RUNS lan (mac dinh 10, ~75 s).' 'make test: tat ca nhom tren.' 'make test-stress: chay lap cau hinh nhieu luong (T07...), in bang ket qua.' 'python3 scripts/validate_week3.py: ghi minh chung results/week3 (gom ASan/UBSan/TSan).' 'make dist: dong goi ban da commit (HEAD) vao dist/os-producer-consumer.tar.gz.' 'make clean: don build/ va bin/.'
