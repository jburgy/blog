# matcher.mjs fetches ../regexp.f and ../../jonesforth/jonesforth.f, so keep the repo layout
REGEXP = $(addprefix regexp/,web/index.html web/demo.mjs web/matcher.mjs web/forth.mjs regexp.f)
FOURT2PY = $(addprefix fourt2py/,web/index.html web/demo.mjs web/spectrum.mjs web/chart.mjs web/oscilloscope.mjs web/fourt.pow2.mjs)
NBODY = $(addprefix nbody/,index.html nbody.css nbody.mjs nbody_worker.mjs nbody_worker.py)
ISING = $(addprefix ising/,index.html demo.mjs lattice.mjs)
RESISTOR_NETWORK = $(addprefix resistor-network/,index.html demo.mjs lattice.mjs)
SLIP = $(addprefix slip/,index.html demo.css demo.mjs worker.mjs)

.DEFAULT_GOAL := all
# A failed `patch -o` leaves a partial output file that make would call up to date.
.DELETE_ON_ERROR:
all :

# Each rule below adds its output to `all` and to CLEAN, which `clean` removes.
CLEAN =

%.wasm : ../forth/wasm/%.wast jonesforth/jonesforth.f wasi-command.mjs
	npx -y --package wabt wat2wasm --enable-tail-call --debug-names -o $@ $<
all : jonesforth.wasm localize.wasm tabulate.wasm
CLEAN += jonesforth.wasm localize.wasm tabulate.wasm

# uvx/python-zig, not a bare `zig build`: deploy.yml has no system zig. See
# build.zig's buildWasi. Named <name>-wasi.wasm, not <name>.wasm, to match
# 4th-wasi.wasm/5th-wasi.wasm below.
../forth/zig-out/web/wasi/6th.wasm : ../forth/6th.zig ../forth/build.zig Makefile
	cd ../forth && uvx --from ziglang==0.17.0 python-zig build install-6th -Dtarget=wasm32-wasi -Dcpu=baseline+tail_call -Doptimize=ReleaseSmall

6th-wasi.wasm : ../forth/zig-out/web/wasi/6th.wasm wasi-command.mjs wasi-repl.mjs wasi-repl-mocha.mjs forth/4th.32.fs
	cp ../forth/zig-out/web/wasi/6th.wasm $@
all : 6th-wasi.wasm
CLEAN += 6th-wasi.wasm

# wasi-sdk clang (deploy.yml: bytecodealliance/setup-wasi-sdk-action).
4th-wasi.wasm : ../forth/4th.c wasi-command.mjs wasi-repl.mjs wasi-repl-mocha.mjs forth/4th.32.fs
	$${WASI_SDK_PATH}/bin/clang --sysroot=$${WASI_SDK_PATH}/share/wasi-sysroot @../strict.flags -fwrapv -fno-strict-aliasing -Oz -s -o $@ $<
all : 4th-wasi.wasm
CLEAN += 4th-wasi.wasm

5th-wasi.wasm : ../forth/5th.c wasi-command.mjs wasi-repl.mjs wasi-repl-mocha.mjs forth/4th.32.fs
	$${WASI_SDK_PATH}/bin/clang --sysroot=$${WASI_SDK_PATH}/share/wasi-sysroot @../strict.flags -fwrapv -fno-strict-aliasing -DNO_LIBC_SYSCALL_NUMS -mtail-call -Oz -s -o $@ $<
all : 5th-wasi.wasm
CLEAN += 5th-wasi.wasm

4th-rs-wasi.wasm : ../forth/4th.rs ../forth/Cargo.toml wasi-command.mjs wasi-repl.mjs wasi-repl-mocha.mjs forth/4th.32.fs
	cd ../forth && CARGO_TARGET_DIR=target/wasi-repl rustup run nightly cargo build --release --target wasm32-wasip1 --bin 4th -Zbuild-std=std,panic_unwind
	cp ../forth/target/wasi-repl/wasm32-wasip1/release/4th.wasm $@
all : 4th-rs-wasi.wasm
CLEAN += 4th-rs-wasi.wasm

# AssemblyScript (asc), not wasi-sdk/zig: wasi.ts/wasiHost.ts implement
# wasi_snapshot_preview1 fd_read/fd_write themselves, driven by the same
# wasi-command.mjs/wasi-repl.mjs harness as the C/Zig builds above.
lisp-wasi.wasm : ../lisp/assembly/wasi.ts ../lisp/assembly/core.ts ../lisp/assembly/wasiHost.ts wasi-command.mjs wasi-repl.mjs wasi-repl-mocha.mjs
	npm run asbuild:lisp-wasi
all : lisp-wasi.wasm
CLEAN += lisp-wasi.wasm

# lisp/assembly/core.wast is core.ts by hand in WAT; it speaks WASI itself, so
# the same harness drives it with the same lisp/eliza.lisp preamble.
lisp-wast.wasm : ../lisp/assembly/core.wast wasi-command.mjs wasi-repl.mjs wasi-repl-mocha.mjs
	npx -y --package wabt wat2wasm --enable-tail-call -o $@ $<
all : lisp-wast.wasm
CLEAN += lisp-wast.wasm

TinyBasic-wasi.wasm : ../TinyBasic/assembly/wasi.ts ../TinyBasic/assembly/core.ts ../TinyBasic/assembly/wasiHost.ts wasi-command.mjs wasi-repl.mjs wasi-repl-mocha.mjs
	npm run asbuild:TinyBasic-wasi
all : TinyBasic-wasi.wasm
CLEAN += TinyBasic-wasi.wasm

# What asc leaves next to the .wasm files above.
CLEAN += *.d.ts *.wasm* lisp-wasi.js TinyBasic-wasi.js

# Published standalone (not just a side effect of 4th.wasm/5th.wasm/6th.wasm
# above): the how-many-roads post's tab strip hardcodes /blog/wasi-repl.mjs
# directly (jburgy/jburgy.github.io) -- new REPL(module, preamble, container)
# takes the things that differ per interpreter as plain arguments, so there's
# no per-post copy to keep in sync.
wasi-repl.mjs : ../forth/wasm/wasi-repl.mjs
	cp $< $@
all : wasi-repl.mjs
CLEAN += wasi-repl.mjs

# wasi-repl.mjs's sibling import (runWasiCommand), published next to it.
wasi-command.mjs : ../forth/wasm/wasi-command.mjs
	cp $< $@
all : wasi-command.mjs
CLEAN += wasi-command.mjs

# html/4th.html/5th.html/6th.html each load this directly from /assets/ (not
# just a side effect of 4th.wasm/5th.wasm/6th.wasm): the in-browser mocha
# spec that gives a human visiting the page its own pass/fail report, same
# one CI drives headless (see forth/browser/wasi-demo.mjs).
wasi-repl-mocha.mjs : ../forth/wasm/wasi-repl-mocha.mjs
	cp $< $@
all : wasi-repl-mocha.mjs
CLEAN += wasi-repl-mocha.mjs

regexp : $(REGEXP) regexp/web/forth.wasm jonesforth/jonesforth.f
all : regexp
CLEAN += regexp

$(REGEXP) : regexp/% : ../regexp/%
	@mkdir -p $(@D)
	cp $< $@

regexp/web/forth.wasm : ../forth/wasm/tabulate.wast
	@mkdir -p $(@D)
	npx -y --package wabt wat2wasm --enable-multi-memory -o $@ $<

# The stepper panel (a demo on /blog/) records every NEXT of a tabulate.wast patched to call trace.step.
STEPPER = $(addprefix regexp/tracing/stepper/,demo.css demo.mjs stepper.mjs)

stepper : $(STEPPER) regexp/tracing/stepper/traced.wasm regexp/web/forth.mjs jonesforth/jonesforth.f
all : stepper
CLEAN += regexp/tracing

$(STEPPER) : regexp/tracing/stepper/% : ../regexp/tracing/stepper/%
	@mkdir -p $(@D)
	cp $< $@

regexp/tracing/stepper/traced.wast : ../forth/wasm/tabulate.wast ../regexp/tracing/trace-step.diff
	@mkdir -p $(@D)
	patch -o $@ $< ../regexp/tracing/trace-step.diff

regexp/tracing/stepper/traced.wasm : regexp/tracing/stepper/traced.wast
	npx -y --package wabt wat2wasm --enable-multi-memory -o $@ $<

fourt2py : $(FOURT2PY)
all : fourt2py
CLEAN += fourt2py

$(FOURT2PY) : fourt2py/% : ../fourt2py/%
	@mkdir -p $(@D)
	cp $< $@

nbody : $(NBODY)
all : nbody
CLEAN += nbody

nbody/index.html : ../fun/nbody.html
	@mkdir -p $(@D)
	cp $< $@

nbody/nbody.css : ../fun/nbody.css
	@mkdir -p $(@D)
	cp $< $@

nbody/nbody.mjs : ../fun/nbody.mjs
	@mkdir -p $(@D)
	cp $< $@

nbody/nbody_worker.mjs : ../fun/nbody_worker.mjs
	@mkdir -p $(@D)
	cp $< $@

nbody/nbody_worker.py : ../fun/nbody_worker.py
	@mkdir -p $(@D)
	cp $< $@

ising : $(ISING)
all : ising
CLEAN += ising

$(ISING) : ising/% : ../ising/%
	@mkdir -p $(@D)
	cp $< $@

resistor-network : $(RESISTOR_NETWORK)
all : resistor-network
CLEAN += resistor-network

$(RESISTOR_NETWORK) : resistor-network/% : ../resistor-network/%
	@mkdir -p $(@D)
	cp $< $@

slip : $(SLIP) slip/slip.wasm
all : slip
CLEAN += slip

$(SLIP) : slip/% : ../slip/web/%
	@mkdir -p $(@D)
	cp $< $@

# wasm32-unknown-unknown, not wasip1: slip/src/web.rs needs no imports at all.
slip/slip.wasm : ../slip/Cargo.toml $(wildcard ../slip/src/*.rs)
	@mkdir -p $(@D)
	cd ../slip && cargo build --release --lib --target wasm32-unknown-unknown
	cp ../slip/target/wasm32-unknown-unknown/release/slip.wasm $@

# The deployed jonesforth.f: the preamble for jonesforth.wasm, which (unlike
# the demos fed forth/4th.32.fs below) defines no (ARGC) primitive, and
# how-many-roads' own preamble (jburgy/jburgy.github.io) hardcodes this same
# path; matcher.mjs resolves the identical relative path from the source tree.
jonesforth/jonesforth.f : ../jonesforth/jonesforth.f
	@mkdir -p $(@D)
	cp $< $@
CLEAN += jonesforth

# The deployed 4th.32.fs: the preamble for 4th/5th/6th/4th-rs-wasi.wasm (see
# assets/index.html's data-preamble), same "copy into a same-named
# subdirectory next to wasi-repl.mjs" convention as lisp/eliza.lisp.
forth/4th.32.fs : ../forth/4th.32.fs
	@mkdir -p $(@D)
	cp $< $@
CLEAN += forth

# The deployed eliza.lisp: lisp-wasi.wasm's own preamble (see
# assets/index.html's data-preamble), same "copy into a same-named
# subdirectory next to wasi-repl.mjs" convention as jonesforth/jonesforth.f.
lisp/eliza.lisp : ../lisp/eliza.lisp
	@mkdir -p $(@D)
	cp $< $@
all : lisp/eliza.lisp
CLEAN += lisp

# lisp.f is SectorLISP in FORTH, so its preamble has to be the whole stack on
# one stdin: jonesforth.f, then lisp.f, then LISP (which reads s-expressions
# from the same input), then eliza.lisp. Run it on tabulate.wasm, the fastest
# of the jonesforth ports (see lisp/tests/lisp-forth.test.mjs). The echoes
# keep a file without a trailing newline from gluing onto the next one.
lisp/eliza.f : jonesforth/jonesforth.f ../lisp/lisp.f ../lisp/eliza.lisp
	@mkdir -p $(@D)
	{ cat jonesforth/jonesforth.f; echo; cat ../lisp/lisp.f; echo LISP; cat ../lisp/eliza.lisp; } > $@
all : lisp/eliza.f

# The deployed tictactoe.bas: TinyBasic-wasi.wasm's own preamble (see
# assets/index.html's data-preamble), same convention as lisp/eliza.lisp.
TinyBasic/tictactoe.bas : ../TinyBasic/tictactoe.bas
	@mkdir -p $(@D)
	cp $< $@
all : TinyBasic/tictactoe.bas
CLEAN += TinyBasic

# Local stand-in for GitHub Pages' cross-origin-isolated setup (see serve-e2e.mjs).
serve-e2e : all
	node serve-e2e.mjs --skip-jekyll-build

.PHONY : all clean regexp stepper fourt2py ising resistor-network slip serve-e2e

clean :
	rm -rf $(CLEAN)
