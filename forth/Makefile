STRICT = @../strict.flags
CFLAGS ?= $(STRICT) -Os -DNDEBUG -fomit-frame-pointer -fwrapv -fno-strict-aliasing
CXX ?= clang++
CXX := $(if $(filter default,$(origin CXX)),clang++,$(CXX))
CXXFLAGS ?= -std=c++20 -Wall -Wextra -Wpedantic -Werror \
	-Os -fwrapv

all: 4th 5th 5th-cpp zig-out/bin/6th zig-out/bin/jansforth-zig zig-out/bin/labeled-zig zig-out/bin/hybrid-zig jansforth recurse 4th-rs 5th-rs jansforth-rs

.PHONY: all 4th-rs 5th-rs jansforth-rs test-native

4th-rs: Cargo.toml 4th.rs
	rustup run nightly cargo build --bin 4th

5th-rs: Cargo.toml 5th.rs
	rustup run nightly cargo build --features fifth --bin 5th

jansforth-rs: Cargo.toml jansforth.rs
	cargo build --features jansforth --bin jansforth

% : %.c
	$(CC) $(CFLAGS) -mstackrealign -o $@ $^

4th-32: 4th.c
	$(CC) $(CFLAGS) -m32 -mstackrealign -o $@ $^

5th-cpp: 5th.cpp
	$(CXX) $(CXXFLAGS) -o $@ $^

5th-cpp.wasm: 5th.cpp
	$(WASI_SDK_PATH)/bin/clang++ --sysroot=$(WASI_SDK_PATH)/share/wasi-sysroot \
		-std=c++20 -Os -fwrapv -DNO_LIBC_SYSCALL_NUMS -mtail-call -o $@ $^

zig-out/bin/6th zig-out/bin/jansforth-zig zig-out/bin/labeled-zig zig-out/bin/hybrid-zig : 6th.zig jansforth.zig labeled.zig hybrid.zig build.zig
	zig build

web : web/4th.wasm

# panic=abort instead of the test profile's unwinding: `--features web` routes
# BYE through a host throw, so wasm never has to unwind itself. Separate target
# dir so the two wasip1 profiles do not keep invalidating each other.
WEB_RUSTFLAGS = -Ctarget-feature=+tail-call -Cpanic=abort \
	-Clink-arg=--import-undefined \
	-Clink-arg=--export=eval \
	-Clink-arg=--export=input \
	-Clink-arg=--export=input_capacity \
	-Clink-arg=--export=__stack_pointer

web/4th.wasm : 4th.rs
	RUSTFLAGS='$(WEB_RUSTFLAGS)' CARGO_TARGET_DIR=target/web \
		rustup run nightly cargo build --release --target wasm32-wasip1 --features web
	cp target/web/wasm32-wasip1/release/4th.wasm $@

# The demo's JS, WASI layer and re-entrant eval loop are all testable in node;
# only the terminal rendering would need a browser, and that is wterm's problem.
test-web : web/4th.wasm
	npx vitest run web/

# The WASI build keeps the native panic/catch_unwind halt, which the prebuilt
# panic=abort std cannot do, so std is rebuilt from source.
test-wasm : 4th.rs
	rustup run nightly cargo test --release --target wasm32-wasip1 -Zbuild-std=std,panic_unwind

# Feeds a preamble to the native binaries built above and diffs their stdout (tests/native.rs).
test-native : 4th 5th 5th-cpp 5th-rs
	rustup run nightly cargo test --test native

jansforth recurse recurse-chicken : % : %.c
	$(CC) $(if $(filter Darwin,$(shell uname -s)),,-m32) $(STRICT) -o $@ $^

# `make jansforth-NAME` applies jansforth-patches/NAME.diff to jansforth.c and builds the result like jansforth.
jansforth-%.c : jansforth-patches/%.diff jansforth.c
	patch -o $@ jansforth.c $<

jansforth-% : jansforth-%.c
	$(CC) $(if $(filter Darwin,$(shell uname -s)),,-m32) $(STRICT) -o $@ $^

# `make 5th-NAME` applies 5th-opt/NAME.diff to 5th.c and builds the result with the generic rule above.
5th-%.c : 5th-opt/%.diff 5th.c
	patch -o $@ 5th.c $<

# `make 5th-order-p1-p2-p3-p4` reorders 5th.c's parameters (see 5th-opt/reorder.awk) and builds the result.
5th-order-%.c : 5th.c 5th-opt/reorder.awk
	awk -v order=$* -f 5th-opt/reorder.awk 5th.c > $@

5th-chicken% : CFLAGS += -fno-optimize-sibling-calls
5th-preserve-none : CFLAGS += -DPRESERVE_NONE

clean :
	$(RM) 4th 4th-32 5th 5th-cpp 5th-cpp.wasm jansforth recurse recurse-chicken web/4th.wasm
	$(RM) $(patsubst 5th-opt/%.diff,5th-%,$(wildcard 5th-opt/*.diff)) 5th-order-*
	$(RM) $(patsubst jansforth-patches/%.diff,jansforth-%,$(wildcard jansforth-patches/*.diff)) jansforth-*.c
