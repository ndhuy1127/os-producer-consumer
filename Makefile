CC ?= cc
CPPFLAGS += -Iinclude
CFLAGS ?= -std=c11 -Wall -Wextra -Wpedantic -O2
CFLAGS += -pthread -MMD -MP
LDLIBS += -pthread
# The N - 1 ring (1 producer / 1 consumer, no semaphore) has its own demo and
# test; it is not linked into bin/producer-consumer.
SPSC_SOURCES := src/spsc_ring.c src/spsc_run.c
SOURCES := $(filter-out $(SPSC_SOURCES),$(wildcard src/*.c))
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
CLI_PARSE_OBJECTS := $(PC_CORE_OBJECTS) build/printer_pool.o build/cli.o build/test_cli.o
LOG_TARGET := bin/log-test
LOG_OBJECTS := build/runtime_log.o build/test_runtime_log.o
MAIN_HOOK_TARGET := bin/main-hook-test
MAIN_HOOK_OBJECTS := $(OBJECTS) build/test_main_hooks.o
MAIN_HOOK_WRAPS := pc_run pc_result_destroy pthread_create sem_init sem_destroy
SPSC_OBJECTS := build/spsc_ring.o build/spsc_run.o
SPSC_DEMO_TARGET := bin/spsc-demo
SPSC_DEMO_OBJECTS := $(SPSC_OBJECTS) build/spsc_demo.o
SPSC_TEST_TARGET := bin/spsc-test
SPSC_TEST_OBJECTS := $(SPSC_OBJECTS) build/test_spsc.o
SPSC_FAULT_TARGET := bin/spsc-fault-test
SPSC_FAULT_OBJECTS := build/spsc_ring_fault.o build/spsc_run.o build/test_spsc.o
comma := ,
PRINTER_RUNS ?= 10
DIST_NAME := os-producer-consumer

.DEFAULT_GOAL := all
.PHONY: all clean test help thread-demo buffer-test test-buffer pc-test pc-error-test test-pc test-errors cli-tests test-cli test-printer test-printer-stress test-pool test-pool-stress demo-ui test-ui test-stress dist spsc-demo spsc-test test-spsc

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

test-pool: $(TARGET) $(MAIN_HOOK_TARGET)
	python3 scripts/check_printer_pool.py

test-pool-stress: $(TARGET)
	python3 scripts/check_printer_pool.py --app ./$(TARGET) --repeat $(PRINTER_RUNS)

# Browser page for the printer queue. It runs $(TARGET) and replays its log.
demo-ui: $(TARGET)
	python3 scripts/demo_server.py

test-ui: $(TARGET)
	python3 scripts/check_demo_server.py

build/spsc_demo.o: examples/spsc_demo.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

build/test_spsc.o: tests/test_spsc.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

# Deliberately broken control: tries to use all N cells without a count.
build/spsc_ring_fault.o: src/spsc_ring.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -DSPSC_FAULT_ALL_SLOTS -c $< -o $@

spsc-demo: $(SPSC_DEMO_TARGET)

$(SPSC_DEMO_TARGET): $(SPSC_DEMO_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

spsc-test: $(SPSC_TEST_TARGET) $(SPSC_FAULT_TARGET)

$(SPSC_TEST_TARGET): $(SPSC_TEST_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

$(SPSC_FAULT_TARGET): $(SPSC_FAULT_OBJECTS)
	@mkdir -p $(@D)
	$(CC) $(LDFLAGS) $^ $(LDLIBS) -o $@

test-spsc: spsc-test spsc-demo
	timeout 120s ./$(SPSC_TEST_TARGET) all
	@if timeout 30s ./$(SPSC_FAULT_TARGET) sequential > build/spsc-fault.out 2>&1; then \
		printf '%s\n' 'FAIL doi chung: ban dung du N o khong co count KHONG bi phat hien'; exit 1; \
	else \
		printf '%s\n' "PASS doi chung: ban dung du N o khong co count bi phat hien ($$(grep -c '^FAIL ' build/spsc-fault.out) kiem tra sai)"; \
	fi
	timeout 60s ./$(SPSC_DEMO_TARGET) --slots 4 --items 100000

test: test-buffer test-pc test-errors test-cli test-printer test-pool test-ui test-spsc

test-stress: $(TARGET)
	python3 scripts/check_stress.py

-include $(sort $(OBJECTS:.o=.d) $(BUFFER_OBJECTS:.o=.d) $(THREAD_OBJECT:.o=.d) $(PC_OBJECTS:.o=.d) $(ERROR_OBJECTS:.o=.d) $(CLI_PARSE_OBJECTS:.o=.d) $(LOG_OBJECTS:.o=.d) $(MAIN_HOOK_OBJECTS:.o=.d) $(SPSC_DEMO_OBJECTS:.o=.d) $(SPSC_TEST_OBJECTS:.o=.d) $(SPSC_FAULT_OBJECTS:.o=.d))

# Package the committed tree (HEAD) only; untracked local files are never
# included. Commit before packaging.
dist:
	@mkdir -p dist
	git archive --format=tar.gz --prefix=$(DIST_NAME)/ -o dist/$(DIST_NAME).tar.gz HEAD
	@git rev-parse HEAD
	@sha256sum dist/$(DIST_NAME).tar.gz

clean:
	rm -rf -- build bin

help:
	@printf '%s\n' 'make: build bin/producer-consumer (P,C=1..64; mac dinh N=8 P=C=1 K=20), --help/--quiet.' 'make thread-demo: build bin/thread-demo.' 'make test-buffer: 12 ca bo dem tuan tu.' 'make test-pc: 16 preset loi 1P/1C va nhieu luong, timeout 60s.' 'make test-errors: 32 ca loi API/semaphore/tao luong, timeout tung ca.' 'make test-cli: CLI/log production, quiet, parser bounds va main error hooks.' 'make test-printer: demo one/empty/full/free, tham so sai va loi tao luong.' 'make test-printer-stress: chay lap empty/full/free PRINTER_RUNS lan (mac dinh 10, ~75 s).' 'make test-pool: nhieu may in (--printer-demo custom): 7 cau hinh, trace hong, tham so sai, loi tao luong.' 'make test-pool-stress: chay lap 7 cau hinh nhieu may in PRINTER_RUNS lan.' 'make demo-ui: mo trang chon thong so tai http://127.0.0.1:8000 (Ctrl+C de dung).' 'make test-ui: may chu cua trang tra dung log cua chuong trinh C, tu choi tham so sai.' 'make spsc-demo: build bin/spsc-demo (1P/1C, bo dem N-1, khong semaphore).' 'make test-spsc: 8 ca tuan tu + 8 ca hai luong cua bo dem N-1, doi chung dung du N o, chay demo.' 'make test: tat ca nhom tren.' 'make test-stress: chay lap cau hinh nhieu luong (T07...), in bang ket qua.' 'python3 scripts/validate_week3.py: ghi minh chung results/week3 (gom ASan/UBSan/TSan).' 'make dist: dong goi ban da commit (HEAD) vao dist/os-producer-consumer.tar.gz.' 'make clean: don build/ va bin/.'
