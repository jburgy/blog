/* A port of http://git.annexia.org/?p=jonesforth.git;a=blob;f=jonesforth.S to gcc */

#include <assert.h>
#include <fcntl.h>  /* O_RDONLY, O_WRONLY, O_RDWR, O_CREAT, O_EXCL, O_TRUNC, O_APPEND, O_NONBLOCK */
#include <stddef.h>  /* size_t, offsetof */
#include <stdint.h>  /* intptr_t, uintptr_t */
#include <stdio.h>  /* EOF, getchar_unlocked, putchar_unlocked */
#include <stdlib.h>  /* exit, strtol */
#include <string.h>  /* memcmp, memmove, memcpy */
#include <sys/syscall.h>  /* SYS_exit, SYS_open, SYS_close, SYS_read, SYS_write, SYS_creat, SYS_brk */
#include <unistd.h>  /* read, write, intptr_t */

/* These extensions and legacy calls define the computed-goto interpreter. */
#if defined(__clang__)
#pragma clang diagnostic ignored "-Wgnu-label-as-value"
#pragma clang diagnostic ignored "-Wgnu-flexible-array-initializer"
/* Each word's metadata is intentionally declared at its dispatch label. */
#pragma clang diagnostic ignored "-Wdeclaration-after-statement"
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
/* Forth cells intentionally carry both integer and pointer values. */
#pragma clang diagnostic ignored "-Wbad-function-cast"
#pragma clang diagnostic ignored "-Wimplicit-void-ptr-cast"
/* The aligned dictionary stores threaded code and data in a shared byte area. */
#pragma clang diagnostic ignored "-Wcast-align"
#endif

#define NEXT do { cfa = *ip++; goto **cfa; } while (0)
#define DEFCODE_(_link, _flags, _name, _label) \
    static struct word_t name_##_label __attribute__((used)) = {.link = _link, .flags = (unsigned char)(_flags | ((sizeof _name) - 1)), .name = _name, .code = {&&code_##_label}}; \
code_##_label

#define DEFCODE(_link, ...) DEFCODE_(&name_##_link, __VA_ARGS__)
#define DEFCONST(_link, _flags, _name, _label, _value) \
    DEFCODE(_link, _flags, _name, _label): \
    push((intptr_t)_value); \
    NEXT

#define DEFWORD(_link, _flags, _name, _label, ...) \
    static struct word_t name_##_label __attribute__((used)) = {.link = &name_##_link, .flags = (unsigned char)(_flags | ((sizeof _name) - 1)), .name = _name, .code = {&&DOCOL, __VA_ARGS__}}

#define CODE(word) name_##word.code

/* https://gcc.gnu.org/onlinedocs/cpp/Stringizing.html */
#define XSTR(x) STR(x)
#define STR(x) #x

#define STACK_SIZE (0x4000 / __SIZEOF_POINTER__) /* Number of elements in each stack */

#ifdef __wasi__
/* wasi-libc has sbrk() (relative growth) but not Linux's brk() (absolute
 * address), which 4th.fs's BRK/MORECORE words need (see GET-BRK + cells).
 * Emulate it the classic way: ask sbrk() for the delta from the current
 * break to the requested absolute address. wasi-libc's sbrk() additionally
 * only accepts exact multiples of the wasm page size (65536 bytes) -- any
 * other delta hits an internal abort() instead of failing gracefully -- so
 * round the request up to a full page, same as 4th.fs's own MORECORE
 * comment already assumes real Linux brk(2) does ("Linux can't extend the
 * data segment by less than a single page"). Shrinking (addr below the
 * current break) isn't supported: wasm linear memory can only grow, never
 * shrink, so this fails explicitly rather than rounding a negative delta
 * into a silent, misleading no-op success. 4th.fs's only caller, MORECORE,
 * never shrinks.
 */
#define WASM_PAGE_SIZE 0x10000
static int brk(void *addr)
{
    intptr_t delta = (intptr_t)addr - (intptr_t)sbrk(0);
    if (delta < 0)
        return -1;
    delta = (delta + WASM_PAGE_SIZE - 1) & ~(WASM_PAGE_SIZE - 1);
    return delta && sbrk(delta) == (void *)-1 ? -1 : 0;
}

enum SYS {SYS_read, SYS_write, SYS_open, SYS_close, SYS_brk=0x0c, SYS_exit=0x3c, SYS_creat=0x55};
#endif

#ifdef __APPLE__
#define SYS_creat 0x55
#define SYS_brk 0x0c
#define fflush_unlocked fflush
#endif

enum Flags {F_IMMED=0x80, F_HIDDEN=0x20, F_LENMASK=0x1f};

/* One threaded-code cell: a dispatch label, inline data, or an xt_t. */
typedef void *cell_t;
/* Execution token: pointer to a word's code[] array (what NEXT jumps through). */
typedef cell_t *xt_t;

struct word_t {
    struct word_t *link;
    unsigned char flags;
    char name[15]
#if __has_attribute(nonstring)
    __attribute__((nonstring))
#endif
    ;  /* big enough for builtins, forth words might overflow  */
    cell_t code[];
};

static char word_buffer[0x20];

static int key(void)
{
    int ch = getchar_unlocked();

    if (ch == EOF)
        exit(0);
    return ch;
}

static intptr_t word(void)
{
    int ch;
    char *s = word_buffer;

    do
    {
        ch = key();
        if (ch == '\\') /* comment ⇒ skip line */
            do
                ch = key();
            while (ch != '\n');
    } while (ch <= ' ');

    do
    {
        if (s < word_buffer + sizeof word_buffer) /* truncate overlong tokens */
            *s++ = (char)ch;
        ch = key();
    } while (ch > ' ');

    return s - word_buffer;
}

static struct word_t *find(struct word_t *word, char *name, size_t count)
{
    while (word && (((word->flags & (F_HIDDEN | F_LENMASK)) != count) || memcmp(word->name, name, count)))
        word = word->link;

    return word;
}

/* strtol needs a nul terminator, but Forth strings carry their length: parse a copy (ponytail: first 32 chars only) */
static intptr_t number(char *s, size_t count, intptr_t base, char **end)
{
    char copy[sizeof word_buffer + 1], *stop;
    intptr_t value;

    if (count > sizeof word_buffer)
        count = sizeof word_buffer;
    memcpy(copy, s, count);
    copy[count] = '\0';
    value = strtol(copy, &stop, (int)base);
    *end = s + (stop - copy);
    return value;
}

static void *code_field_address(struct word_t *word)
{
    size_t offset = offsetof(struct word_t, name) + (word->flags & F_LENMASK);

    offset += __SIZEOF_POINTER__ - 1;
    offset &= -((size_t)__SIZEOF_POINTER__);

    if (offset < offsetof(struct word_t, code))
        offset = offsetof(struct word_t, code);

    return ((char *)word) + offset;
}

static inline intptr_t forth_pop(intptr_t **sp, intptr_t *stack_end)
{
    (void)stack_end;
    assert(*sp < stack_end);
    return *(*sp)++;
}

static inline void forth_push(intptr_t **sp, intptr_t *stack, intptr_t value)
{
    (void)stack;
    assert(*sp > stack);
    *--(*sp) = value;
}

int main(int argc __attribute__((unused)), char *argv[])
{
    /* https://briancallahan.net/blog/20200808.html */
    intptr_t stack[STACK_SIZE];  /* Parameter stack */
    void *return_stack[STACK_SIZE]; /* Return stack */
    intptr_t *sp = &stack[STACK_SIZE];  /* Save the initial data stack pointer in FORTH variable S0 (%esp) */
    xt_t rsp = &return_stack[STACK_SIZE];  /* Initialize the return stack. (%ebp) */
    xt_t *ip, cfa;
    intptr_t state;
    char *here;
    struct word_t *latest;
    intptr_t *s0;
    intptr_t base;

#define pop() forth_pop(&sp, stack + STACK_SIZE)
#define push(value) forth_push(&sp, stack, value)

goto _start;

DOCOL:
    *--rsp = ip;
    ip = (xt_t *)cfa + 1;
    NEXT;

DODOES:  /* http://www.lisphacker.com/temp/fixes.f */
    *--rsp = ip;
    ip = (xt_t *)cfa[1];
    push((intptr_t)&cfa[2]);
    NEXT;

DEFCODE_(NULL, 0, "DROP", DROP):
    ++sp;
    NEXT;
DEFCODE(DROP, 0, "SWAP", SWAP):
{
    intptr_t first = sp[0];
    sp[0] = sp[1];
    sp[1] = first;
    NEXT;
}
DEFCONST(SWAP, 0, "DUP", DUP, sp[0]);
DEFCONST(DUP, 0, "OVER", OVER, sp[1]);
DEFCODE(OVER, 0, "ROT", ROT):
{
    intptr_t a = sp[0];
    sp[0] = sp[2];
    sp[2] = sp[1];
    sp[1] = a;
    NEXT;
}
DEFCODE(ROT, 0, "-ROT", NROT):
{
    intptr_t a = sp[0];
    sp[0] = sp[1];
    sp[1] = sp[2];
    sp[2] = a;
    NEXT;
}
DEFCODE(NROT, 0, "2DROP", TWODROP):
    sp += 2;
    NEXT;
DEFCODE(TWODROP, 0, "2DUP", TWODUP):
    sp -= 2;
    sp[0] = sp[2];
    sp[1] = sp[3];
    NEXT;
DEFCODE(TWODUP, 0, "2SWAP", TWOSWAP):
{
    intptr_t a = sp[0];
    intptr_t b = sp[1];
    sp[0] = sp[2];
    sp[1] = sp[3];
    sp[2] = a;
    sp[3] = b;
    NEXT;
}
DEFCODE(TWOSWAP, 0, "?DUP", QDUP):
    if (sp[0]) {
        sp[-1] = sp[0];
        --sp;
    }
    NEXT;
DEFCODE(QDUP, 0, "1+", INCR):
    ++sp[0];
    NEXT;
DEFCODE(INCR, 0, "1-", DECR):
    --sp[0];
    NEXT;
DEFCODE(DECR, 0, XSTR(__SIZEOF_POINTER__) "+", INCRP):
    sp[0] += __SIZEOF_POINTER__;
    NEXT;
DEFCODE(INCRP, 0, XSTR(__SIZEOF_POINTER__) "-", DECRP):
    sp[0] -= __SIZEOF_POINTER__;
    NEXT;
DEFCODE(DECRP, 0, "+", ADD):
    sp[1] += sp[0];
    ++sp;
    NEXT;
DEFCODE(ADD, 0, "-", SUB):
    sp[1] -= sp[0];
    ++sp;
    NEXT;
DEFCODE(SUB, 0, "*", MUL):
    sp[1] *= sp[0];
    ++sp;
    NEXT;
DEFCODE(MUL, 0, "/MOD", DIVMOD):
{
    intptr_t divisor = sp[0];
    intptr_t dividend = sp[1];
    if (!divisor) {
        (void)(write(STDERR_FILENO, "DIVISION BY ZERO\n", sizeof "DIVISION BY ZERO\n" - 1) + 1);
        NEXT;
    }
    /* -1 would trap on INTPTR_MIN; negate unsigned to wrap instead */
    sp[1] = divisor == -1 ? 0 : dividend % divisor;
    sp[0] = divisor == -1 ? (intptr_t)(0 - (uintptr_t)dividend) : dividend / divisor;
    NEXT;
}
DEFCODE(DIVMOD, 0, "=", EQU):
    sp[1] = sp[1] == sp[0] ? -1 : 0;
    ++sp;
    NEXT;
DEFCODE(EQU, 0, "<>", NEQU):
    sp[1] = sp[1] == sp[0] ? 0 : -1;
    ++sp;
    NEXT;
DEFCODE(NEQU, 0, "<", LT):
    sp[1] = sp[1] < sp[0] ? -1 : 0;
    ++sp;
    NEXT;
DEFCODE(LT, 0, ">", GT):
    sp[1] = sp[1] > sp[0] ? -1 : 0;
    ++sp;
    NEXT;
DEFCODE(GT, 0, "<=", LE):
    sp[1] = sp[1] <= sp[0] ? -1 : 0;
    ++sp;
    NEXT;
DEFCODE(LE, 0, ">=", GE):
    sp[1] = sp[1] >= sp[0] ? -1 : 0;
    ++sp;
    NEXT;
DEFCODE(GE, 0, "0=", ZEQU):
    sp[0] = sp[0] ? 0 : -1;
    NEXT;
DEFCODE(ZEQU, 0, "0<>", ZNEQU):
    sp[0] = sp[0] ? -1 : 0;
    NEXT;
DEFCODE(ZNEQU, 0, "0<", ZLT):
    sp[0] = sp[0] < 0 ? -1 : 0;
    NEXT;
DEFCODE(ZLT, 0, "0>", ZGT):
    sp[0] = sp[0] > 0 ? -1 : 0;
    NEXT;
DEFCODE(ZGT, 0, "0<=", ZLE):
    sp[0] = sp[0] <= 0 ? -1 : 0;
    NEXT;
DEFCODE(ZLE, 0, "0>=", ZGE):
    sp[0] = sp[0] >= 0 ? -1 : 0;
    NEXT;
DEFCODE(ZGE, 0, "AND", AND):
    sp[1] &= sp[0];
    ++sp;
    NEXT;
DEFCODE(AND, 0, "OR", OR):
    sp[1] |= sp[0];
    ++sp;
    NEXT;
DEFCODE(OR, 0, "XOR", XOR):
    sp[1] ^= sp[0];
    ++sp;
    NEXT;
DEFCODE(XOR, 0, "INVERT", INVERT):
    sp[0] = ~sp[0];
    NEXT;
DEFCODE(INVERT, 0, "EXIT", EXIT):
    ip = (xt_t *)*rsp++;
    NEXT;
DEFCONST(EXIT, 0, "LIT", LIT, *ip++);
DEFCODE(LIT, 0, "!", STORE):
{
    intptr_t *address = (intptr_t *)sp[0];
    *address = sp[1];
    sp += 2;
    NEXT;
}
DEFCODE(STORE, 0, "@", FETCH):
    sp[0] = *(intptr_t *)sp[0];
    NEXT;
DEFCODE(FETCH, 0, "+!", ADDSTORE):
{
    char **address = (char **)sp[0];
    *address += sp[1];
    sp += 2;
    NEXT;
}
DEFCODE(ADDSTORE, 0, "-!", SUBSTORE):
{
    char **address = (char **)sp[0];
    *address -= sp[1];
    sp += 2;
    NEXT;
}
DEFCODE(SUBSTORE, 0, "C!", STOREBYTE):
{
    char *address = (char *)sp[0];
    *address = (char)sp[1];
    sp += 2;
    NEXT;
}
DEFCODE(STOREBYTE, 0, "C@", FETCHBYTE):
    sp[0] = (unsigned char)*(char *)sp[0];
    NEXT;
DEFCODE(FETCHBYTE, 0, "C@C!", CCOPY):
{
    /* ( source dest -- source+1 dest+1 ), per jonesforth.S: dest is on top,
       source is one cell below; both addresses are left incremented. Reads
       sp[0]/sp[1] in place (neither is popped), so check both are still
       in bounds the same way forth_pop() would. */
    assert(sp + 1 < stack + STACK_SIZE);
    char *destination = (char *)sp[0];
    char *source = (char *)sp[1];
    *destination = *source;
    sp[0] = (intptr_t)(destination + 1);
    sp[1] = (intptr_t)(source + 1);
    NEXT;
}
DEFCODE(CCOPY, 0, "CMOVE", CMOVE):
    (void)memmove((void *)sp[1], (void *)sp[2], (size_t)sp[0]);
    sp += 3;
    NEXT;
DEFCONST(CMOVE, 0, "STATE", STATE, &state);
DEFCONST(STATE, 0, "HERE", HERE, &here);
DEFCONST(HERE, 0, "LATEST", LATEST, &latest);
DEFCONST(LATEST, 0, "S0", SZ, &s0);
DEFCONST(SZ, 0, "BASE", BASE, &base);
DEFCONST(BASE, 0, "(ARGC)", ARGC, &argv[-1]);
DEFCONST(ARGC, 0, "VERSION", VERSION, 47);
DEFCONST(VERSION, 0, "R0", RZ, return_stack + STACK_SIZE);
DEFCONST(RZ, 0, "DOCOL", __DOCOL, &&DOCOL);
DEFCONST(__DOCOL, 0, "DODOES", __DODOES, &&DODOES);
DEFCONST(__DODOES, 0, "F_IMMED", __F_IMMED, F_IMMED);
DEFCONST(__F_IMMED, 0, "F_HIDDEN", __F_HIDDEN, F_HIDDEN);
DEFCONST(__F_HIDDEN, 0, "F_LENMASK", __F_LENMASK, F_LENMASK);
DEFCONST(__F_LENMASK, 0, "SYS_EXIT", SYS_EXIT, SYS_exit);
DEFCONST(SYS_EXIT, 0, "SYS_OPEN", SYS_OPEN, SYS_open);
DEFCONST(SYS_OPEN, 0, "SYS_CLOSE", SYS_CLOSE, SYS_close);
DEFCONST(SYS_CLOSE, 0, "SYS_READ", SYS_READ, SYS_read);
DEFCONST(SYS_READ, 0, "SYS_WRITE", SYS_WRITE, SYS_write);
DEFCONST(SYS_WRITE, 0, "SYS_CREAT", SYS_CREAT, SYS_creat);
DEFCONST(SYS_CREAT, 0, "SYS_BRK", SYS_BRK, SYS_brk);
DEFCONST(SYS_BRK, 0, "O_RDONLY", __O_RDONLY, O_RDONLY);
DEFCONST(__O_RDONLY, 0, "O_WRONLY", __O_WRONLY, O_WRONLY);
DEFCONST(__O_WRONLY, 0, "O_RDWR", __O_RDWR, O_RDWR);
DEFCONST(__O_RDWR, 0, "O_CREAT", __O_CREAT, O_CREAT);
DEFCONST(__O_CREAT, 0, "O_EXCL", __O_EXCL, O_EXCL);
DEFCONST(__O_EXCL, 0, "O_TRUNC", __O_TRUNC, O_TRUNC);
DEFCONST(__O_TRUNC, 0, "O_APPEND", __O_APPEND, O_APPEND);
DEFCONST(__O_APPEND, 0, "O_NONBLOCK", __O_NONBLOCK, O_NONBLOCK);
DEFCODE(__O_NONBLOCK, 0, ">R", TOR):
    *--rsp = (void *)pop();
    NEXT;
DEFCONST(TOR, 0, "R>", FROMR, *rsp++);
DEFCONST(FROMR, 0, "RSP@", RSPFETCH, rsp);
DEFCODE(RSPFETCH, 0, "RSP!", RSPSTORE):
    rsp = (xt_t)pop();
    NEXT;
DEFCODE(RSPSTORE, 0, "RDROP", RDROP):
    ++rsp;
    NEXT;
DEFCONST(RDROP, 0, "DSP@", DSPFETCH, sp);
DEFCODE(DSPFETCH, 0, "DSP!", DSPSTORE):
    sp = (intptr_t *)sp[0];
    NEXT;
DEFCONST(DSPSTORE, 0, "KEY", KEY, key());
DEFCODE(KEY, 0, "EMIT", EMIT):
    putchar_unlocked((int)pop());
    fflush_unlocked(stdout);
    NEXT;
DEFCODE(EMIT, 0, "WORD", WORD):
    push((intptr_t)word_buffer);
    push(word());
    NEXT;
DEFCODE(WORD, 0, "NUMBER", NUMBER):
{
    intptr_t count = sp[0];
    char *string = (char *)sp[1];
    char *end;

    sp[1] = number(string, (size_t)count, base, &end);
    sp[0] = end - string - count;
    NEXT;
}
DEFCODE(NUMBER, 0, "FIND", FIND):
{
    intptr_t count = sp[0];
    char *string = (char *)sp[1];

    sp[1] = (intptr_t)find(latest, string, (size_t)count);
    ++sp;
    NEXT;
}
DEFCODE(FIND, 0, ">CFA", TCFA):
    sp[0] = (intptr_t)code_field_address((struct word_t *)sp[0]);
    NEXT;
DEFWORD(TCFA, 0, ">DFA", TDFA, CODE(TCFA), CODE(INCRP), CODE(EXIT), CODE(EXIT));
DEFCODE(TDFA, 0, "CREATE", CREATE):
{
    intptr_t count = sp[0];
    char *name = (char *)sp[1];
    struct word_t *created = (struct word_t *)((intptr_t)(here + __SIZEOF_POINTER__ - 1) & -__SIZEOF_POINTER__);

    created->link = latest;
    created->flags = (unsigned char)count;
    memcpy(created->name, name, (size_t)count);
    here = (char *)code_field_address(created);
    latest = created;
    sp += 2;
    NEXT;
}
DEFCODE(CREATE, 0, ",", COMMA):
    *(intptr_t *)here = sp[0];
    here += sizeof(intptr_t);
    ++sp;
    NEXT;
DEFCODE(COMMA, F_IMMED, "[", LBRAC):
    state = 0;
    NEXT;
DEFCODE(LBRAC, 0, "]", RBRAC):
    state = 1;
    NEXT;
DEFCODE(RBRAC, F_IMMED, "IMMEDIATE", IMMEDIATE):
    latest->flags ^= F_IMMED;
    NEXT;
DEFCODE(IMMEDIATE, 0, "HIDDEN", HIDDEN):
    ((struct word_t *)sp[0])->flags ^= F_HIDDEN;
    ++sp;
    NEXT;
DEFWORD(HIDDEN, 0, "HIDE", HIDE, CODE(WORD), CODE(FIND), CODE(HIDDEN), CODE(EXIT));
DEFWORD(HIDE, 0, ":", COLON, CODE(WORD), CODE(CREATE), CODE(LIT), &&DOCOL,
    CODE(COMMA), CODE(LATEST), CODE(FETCH), CODE(HIDDEN), CODE(RBRAC), CODE(EXIT));
DEFWORD(COLON, F_IMMED, ";", SEMICOLON, CODE(LIT), CODE(EXIT), CODE(COMMA),
    CODE(LATEST), CODE(FETCH), CODE(HIDDEN), CODE(LBRAC), CODE(EXIT));
DEFCONST(SEMICOLON, 0, "'", TICK, *ip++);
DEFCODE(TICK, 0, "BRANCH", BRANCH):
    ip += ((intptr_t)*ip) / __SIZEOF_POINTER__;
    NEXT;
DEFCODE(BRANCH, 0, "0BRANCH", ZBRANCH):
    if (!pop())
        goto code_BRANCH;
    ip++;
    NEXT;
DEFCODE(ZBRANCH, 0, "LITSTRING", LITSTRING):
{
    intptr_t count = (intptr_t)*ip++;
    sp -= 2;
    sp[0] = count;
    sp[1] = (intptr_t)ip;
    ip += (count + __SIZEOF_POINTER__) / __SIZEOF_POINTER__;
    NEXT;
}
DEFCODE(LITSTRING, 0, "TELL", TELL):
    (void)(write(STDOUT_FILENO, (void *)sp[1], (size_t)sp[0]) + 1);
    sp += 2;
    NEXT;
    static char errmsg[] = "PARSE ERROR: ";
DEFCODE(TELL, 0, "INTERPRET", INTERPRET):
{
    if (sp > s0) { /* ponytail: underflow noticed after the fact, overflow unchecked; per-word checks if needed */
        (void)(write(STDERR_FILENO, "STACK UNDERFLOW\n", sizeof "STACK UNDERFLOW\n" - 1) + 1);
        sp = s0;
    }
    intptr_t *destination = (intptr_t *)here;
    intptr_t count = word();
    struct word_t *created = find(latest, word_buffer, (size_t)count);
    char *end;

    if (created) {
        cfa = (xt_t)code_field_address(created);
        if ((created->flags & F_IMMED) || !state)
            goto **cfa;
        *destination++ = (intptr_t)cfa;
    } else {
        intptr_t value = number(word_buffer, (size_t)count, base, &end);
        if (end == word_buffer) {
            (void)(write(STDERR_FILENO, errmsg, sizeof errmsg - 1) + 1);
            (void)(write(STDERR_FILENO, word_buffer, (size_t)count) + 1);
            (void)(write(STDERR_FILENO, "\n", sizeof "\n" - 1) + 1);
        } else if (state) {
            *destination++ = (intptr_t)CODE(LIT);
            *destination++ = value;
        } else
            push(value);
    }
    here = (char *)destination;
    NEXT;
}
DEFWORD(INTERPRET, 0, "QUIT", QUIT, CODE(RZ), CODE(RSPSTORE), CODE(INTERPRET),
    CODE(BRANCH), (cell_t)(-2 * __SIZEOF_POINTER__), CODE(EXIT));
DEFCODE(QUIT, 0, "CHAR", CHAR):
    word();
    *--sp = (intptr_t)*word_buffer;
    NEXT;
DEFCODE(CHAR, 0, "EXECUTE", EXECUTE):
    cfa = (xt_t)*sp++;
    goto **cfa;
DEFCODE(EXECUTE, 0, "SYSCALL3", SYSCALL3):
    switch (sp[0]) {
    case SYS_open:  sp[3] = open((const char *)sp[1], (int)sp[2], (mode_t)sp[3]); break;
    case SYS_read:  sp[3] = read((int)sp[1], (void *)sp[2], (size_t)sp[3]); break;
    case SYS_write: sp[3] = write((int)sp[1], (const void *)sp[2], (size_t)sp[3]); break;
    default:        sp[3] = -1;
    }
    sp += 3;
    NEXT;
DEFCODE(SYSCALL3, 0, "SYSCALL2", SYSCALL2):
    switch (sp[0]) {
    case SYS_open:  sp[2] = open((const char *)sp[1], (int)sp[2]); break;
    case SYS_creat: sp[2] = creat((const char *)sp[1], (mode_t)sp[2]); break;
#ifndef __wasi__
    case SYS_access: sp[2] = access((const char *)sp[1], (int)sp[2]); break;
#endif
    default:        sp[2] = -1;
    }
    sp += 2;
    NEXT;
DEFCODE(SYSCALL2, 0, "SYSCALL1", SYSCALL1):
    switch (sp[0]) {
    case SYS_exit:  exit((int)sp[1]);
    case SYS_close: sp[1] = close((int)sp[1]); break;
    case SYS_brk:   /* like jonesforth's raw brk: a non-zero argument asks to grow, the result is the break */
        if (sp[1])
            (void)brk((void *)sp[1]);
        sp[1] = (intptr_t)sbrk(0);
        break;
#ifndef __wasi__
    case SYS_setuid: sp[1] = setuid((uid_t)sp[1]); break;
#endif
    default:        sp[1] = -1;
    }
    ++sp;
    NEXT;
DEFCODE(SYSCALL1, 0, "SYSCALL0", SYSCALL0):
    switch (sp[0]) {
#ifndef __wasi__
    case SYS_getuid: sp[0] = (intptr_t)getuid(); break;
#endif
    default:         sp[0] = -1;
    }
    NEXT;

    static void *cold_start[] = {CODE(QUIT)};
_start:
    state = 0;
    here = sbrk(0x10000);
    if (here == (char *)-1)
        exit(1);
    latest = &name_SYSCALL0;
    s0 = stack + STACK_SIZE;
    base = 10;
    ip = (xt_t *)cold_start;
    NEXT;  /* Run interpreter! */
}
#undef push
#undef pop
