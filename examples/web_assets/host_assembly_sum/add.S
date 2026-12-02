/* C ABI int asset_add(int a, int b), selected for the compiler target. */
#ifdef __APPLE__
#define SYMBOL _asset_add
#else
#define SYMBOL asset_add
#endif
.text
.globl SYMBOL
SYMBOL:
#if defined(__x86_64__)
#ifdef _WIN32
    movl %ecx, %eax
    addl %edx, %eax
#else
    movl %edi, %eax
    addl %esi, %eax
#endif
    ret
#elif defined(__aarch64__)
    add w0, w0, w1
    ret
#elif defined(__riscv)
    add a0, a0, a1
    ret
#else
#error Unsupported architecture for this example
#endif
#if defined(__ELF__)
.section .note.GNU-stack,"",@progbits
#endif
